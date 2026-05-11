"""Atomic JSON state-store for websh-m runtime data.

The store keeps a single JSON object on disk under a 0600 file inside a
0700 parent directory. Writes are atomic via tmp + os.replace. Corrupt
JSON on read is moved aside as ``state.json.corrupt-<unix_ts>`` and
treated as a fresh empty state, so a single bad file cannot brick the
auth subsystem.
"""

import json
import logging
import os
import sys
import threading
import time

_logger = logging.getLogger("websh-m.state_store")


class StateStore:
    def __init__(self, path: str) -> None:
        self._path = path
        self._lock = threading.Lock()
        parent = os.path.dirname(self._path) or "."
        # 0700 parent so tokens.json is unreadable to other local users.
        # If the dir already exists with broader perms, tighten it
        # opportunistically (best-effort: do not crash on chmod failure).
        os.makedirs(parent, mode=0o700, exist_ok=True)
        try:
            os.chmod(parent, 0o700)
        except OSError:
            pass
        if not os.path.exists(self._path):
            # Create with 0600 from the start; do not rely on umask.
            fd = os.open(self._path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, "w") as f:
                f.write("{}")
        else:
            # Existing file: tighten perms in case it was left at 0664 by
            # a pre-fix release. Best-effort; ignore failure.
            try:
                os.chmod(self._path, 0o600)
            except OSError:
                pass

    def read(self) -> dict:
        with self._lock:
            try:
                with open(self._path) as f:
                    return json.load(f)
            except (json.JSONDecodeError, OSError) as e:
                # Corrupt or unreadable state: move aside, log, and
                # return an empty dict so auth/handlers don't 500.
                ts = int(time.time())
                aside = f"{self._path}.corrupt-{ts}"
                msg = (
                    f"CORRUPT STATE: failed to read {self._path}: {e!r}. "
                    f"Moving aside to {aside} and resetting to empty state."
                )
                _logger.warning(msg)
                # Also emit to stderr unconditionally — the structured
                # logger may not be configured this early in boot.
                print(msg, file=sys.stderr)
                try:
                    os.replace(self._path, aside)
                except OSError as move_err:
                    print(
                        f"CORRUPT STATE: could not move aside {self._path}: {move_err!r}",
                        file=sys.stderr,
                    )
                # Re-create an empty 0600 file so subsequent writes have
                # a target to replace into.
                fd = os.open(self._path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
                with os.fdopen(fd, "w") as f:
                    f.write("{}")
                return {}

    def _write_locked(self, data: dict) -> None:
        """Write ``data`` to disk atomically. Caller must hold self._lock."""
        tmp = self._path + ".tmp"
        # Open tmp with 0600 from the start so there is no observable
        # window where the file exists at a wider mode.
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f:
            json.dump(data, f, indent=2)
        os.replace(tmp, self._path)
        # Re-assert 0600 after replace (os.replace inherits dest perms
        # on POSIX, but be explicit in case of edge cases / filesystems).
        try:
            os.chmod(self._path, 0o600)
        except OSError:
            pass

    def write(self, data: dict) -> None:
        with self._lock:
            self._write_locked(data)

    def update(self, mutator) -> None:
        """Atomically read-modify-write the state file.

        ``mutator(data: dict) -> None`` may modify ``data`` in place; its
        return value is ignored. Both the read and the subsequent write
        happen while ``self._lock`` is held, so concurrent ``update``
        calls cannot lose each other's mutations the way independent
        ``read()`` + ``write()`` sequences can.

        Corrupt JSON on disk during update is recovered the same way
        ``read()`` recovers: the bad file is moved aside, the mutator
        runs against a fresh empty dict, and the result is written
        through. The recovery is inlined here (not via ``self.read()``)
        because we already hold the lock and re-entering would
        deadlock.
        """
        with self._lock:
            try:
                with open(self._path) as f:
                    data = json.load(f)
            except (json.JSONDecodeError, OSError) as e:
                ts = int(time.time())
                aside = f"{self._path}.corrupt-{ts}"
                msg = (
                    f"CORRUPT STATE: failed to read {self._path} during update: {e!r}. "
                    f"Moving aside to {aside} and starting from empty state."
                )
                _logger.warning(msg)
                print(msg, file=sys.stderr)
                try:
                    os.replace(self._path, aside)
                except OSError:
                    pass
                data = {}
            mutator(data)
            self._write_locked(data)

    def set(self, key: str, value) -> None:
        def _m(data):
            data[key] = value

        self.update(_m)

    def get(self, key: str, default=None):
        return self.read().get(key, default)
