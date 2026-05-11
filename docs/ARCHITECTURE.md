# websh-m Architecture

## Module map

```
server.py                      # HTTP dispatcher (legacy single-file router)
server_modules/
├── state_store.py             # Atomic JSON state file + transactional update()
├── struct_log.py              # JSON-line structured logger with secret redaction
├── token_auth.py              # Bearer token issue/validate/refresh/revoke
├── push.py                    # VAPID + AES128GCM + retry/410-cleanup sender
├── push_subs.py               # Per-user subscription persistence
├── notify_webhook.py          # Per-session secrets + rate limit + dispatch
└── ssh_command.py             # ssh argv builder with env-var injection
assets/
├── service-worker.js          # PWA push handler + offline app-shell cache
├── push-subscription.js       # Page-side WebshPush.subscribe/unsubscribe/listen
├── mobile-quickreply.js       # Quick-reply bar with Ctrl-latch and ARIA labels
├── mobile.css                 # Responsive overrides + iOS safe-area + a11y focus
├── manifest.webmanifest       # PWA manifest (green theme)
├── websh-logo-green.svg       # Branded icon
└── websh-logo-green-192.png   # Raster fallback for PWA install
```

## Data flow: agent finishes → push lands on phone

1. websh-m spawns SSH with `WEBSH_*` env vars inlined; `notify_webhook.issue_session_secret()` generates a fresh secret per `/api/connect`.
2. Agent (Claude/Codex/Aider) runs inside the session. Its Stop hook curl-POSTs `/api/notify` with the session's secret.
3. `notify_webhook.validate()` checks the secret with `secrets.compare_digest`; `consume_rate()` enforces 10/min, 100/hour per source IP; `dispatch()` looks up subscribers via `notify_config[session_id].user → push_subs.list_for_user(user)`.
4. `push.send()` encrypts each payload (AES128GCM, RFC 8291), signs a VAPID JWT (RFC 8292), POSTs to the browser's push service endpoint. Retries on 5xx with exponential backoff (1s, 5s, 30s). 404/410 trigger `push_subs.remove_by_endpoint()`.
5. Browser push service delivers to the device. SW `push` event fires, shows a notification with Open/Acknowledge actions.
6. User taps Open → `notificationclick` opens the PWA at `/?session=<id>` or focuses the existing tab via `clients.postMessage({type: 'focus-session', session_id})`.

## State storage

All persistent state lives in a single JSON file (default `~/.websh-m/state.json`, override via `WEBSH_M_STATE`). Top-level keys:

- `vapid_private_pem` — VAPID keypair PEM.
- `tokens` — issued bearer tokens with `{user, device, issued_at, expires_at}`.
- `push_subscriptions` — per-user lists of `{device, subscription, added_at}`.
- `notify_config` — per-session `{on_hook, user}`.
- `session_secrets` — per-session webhook secrets.

Atomic writes via `os.replace(tmp, path)`. File mode `0600`, parent dir mode `0700`. Transactional read-modify-write via `StateStore.update(mutator)`. JSONDecodeError on corrupt files triggers a `state.json.corrupt-<ts>` rename and recovery to empty state. Migration to SQLite is a v0.2 candidate.

## HTTP endpoints (websh-m additions)

| Endpoint | Auth | Purpose |
|---|---|---|
| `POST /api/auth/token` | Username/password body | Issue bearer token (90-day TTL) |
| `POST /api/auth/refresh` | Bearer (in `Authorization` header) | Rotate token, revoke old |
| `POST /api/auth/logout` | Bearer | Revoke current token |
| `GET /api/push/vapid-key` | none | Public VAPID key (b64url) |
| `POST /api/push/subscribe` | Bearer | Register browser push subscription |
| `DELETE /api/push/subscribe` | Bearer | Remove subscription by endpoint |
| `POST /api/sessions/<id>/issue-secret` | Bearer | Generate/return per-session webhook secret |
| `POST /api/sessions/<id>/notify-config` | Bearer | Set `{on_hook: bool}` for this session |
| `POST /api/notify` | `X-Secret` header (per-session) | Webhook called by agent hooks |

Pre-existing websh endpoints (`/api/connect`, `/api/input`, `/api/stream`, `/api/upload`, `/api/download`, `/api/ping`, `/api/config`) are unchanged. `/api/config` now accepts an optional `Authorization: Bearer …` header — invalid bearer is rejected, no bearer falls through to the legacy anonymous path.

## Security model

- Bearer tokens: 90-day TTL; refresh extends; logout revokes; opportunistic cleanup on expired-validate.
- Bearer tokens stored in `state.json` (file mode 0600) — DO NOT share or world-read.
- `_check_user_password` uses `hmac.compare_digest` and a no-short-circuit loop with sentinel comparisons so unknown-user and wrong-password paths have similar timing.
- Webhook secret is **per-session** (generated on `/api/connect`, stored in `state.json:session_secrets`, validated with `secrets.compare_digest`). A leaked secret only authorises pushes for the one session it was issued for; the next `/api/connect` rotates.
- `/api/notify` rate-limited per source IP (default 10/min, 100/hour).
- Push gateway sees only AES128GCM-encrypted payloads (per-recipient ECDH key).
- Plaintext passwords in `websh.json:users` are a v0.1.0 stopgap; migrate to PHC argon2id before shared/multi-tenant deployment.

## Why two single-file frontends?

`websh.js` is the existing websh single-file frontend, extended in place. The new push/PWA bits live in separate files (`push-subscription.js`, `service-worker.js`, etc.) so they can be loaded independently and reasoned about in isolation. The eventual frontend reorganisation is a v0.2 candidate.
