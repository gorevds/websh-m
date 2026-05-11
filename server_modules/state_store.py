"""Atomic JSON state-store for websh-m runtime data."""

import json
import os
import threading


class StateStore:
    def __init__(self, path: str) -> None:
        self._path = path
        self._lock = threading.Lock()
        parent = os.path.dirname(self._path) or "."
        os.makedirs(parent, exist_ok=True)
        if not os.path.exists(self._path):
            with open(self._path, "w") as f:
                f.write("{}")

    def read(self) -> dict:
        with self._lock:
            with open(self._path) as f:
                return json.load(f)

    def write(self, data: dict) -> None:
        with self._lock:
            tmp = self._path + ".tmp"
            with open(tmp, "w") as f:
                json.dump(data, f, indent=2)
            os.replace(tmp, self._path)

    def set(self, key: str, value) -> None:
        data = self.read()
        data[key] = value
        self.write(data)

    def get(self, key: str, default=None):
        return self.read().get(key, default)
