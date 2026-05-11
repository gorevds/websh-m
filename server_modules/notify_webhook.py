"""Webhook receiver for agent hooks with per-session secrets + rate limit.

Why per-session (not per-server) secret? An agent shell-pasting
``$WEBSH_NOTIFY_SECRET`` into a screenshot, log file, or "look at this
output" Markdown block becomes a survivable leak: the secret only
authorises one session and is revoked when that session closes. A
per-server secret would be a credential of last resort whose rotation
requires touching every connected agent.

Why ``secrets.compare_digest``? Constant-time comparison of secrets is
the floor for "I tried", even though the dict lookup that selects the
expected value already short-circuits on absence. The "unknown session"
path runs a sentinel ``compare_digest`` so the visible work between
"session exists, wrong secret" and "session does not exist" stays
roughly equal — defence in depth against timing oracles.

Why two rate buckets? A burst limit (10/min default) absorbs an agent
hook misfire spamming the endpoint without nuking the bucket for the
next hour. A daily-ish limit (100/hour default) catches a slow drip
abuse that the per-minute window would never trip. Both are checked
on every ``consume_rate`` call; the call returns False if either is
exceeded. Bucket trimming runs under a single ``threading.Lock`` so
concurrent requests can't read-modify-write each other's deques.

State layout under ``state.json`` (the ``SECRETS_KEY`` constant):

    {"session_secrets": {"<sid>": "<urlsafe-b64 32-byte secret>", ...}}

Mutations go through ``StateStore.update(mutator)`` so the
read-modify-write cycle is atomic — same pattern as ``PushSubs.add``
and ``WebPush.public_key_b64url``. The plan's reference implementation
used a racy read + write split; we deliberately diverged because Phase 2
already caught that bug class.
"""

from __future__ import annotations

import secrets as _secrets
import threading
import time
from collections import deque


class NotifyWebhook:
    SECRETS_KEY = "session_secrets"

    def __init__(
        self,
        store,
        push_subs,
        web_push,
        rate_limit_per_min: int = 10,
        rate_limit_per_hour: int = 100,
    ):
        self._store = store
        self._subs = push_subs
        self._push = web_push
        self._rate_per_min = rate_limit_per_min
        self._rate_per_hour = rate_limit_per_hour
        self._rate_lock = threading.Lock()
        # Per-source FIFO of timestamps. Trimmed lazily on each
        # ``consume_rate`` call rather than via a background sweep —
        # the trim cost is O(expired), which is bounded by the rate
        # limit itself, so consume_rate stays ~O(1) amortised.
        self._minute_bucket: dict[str, deque] = {}
        self._hour_bucket: dict[str, deque] = {}

    # ── per-session secrets ───────────────────────────────────────────

    def issue_session_secret(self, session_id: str) -> str:
        """Idempotently mint or return the per-session secret.

        Idempotent because /api/connect may be retried (network flake,
        agent reconnect mid-handshake); rotating the secret on every
        call would silently invalidate the agent's existing value
        between retries.
        """
        existing: list[str] = []

        def _m(data: dict) -> None:
            cur = data.setdefault(self.SECRETS_KEY, {})
            if session_id in cur:
                existing.append(cur[session_id])
                return
            new = _secrets.token_urlsafe(32)
            cur[session_id] = new
            existing.append(new)

        self._store.update(_m)
        return existing[0]

    def revoke_session(self, session_id: str) -> None:
        """Drop the per-session secret. Safe to call on unknown ids."""

        def _m(data: dict) -> None:
            cur = data.get(self.SECRETS_KEY)
            if not cur:
                return
            cur.pop(session_id, None)

        self._store.update(_m)

    def validate(self, session_id: str, provided) -> bool:
        if not provided:
            return False
        expected = self._store.read().get(self.SECRETS_KEY, {}).get(session_id)
        if not expected:
            # Sentinel compare so the "unknown session" path executes
            # the same crypto primitive as the real path. The dict
            # lookup short-circuits anyway, but a 0-cost branch on a
            # cryptographic response is the kind of thing that bites
            # six months later.
            _secrets.compare_digest(b"x", b"x")
            return False
        # ``compare_digest`` accepts str-vs-str or bytes-vs-bytes;
        # don't mix or it raises TypeError.
        if isinstance(provided, bytes):
            provided_s = provided.decode("utf-8", "replace")
        else:
            provided_s = str(provided)
        return _secrets.compare_digest(provided_s, expected)

    # ── rate limit ────────────────────────────────────────────────────

    def consume_rate(self, source: str) -> bool:
        """Account ``source`` against the minute + hour buckets.

        Returns True iff the request fits within both windows AND
        records itself. False returns do NOT consume a slot, so the
        caller can safely re-test in the next window.
        """
        now = time.time()
        with self._rate_lock:
            m = self._minute_bucket.setdefault(source, deque())
            h = self._hour_bucket.setdefault(source, deque())
            while m and now - m[0] > 60:
                m.popleft()
            while h and now - h[0] > 3600:
                h.popleft()
            if len(m) >= self._rate_per_min or len(h) >= self._rate_per_hour:
                return False
            m.append(now)
            h.append(now)
            return True

    # ── dispatch ──────────────────────────────────────────────────────

    def dispatch(self, session_id: str, payload_type: str, message) -> int:
        """Push the hook event to every subscription bound to the session
        owner. Returns the number of ``WebPush.send`` invocations made.

        Lookup chain:
          state.notify_config[session_id] → user
          push_subscriptions[user]        → [{subscription, ...}, ...]

        Stale subscriptions (410 Gone from the push gateway) are evicted
        via the ``on_subscription_gone`` callback wired into
        ``WebPush.send``.
        """
        state = self._store.read()
        cfg = state.get("notify_config", {}).get(session_id)
        if not cfg or not cfg.get("on_hook"):
            return 0
        user = cfg.get("user")
        if not user:
            return 0
        subs = self._subs.list_for_user(user)
        sent = 0
        for sub_record in subs:
            self._push.send(
                sub_record["subscription"],
                {
                    "session_id": session_id,
                    "type": payload_type,
                    "message": message or "",
                },
                on_subscription_gone=self._subs.remove_by_endpoint,
            )
            sent += 1
        return sent
