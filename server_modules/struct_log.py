"""JSON-line structured logging.

Each call emits one JSON object per line. Sensitive kwargs (password,
token, secret, vapid_private_pem) are redacted before serialisation.
"""

from __future__ import annotations

import json
import sys
import time
from typing import Any

_SENSITIVE = {
    "password",
    "token",
    "secret",
    "vapid_private_pem",
    "x-secret",
    "authorization",
}


def _redact(kwargs: dict[str, Any]) -> dict[str, Any]:
    return {k: ("***" if k.lower() in _SENSITIVE else v) for k, v in kwargs.items()}


class JsonLogger:
    def __init__(self, name: str, stream=sys.stderr):
        self._name = name
        self._stream = stream

    def _emit(self, level: str, msg: str, **kw: Any) -> None:
        record = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "level": level,
            "logger": self._name,
            "msg": msg,
        }
        record.update(_redact(kw))
        self._stream.write(json.dumps(record) + "\n")
        self._stream.flush()

    def debug(self, msg: str, **kw: Any) -> None:
        self._emit("DEBUG", msg, **kw)

    def info(self, msg: str, **kw: Any) -> None:
        self._emit("INFO", msg, **kw)

    def warn(self, msg: str, **kw: Any) -> None:
        self._emit("WARN", msg, **kw)

    def error(self, msg: str, **kw: Any) -> None:
        self._emit("ERROR", msg, **kw)


def get_logger(name: str, stream=sys.stderr) -> JsonLogger:
    return JsonLogger(name, stream=stream)
