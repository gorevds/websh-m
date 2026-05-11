"""Bearer-token issuance, validation, refresh, revoke.

Stored under state_store key 'tokens' as:
  {token: {user, device, issued_at, expires_at}}

All mutations go through ``StateStore.update`` so concurrent ``issue``
calls cannot lose each other's records — the lost-update race that
existed when ``_tokens`` (read) and ``_save`` (read-modify-write) were
only individually lock-protected. Validation stays on the read path
since a stale read just means "this token isn't visible yet" and the
caller can retry.
"""

from __future__ import annotations

import secrets
import time

DEFAULT_TTL = 90 * 24 * 3600  # 90 days


class TokenAuth:
    KEY = "tokens"

    def __init__(self, store, default_ttl_seconds: int = DEFAULT_TTL):
        self._store = store
        self._ttl = default_ttl_seconds

    def _tokens(self) -> dict:
        return self._store.read().get(self.KEY, {})

    def issue(self, user: str, device: str) -> str:
        now = int(time.time())
        token = secrets.token_urlsafe(32)
        rec = {
            "user": user,
            "device": device,
            "issued_at": now,
            "expires_at": now + self._ttl,
        }

        def _mutate(data):
            data.setdefault(self.KEY, {})[token] = rec

        self._store.update(_mutate)
        return token

    def validate(self, token: str | None) -> dict | None:
        if not token:
            return None
        rec = self._tokens().get(token)
        if not rec:
            return None
        if rec["expires_at"] <= int(time.time()):
            self.revoke(token)
            return None
        return rec

    def refresh(self, token: str) -> str | None:
        """Issue a new token and revoke the old one in a single atomic step.

        Returns ``None`` if the supplied token is missing or expired.
        """
        new_token = secrets.token_urlsafe(32)
        now = int(time.time())
        result: dict = {"token": None}

        def _mutate(data):
            tokens = data.setdefault(self.KEY, {})
            rec = tokens.get(token)
            if not rec or rec["expires_at"] <= now:
                return  # leave result["token"] = None
            tokens[new_token] = {
                "user": rec["user"],
                "device": rec["device"],
                "issued_at": now,
                "expires_at": now + self._ttl,
            }
            tokens.pop(token, None)
            result["token"] = new_token

        self._store.update(_mutate)
        return result["token"]

    def revoke(self, token: str) -> None:
        def _mutate(data):
            tokens = data.setdefault(self.KEY, {})
            tokens.pop(token, None)

        self._store.update(_mutate)
