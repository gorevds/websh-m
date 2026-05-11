"""Web Push (RFC 8030) with VAPID (RFC 8292).

This module is built up across Phase 3 tasks 11–14:
  - Task 11: keypair management
  - Task 12: VAPID JWT signing
  - Task 13: AES128GCM encryption
  - Task 14: send() with retry + 410 cleanup
"""

import base64
import json
import os
import struct
import time
import urllib.error
import urllib.request
from urllib.parse import urlparse

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric import utils as asym_utils
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF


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

    def _vapid_jwt(self, endpoint_origin: str) -> str:
        """Build a signed VAPID JWS (RFC 8292) for the given push origin.

        Header is ``{"typ":"JWT","alg":"ES256"}``; payload carries
        ``aud`` (the push origin), ``exp`` (12h ahead), and ``sub``
        (the configured contact URI). Signature is ECDSA P-256/SHA-256,
        with the DER signature converted to the raw r||s 64-byte form
        required by JWS ES256.
        """
        header = {"typ": "JWT", "alg": "ES256"}
        payload = {
            "aud": endpoint_origin,
            "exp": int(time.time()) + 12 * 3600,
            "sub": self._vapid_subject,
        }
        h_b64 = _b64url(json.dumps(header, separators=(",", ":")).encode())
        p_b64 = _b64url(json.dumps(payload, separators=(",", ":")).encode())
        signing_input = h_b64 + b"." + p_b64
        der_sig = self._priv.sign(signing_input, ec.ECDSA(hashes.SHA256()))
        r, s = asym_utils.decode_dss_signature(der_sig)
        raw_sig = r.to_bytes(32, "big") + s.to_bytes(32, "big")
        return (signing_input + b"." + _b64url(raw_sig)).decode("ascii")

    def _encrypt(self, subscription: dict, payload_bytes: bytes) -> bytes:
        """Encrypt ``payload_bytes`` for the receiver per RFC 8291.

        Output is a single aes128gcm record:

            header = salt(16) || rs(uint32 BE) || idlen(1) || keyid(=eph_pub)
            body   = AES-128-GCM(cek, nonce, plaintext || 0x02)

        The 0x02 byte after the plaintext is the final-record padding
        delimiter required by aes128gcm (0x01 is for non-final records,
        which we never emit since rs >> any payload we send).
        """
        recv_pub = _b64url_decode(subscription["keys"]["p256dh"])
        auth_secret = _b64url_decode(subscription["keys"]["auth"])

        eph = ec.generate_private_key(ec.SECP256R1())
        eph_pub = eph.public_key().public_bytes(
            encoding=serialization.Encoding.X962,
            format=serialization.PublicFormat.UncompressedPoint,
        )

        recv_pub_obj = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), recv_pub)
        ecdh_secret = eph.exchange(ec.ECDH(), recv_pub_obj)

        info = b"WebPush: info\x00" + recv_pub + eph_pub
        prk_key = HKDF(algorithm=hashes.SHA256(), length=32, salt=auth_secret, info=info).derive(
            ecdh_secret
        )

        salt = os.urandom(16)
        cek = HKDF(
            algorithm=hashes.SHA256(),
            length=16,
            salt=salt,
            info=b"Content-Encoding: aes128gcm\x00",
        ).derive(prk_key)
        nonce = HKDF(
            algorithm=hashes.SHA256(),
            length=12,
            salt=salt,
            info=b"Content-Encoding: nonce\x00",
        ).derive(prk_key)

        plaintext = payload_bytes + b"\x02"
        ciphertext = AESGCM(cek).encrypt(nonce, plaintext, None)

        rs = 4096
        header = salt + struct.pack("!IB", rs, len(eph_pub)) + eph_pub
        return header + ciphertext

    def _http_post_default(self, url, body, headers):
        req = urllib.request.Request(url, data=body, method="POST", headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode("utf-8", "replace")
        except Exception:
            return 599, ""  # network error

    def send(
        self,
        subscription: dict,
        payload,
        ttl: int = 60,
        on_subscription_gone=None,
        _post=None,
        _sleep=time.sleep,
    ) -> int:
        """Encrypt and POST ``payload`` to ``subscription['endpoint']``.

        Retries on 5xx, 408, and 429 with backoffs ``[1, 5, 30]`` seconds.
        Returns the last HTTP status seen. 404/410 are treated as a gone
        subscription: ``on_subscription_gone(endpoint)`` is invoked (if
        provided) and the status is returned without further retries.
        Other 4xx are permanent — returned immediately without retry.
        """
        endpoint = subscription["endpoint"]
        u = urlparse(endpoint)
        origin = f"{u.scheme}://{u.netloc}"
        jwt = self._vapid_jwt(origin)

        if isinstance(payload, dict):
            payload_bytes = json.dumps(payload).encode("utf-8")
        elif isinstance(payload, str):
            payload_bytes = payload.encode("utf-8")
        else:
            payload_bytes = bytes(payload)

        body = self._encrypt(subscription, payload_bytes)
        headers = {
            "Content-Encoding": "aes128gcm",
            "Content-Type": "application/octet-stream",
            "TTL": str(ttl),
            "Authorization": f"vapid t={jwt}, k={self.public_key_b64url()}",
        }
        post = _post or self._http_post_default

        backoffs = [1, 5, 30]
        last_status = 0
        for wait in backoffs + [None]:
            status, _body = post(endpoint, body, headers)
            last_status = status
            if status in (404, 410):
                if on_subscription_gone:
                    on_subscription_gone(endpoint)
                return status
            if 200 <= status < 300:
                return status
            if 400 <= status < 500 and status != 408 and status != 429:
                # Permanent client error — do not retry.
                return status
            if wait is None:
                break  # out of retries
            _sleep(wait)
        return last_status
