"""Web Push (RFC 8030) with VAPID (RFC 8292).

This module is built up across Phase 3 tasks 11–14:
  - Task 11: keypair management
  - Task 12: VAPID JWT signing
  - Task 13: AES128GCM encryption
  - Task 14: send() with retry + 410 cleanup
"""

import base64

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec


def _b64url(b: bytes) -> bytes:
    return base64.urlsafe_b64encode(b).rstrip(b"=")


def _b64url_decode(s) -> bytes:
    if isinstance(s, str):
        s = s.encode("ascii")
    return base64.urlsafe_b64decode(s + b"=" * (-len(s) % 4))


class WebPush:
    STATE_KEY_PRIV = "vapid_private_pem"

    def __init__(self, store, vapid_subject: str = "mailto:websh-m@localhost"):
        self._store = store
        self._vapid_subject = vapid_subject
        self._priv = self._load_or_create_private_key()

    def _load_or_create_private_key(self):
        """Read existing PEM or generate-and-persist a new keypair.

        Uses ``StateStore.update`` so the "load if present, else create
        and save" sequence happens under a single lock. Two concurrent
        boots cannot each generate a keypair and have one overwrite the
        other's persisted PEM that way.
        """
        result = {"priv": None}

        def _m(data):
            pem = data.get(self.STATE_KEY_PRIV)
            if pem:
                result["priv"] = serialization.load_pem_private_key(
                    pem.encode("ascii"), password=None
                )
                return
            priv = ec.generate_private_key(ec.SECP256R1())
            new_pem = priv.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption(),
            ).decode("ascii")
            data[self.STATE_KEY_PRIV] = new_pem
            result["priv"] = priv

        self._store.update(_m)
        return result["priv"]

    def public_key_uncompressed(self) -> bytes:
        return self._priv.public_key().public_bytes(
            encoding=serialization.Encoding.X962,
            format=serialization.PublicFormat.UncompressedPoint,
        )

    def public_key_b64url(self) -> str:
        return _b64url(self.public_key_uncompressed()).decode("ascii")
