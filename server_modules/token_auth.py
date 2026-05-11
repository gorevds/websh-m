"""Bearer-token issuance, validation, refresh, revoke.

Stored under state_store key 'tokens' as:
  {token: {user, device, issued_at, expires_at}}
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

    def _save(self, tokens: dict) -> None:
        data = self._store.read()
        data[self.KEY] = tokens
        self._store.write(data)

    def issue(self, user: str, device: str) -> str:
        now = int(time.time())
        token = secrets.token_urlsafe(32)
        tokens = self._tokens()
        tokens[token] = {
            "user": user,
            "device": device,
            "issued_at": now,
            "expires_at": now + self._ttl,
        }
        self._save(tokens)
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
        rec = self.validate(token)
        if not rec:
            return None
        new = self.issue(rec["user"], rec["device"])
        self.revoke(token)
        return new

    def revoke(self, token: str) -> None:
        tokens = self._tokens()
        tokens.pop(token, None)
        self._save(tokens)
