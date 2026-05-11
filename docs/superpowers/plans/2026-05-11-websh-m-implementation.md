# websh-m v0.1.0 — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship `gorevds/websh-m` v0.1.0 — a standalone OSS mobile-PWA + Web-Push companion product to websh, with security hardening, Dockerised deploy, structured logging, and a real release pipeline.

**Architecture:** Fork of `gorevds/websh`. Existing server stays as the HTTP dispatcher; every new responsibility lives in `server_modules/<name>.py`. Frontend keeps vanilla JS but adopts ESM modules for new code. Web Push uses RFC 8030 with VAPID directly from each self-hosted server to the browser's push service — no central infrastructure.

**Tech Stack:** Python 3.9+ with `cryptography>=41`; vanilla JS via ESM; HTML5/CSS3; Service Worker API; Push API; xterm.js (CDN). Dev: `ruff`, `black`, `mypy`, `pre-commit`. CI: GitHub Actions (existing, extended). Deploy: Docker, systemd, nginx (templates provided).

**Spec:** `docs/superpowers/specs/2026-05-11-websh-mobile-pwa-design.md` (rev2).

**Branch convention:** each phase opens its own branch (`feat/auth`, `feat/push-core`, `feat/pwa-shell`, …). Per the user's standing rule, the executor opens **one PR per logical change** and **asks before opening any PR**.

---

## File structure

```
websh-m/
├── server.py                             # existing (extended)
├── server_modules/                       # NEW
│   ├── __init__.py
│   ├── state_store.py
│   ├── struct_log.py
│   ├── token_auth.py
│   ├── push.py
│   ├── push_subs.py
│   ├── notify_webhook.py
│   └── ssh_command.py
├── assets/
│   ├── manifest.webmanifest              # NEW
│   ├── service-worker.js                 # NEW
│   ├── mobile.css                        # NEW
│   ├── mobile-quickreply.js              # NEW
│   ├── push-subscription.js              # NEW
│   ├── websh-logo-green.svg              # NEW
│   └── websh-logo-green-192.png          # NEW (raster fallback)
├── tests/frontend/
│   ├── test_connect.js                   # existing
│   └── test_pwa.js                       # NEW
├── test_server.py                        # extended
├── deploy/                               # NEW (moved from root)
│   ├── Dockerfile                        # adapted from existing
│   ├── systemd/websh-m.service           # adapted
│   └── nginx/websh-m.conf
├── docs/
│   ├── ARCHITECTURE.md                   # NEW
│   ├── DEPLOY.md                         # NEW
│   ├── SECURITY.md                       # NEW
│   ├── push-setup.md                     # NEW
│   ├── sse-transport.md                  # existing
│   └── auth-fail-detection.md            # existing
├── .github/
│   ├── workflows/
│   │   ├── tests.yml                     # extended with lint job
│   │   └── release.yml                   # NEW
│   ├── ISSUE_TEMPLATE/                   # NEW
│   ├── PULL_REQUEST_TEMPLATE.md          # NEW
│   └── dependabot.yml                    # NEW
├── .pre-commit-config.yaml               # NEW
├── pyproject.toml                        # NEW — tool configs only
├── requirements.txt                      # NEW
├── CHANGELOG.md                          # NEW
├── README.md                             # rewritten
├── LICENSE                               # existing
└── CONTRIBUTING.md                       # NEW or extended
```

**Decomposition rationale:** `server.py` stays as the HTTP dispatcher to minimise refactoring risk to working code. New responsibilities live in `server_modules/<name>.py` — one file, one purpose. Frontend modules adopt ESM (`<script type="module">`) so new code can `import` cleanly; legacy `websh.js` stays as-is.

---

# Phase 0 — Fork & rebrand

## Task 1: Fork websh on GitHub and clone websh-m

**Files:** none in repo yet

**Why:** Everything downstream needs a working `websh-m` checkout with the right remotes wired up so we can periodically pull upstream security fixes.

- [ ] **Step 1: Create the GitHub fork**

   On GitHub:
   - Navigate to https://github.com/gorevds/websh
   - Click **Fork** → owner: `gorevds`, name: `websh-m`, untick "copy only the `main` branch" (we want all branches available for cherry-picking).

- [ ] **Step 2: Clone locally next to current websh checkout**

   ```bash
   cd /home/sber/gorev
   git clone git@github.com:gorevds/websh-m.git
   cd websh-m
   git remote add upstream-websh git@github.com:gorevds/websh.git
   git remote -v
   ```

   Expected: `origin` points to `gorevds/websh-m`, `upstream-websh` points to `gorevds/websh`.

- [ ] **Step 3: Migrate the planning docs into the new repo**

   ```bash
   cd /home/sber/gorev/websh-m
   mkdir -p docs/superpowers/{specs,plans}
   cp /home/sber/gorev/websh/docs/superpowers/specs/2026-05-11-websh-mobile-pwa-design.md \
      docs/superpowers/specs/
   cp /home/sber/gorev/websh/docs/superpowers/plans/2026-05-11-websh-m-implementation.md \
      docs/superpowers/plans/
   git checkout -b chore/import-design-docs
   git add docs/superpowers/
   git commit -m "chore: import websh-m design spec and implementation plan"
   ```

- [ ] **Step 4: Verify existing tests still green on the fork**

   ```bash
   python3 test_server.py -v   # backend
   cd tests/frontend && npm install --no-audit --no-fund && node test_connect.js
   ```

   Expected: same pass count as on upstream main.

- [ ] **Step 5: Push the docs branch and (with user OK) open PR #1**

   ```bash
   git push -u origin chore/import-design-docs
   ```

   Stop. Ask the user before `gh pr create` per the standing rule.

---

## Task 2: Rebrand to websh-m

**Files:**
- Modify: `README.md` (full rewrite scope), `LICENSE` (add copyright line), `Dockerfile`, `websh.service`, `package.json` (if name field present), `setup.py` / `pyproject.toml` (added later).
- Modify: `server.py` (add `VERSION` constant), `index.html` (`<title>` and headings), `assets/websh-logo.svg` → keep, but add `websh-logo-green.svg`.

**Why:** Project identity is the cheapest fix; do it once at the start so every subsequent commit carries the new name.

- [ ] **Step 1: Add gorevds copyright to LICENSE**

   Replace the single `Copyright (c) 2025 dolonet` line with:

   ```
   Copyright (c) 2025 dolonet
   Copyright (c) 2026 gorevds — websh-m additions
   ```

- [ ] **Step 2: Add a green logo variant**

   ```bash
   sed 's/#1e5cb8/#2da64f/g; s/#1e90ff/#2da64f/g; s/#3490dc/#2da64f/g' \
     assets/websh-logo.svg > assets/websh-logo-green.svg
   file assets/websh-logo-green.svg
   ```

   If the original SVG uses different blue codes, inspect manually and substitute.

- [ ] **Step 3: Add a version constant to `server.py`**

   Near the top imports, add:

   ```python
   __version__ = '0.1.0-dev'
   ```

- [ ] **Step 4: Rewrite `README.md`**

   Use this skeleton, fill in real screenshots/demo URL once available:

   ```markdown
   # <img src="assets/websh-logo-green.svg" width="48" align="absmiddle"> websh-m

   Mobile-first PWA fork of [websh](https://github.com/gorevds/websh) with push notifications
   for AI agents (Claude Code, Codex, Aider). Install once on your phone via Add to Home Screen,
   get pinged when your agent finishes a task.

   ![status](https://github.com/gorevds/websh-m/actions/workflows/tests.yml/badge.svg)

   ## Highlights

   - **Persistent sessions** — close the app, get back to the same shell minutes later.
   - **Push when your agent finishes** — Claude Code / Codex / Aider hooks notify your phone.
   - **No central server** — Web Push (VAPID) goes from your own websh-m direct to the
     browser's push service. We run nothing.
   - **No App Store** — install via Add to Home Screen on iOS / Android.

   ## Install

   ### Docker (recommended)

   ```bash
   docker run -d --name websh-m -p 8765:8765 \
     -v /opt/websh-m:/home/websh \
     -e WEBSH_M_CONFIG=/home/websh/config.json \
     ghcr.io/gorevds/websh-m:0.1.0
   ```

   ### systemd (existing Linux server)

   ```bash
   git clone https://github.com/gorevds/websh-m
   cd websh-m
   pip install -r requirements.txt
   sudo cp deploy/systemd/websh-m.service /etc/systemd/system/
   sudo systemctl enable --now websh-m
   ```

   ## Phone install

   1. Open `https://your-websh-m/` in **Safari** (iOS) or **Chrome** (Android).
   2. Log in.
   3. **Add to Home Screen** via the Share / browser menu. (iOS push **requires** this.)
   4. Open from the home-screen icon, grant notifications permission.

   See [docs/DEPLOY.md](docs/DEPLOY.md) and [docs/push-setup.md](docs/push-setup.md).

   ## Why a fork?

   websh-m's goals — mobile PWA, push, agent-tuned UX — diverge from websh's "drop-in
   browser SSH terminal" charter. Forking lets each project ship what its users want.
   Upstream security fixes are merged into websh-m periodically.

   ## License

   MIT — see [LICENSE](LICENSE).
   ```

- [ ] **Step 5: Update Dockerfile heading + service name**

   ```bash
   sed -i 's|websh|websh-m|g' Dockerfile
   sed -i 's|websh|websh-m|g' websh.service
   git mv websh.service deploy/systemd/websh-m.service
   mkdir -p deploy && git mv Dockerfile deploy/Dockerfile
   ```

   Update CI / docs paths to the new locations in later tasks.

- [ ] **Step 6: Run tests, commit**

   ```bash
   python3 test_server.py -v
   git add -A
   git commit -m "chore: rebrand websh → websh-m; relocate deploy/ assets; add green logo"
   ```

   Stop here. Ask user before pushing / PR.

---

## Task 3: Add linting and formatting tools

**Files:**
- Create: `pyproject.toml` (tool configs only, not packaging)
- Create: `.pre-commit-config.yaml`
- Modify: `.github/workflows/tests.yml` (add lint job)

**Why:** Vibe-coding without lint accumulates small inconsistencies that compound. Ruff catches most issues fast; black removes formatting bikeshedding.

- [ ] **Step 1: Create `pyproject.toml`**

   ```toml
   [tool.ruff]
   line-length = 100
   target-version = "py39"
   extend-exclude = ["tests/frontend/node_modules"]

   [tool.ruff.lint]
   select = ["E", "F", "W", "B", "I", "UP", "S"]
   ignore = [
       "E501",   # line length (black handles)
       "S101",   # assert is fine in tests
       "S603",   # subprocess inputs are controlled
       "S606",   # ditto
   ]

   [tool.ruff.lint.per-file-ignores]
   "test_server.py" = ["S105", "S106"]   # hardcoded test secrets are OK

   [tool.black]
   line-length = 100
   target-version = ["py39"]
   extend-exclude = "tests/frontend/node_modules"

   [tool.mypy]
   python_version = "3.9"
   ignore_missing_imports = true
   strict_optional = true
   warn_unused_ignores = true
   files = ["server_modules"]
   ```

   `mypy` checks new modules only to keep migration friction low.

- [ ] **Step 2: Run ruff once and fix auto-fixables**

   ```bash
   pip install ruff black mypy
   ruff check --fix server.py test_server.py
   black server.py test_server.py
   ```

   Some changes will be noisy; review and commit. If any non-trivial diffs appear that look unsafe, narrow ruff's `select` list and re-run.

- [ ] **Step 3: Create `.pre-commit-config.yaml`**

   ```yaml
   repos:
     - repo: https://github.com/astral-sh/ruff-pre-commit
       rev: v0.6.0
       hooks:
         - id: ruff
           args: [--fix]
     - repo: https://github.com/psf/black
       rev: 24.8.0
       hooks:
         - id: black
     - repo: https://github.com/pre-commit/pre-commit-hooks
       rev: v4.6.0
       hooks:
         - id: trailing-whitespace
         - id: end-of-file-fixer
         - id: check-yaml
         - id: check-json
         - id: check-added-large-files
   ```

   ```bash
   pip install pre-commit
   pre-commit install
   pre-commit run --all-files
   ```

   Commit any final auto-fix output.

- [ ] **Step 4: Extend CI workflow with a lint job**

   Modify `.github/workflows/tests.yml`:

   ```yaml
   jobs:
     lint:
       runs-on: ubuntu-latest
       steps:
         - uses: actions/checkout@v4
         - uses: actions/setup-python@v5
           with:
             python-version: "3.12"
         - run: pip install ruff black
         - run: ruff check .
         - run: black --check .

     backend:
       needs: lint
       # ... (existing job unchanged)
   ```

- [ ] **Step 5: Commit**

   ```bash
   git add pyproject.toml .pre-commit-config.yaml .github/workflows/tests.yml server.py test_server.py
   git commit -m "build: add ruff + black + mypy + pre-commit + CI lint job"
   ```

---

# Phase 1 — Foundations

## Task 4: state_store module (atomic JSON)

**Files:**
- Create: `server_modules/__init__.py`
- Create: `server_modules/state_store.py`
- Modify: `test_server.py`

**Why:** VAPID keypair, tokens, subscriptions, per-session secrets — everything that persists across restarts lives in one JSON file with atomic writes.

- [ ] **Step 1: Create `server_modules/__init__.py`**

   ```python
   """websh-m server modules — split-out features kept out of server.py."""
   ```

- [ ] **Step 2: Failing tests for state store**

   Append to `test_server.py`:

   ```python
   import os, tempfile, unittest


   class TestStateStore(unittest.TestCase):
       def setUp(self):
           from server_modules import state_store
           self.tmp = tempfile.NamedTemporaryFile(delete=False, suffix='.json')
           self.tmp.close()
           os.unlink(self.tmp.name)
           self.store = state_store.StateStore(self.tmp.name)

       def tearDown(self):
           if os.path.exists(self.tmp.name):
               os.unlink(self.tmp.name)

       def test_empty_state_is_dict(self):
           self.assertEqual(self.store.read(), {})

       def test_set_and_get_roundtrip(self):
           self.store.set('k', 'v')
           self.assertEqual(self.store.read()['k'], 'v')

       def test_persists_across_instances(self):
           self.store.set('foo', 'bar')
           from server_modules import state_store
           store2 = state_store.StateStore(self.tmp.name)
           self.assertEqual(store2.read()['foo'], 'bar')

       def test_atomicity_under_serial_writes(self):
           for i in range(50):
               self.store.set(f'k{i}', i)
           data = self.store.read()
           self.assertEqual(data['k49'], 49)
   ```

- [ ] **Step 3: Run, confirm failure**

   ```bash
   python3 -m unittest test_server.TestStateStore -v
   ```

   Expected: `ImportError: cannot import name 'state_store'`.

- [ ] **Step 4: Implement `server_modules/state_store.py`**

   ```python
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
   ```

- [ ] **Step 5: Run tests**

   ```bash
   python3 -m unittest test_server.TestStateStore -v
   ```

   Expected: 4 PASS.

- [ ] **Step 6: Commit**

   ```bash
   git add server_modules/__init__.py server_modules/state_store.py test_server.py
   git commit -m "feat(state): atomic JSON state store"
   ```

---

## Task 5: Structured JSON logging

**Files:**
- Create: `server_modules/struct_log.py`
- Modify: `test_server.py`

**Why:** Production debug stories with un-grep-able free-form logs are pain. JSON-line logs are trivially parseable (`jq`, ELK, Loki, anything).

- [ ] **Step 1: Failing test**

   ```python
   import io
   import logging


   class TestStructLog(unittest.TestCase):
       def test_emits_json_line(self):
           from server_modules import struct_log
           buf = io.StringIO()
           log = struct_log.get_logger("test", stream=buf)
           log.info("hello", user="alice", session="s1")
           line = buf.getvalue().strip()
           import json
           rec = json.loads(line)
           self.assertEqual(rec["msg"], "hello")
           self.assertEqual(rec["level"], "INFO")
           self.assertEqual(rec["user"], "alice")
           self.assertIn("ts", rec)

       def test_redacts_secret_kwargs(self):
           from server_modules import struct_log
           buf = io.StringIO()
           log = struct_log.get_logger("test", stream=buf)
           log.info("connecting", password="hunter2", token="abcdef123456")
           rec = json.loads(buf.getvalue().strip())
           self.assertEqual(rec["password"], "***")
           self.assertEqual(rec["token"], "***")
   ```

- [ ] **Step 2: Run, confirm failure**

   ```bash
   python3 -m unittest test_server.TestStructLog -v
   ```

- [ ] **Step 3: Implement `server_modules/struct_log.py`**

   ```python
   """JSON-line structured logging.

   Each call emits one JSON object per line. Sensitive kwargs (password,
   token, secret, vapid_private_pem) are redacted before serialisation.
   """
   import json
   import sys
   import time
   from typing import Any


   _SENSITIVE = {"password", "token", "secret", "vapid_private_pem",
                  "x-secret", "authorization"}


   def _redact(kwargs: dict[str, Any]) -> dict[str, Any]:
       return {k: ("***" if k.lower() in _SENSITIVE else v) for k, v in kwargs.items()}


   class JsonLogger:
       def __init__(self, name: str, stream=sys.stderr):
           self._name = name
           self._stream = stream

       def _emit(self, level: str, msg: str, **kw):
           record = {
               "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               "level": level,
               "logger": self._name,
               "msg": msg,
           }
           record.update(_redact(kw))
           self._stream.write(json.dumps(record) + "\n")
           self._stream.flush()

       def debug(self, msg: str, **kw): self._emit("DEBUG", msg, **kw)
       def info(self, msg: str, **kw):  self._emit("INFO",  msg, **kw)
       def warn(self, msg: str, **kw):  self._emit("WARN",  msg, **kw)
       def error(self, msg: str, **kw): self._emit("ERROR", msg, **kw)


   def get_logger(name: str, stream=sys.stderr) -> JsonLogger:
       return JsonLogger(name, stream=stream)
   ```

- [ ] **Step 4: Run, expect green**

   ```bash
   python3 -m unittest test_server.TestStructLog -v
   ```

- [ ] **Step 5: Commit**

   ```bash
   git add server_modules/struct_log.py test_server.py
   git commit -m "feat(log): JSON-line structured logger with secret redaction"
   ```

---

## Task 6: Wire state_store + struct_log into server boot

**Files:**
- Modify: `server.py` (boot / init section)

**Why:** Plumbing — every later task assumes `httpd._state_store` and a module-level logger exist.

- [ ] **Step 1: Locate the existing boot section in `server.py`**

   ```bash
   grep -n "if __name__\|ThreadingHTTPServer\|serve_forever" server.py | head
   ```

   Identify the `if __name__ == "__main__":` block (or the equivalent boot function).

- [ ] **Step 2: Add init code just before `serve_forever()`**

   ```python
   import os as _os
   from server_modules import state_store as _state_store
   from server_modules import struct_log as _struct_log

   _state_path = _os.environ.get(
       "WEBSH_M_STATE",
       _os.path.join(_os.path.expanduser("~"), ".websh-m", "state.json"),
   )
   httpd._state_store = _state_store.StateStore(_state_path)
   httpd._log = _struct_log.get_logger("websh-m")
   httpd._log.info("boot", version=__version__, state_path=_state_path)
   ```

- [ ] **Step 3: Smoke-test boot**

   ```bash
   WEBSH_M_STATE=/tmp/websh-m-test.json python3 -c "
   import server, threading, time
   httpd = server.run_server_in_thread()  # adapt to whatever your boot helper is
   time.sleep(0.5)
   httpd.shutdown()
   "
   ```

   Expected: first stderr line is a JSON record with `msg: 'boot'`.

- [ ] **Step 4: Commit**

   ```bash
   git add server.py
   git commit -m "feat(server): wire state_store + struct_log into boot"
   ```

---

# Phase 2 — Auth

## Task 7: token_auth module with TTL + revoke

**Files:**
- Create: `server_modules/token_auth.py`
- Modify: `test_server.py`

**Why:** PWA login persists in localStorage; long-lived bearer with no TTL is a footgun. 90-day default, refresh path, revoke endpoint.

- [ ] **Step 1: Failing tests**

   ```python
   class TestTokenAuth(unittest.TestCase):
       def setUp(self):
           from server_modules import state_store, token_auth
           self.tmp = tempfile.NamedTemporaryFile(delete=False, suffix='.json')
           self.tmp.close()
           os.unlink(self.tmp.name)
           self.store = state_store.StateStore(self.tmp.name)
           self.auth = token_auth.TokenAuth(self.store, default_ttl_seconds=10)

       def tearDown(self):
           if os.path.exists(self.tmp.name):
               os.unlink(self.tmp.name)

       def test_issue_returns_unique_long_token(self):
           t = self.auth.issue('alice', device='iphone')
           self.assertGreater(len(t), 32)

       def test_validate_returns_identity(self):
           t = self.auth.issue('alice', device='iphone')
           ident = self.auth.validate(t)
           self.assertEqual(ident['user'], 'alice')
           self.assertEqual(ident['device'], 'iphone')

       def test_validate_rejects_garbage(self):
           self.assertIsNone(self.auth.validate('nope'))

       def test_expired_token_rejected(self):
           import time
           self.auth = type(self.auth)(self.store, default_ttl_seconds=0)
           t = self.auth.issue('alice', device='iphone')
           time.sleep(1.1)
           self.assertIsNone(self.auth.validate(t))

       def test_refresh_extends_lifetime(self):
           t = self.auth.issue('alice', device='iphone')
           t2 = self.auth.refresh(t)
           self.assertNotEqual(t, t2)
           self.assertIsNotNone(self.auth.validate(t2))
           self.assertIsNone(self.auth.validate(t),
                             "old token revoked after refresh")

       def test_revoke(self):
           t = self.auth.issue('alice', device='iphone')
           self.auth.revoke(t)
           self.assertIsNone(self.auth.validate(t))
   ```

- [ ] **Step 2: Run, confirm failure**

   ```bash
   python3 -m unittest test_server.TestTokenAuth -v
   ```

- [ ] **Step 3: Implement `server_modules/token_auth.py`**

   ```python
   """Bearer-token issuance, validation, refresh, revoke.

   Stored under state_store key 'tokens' as:
     {token: {user, device, issued_at, expires_at}}
   """
   import secrets
   import time
   from typing import Optional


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

       def validate(self, token: Optional[str]) -> Optional[dict]:
           if not token:
               return None
           rec = self._tokens().get(token)
           if not rec:
               return None
           if rec["expires_at"] <= int(time.time()):
               # Clean up expired entry opportunistically
               self.revoke(token)
               return None
           return rec

       def refresh(self, token: str) -> Optional[str]:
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
   ```

- [ ] **Step 4: Run tests**

   ```bash
   python3 -m unittest test_server.TestTokenAuth -v
   ```

   Expected: 6 PASS.

- [ ] **Step 5: Commit**

   ```bash
   git add server_modules/token_auth.py test_server.py
   git commit -m "feat(auth): bearer token with 90-day TTL, refresh, revoke"
   ```

---

## Task 8: POST /api/auth/token endpoint

**Files:**
- Modify: `server.py` (POST dispatch, handler method)
- Modify: `test_server.py`

- [ ] **Step 1: Failing HTTP test**

   ```python
   class TestAuthTokenEndpoint(unittest.TestCase):
       def setUp(self):
           from test_server import _start_test_server  # use existing helper
           self.port, self.shutdown = _start_test_server(auth='alice:secret')

       def tearDown(self):
           self.shutdown()

       def _post(self, path, body):
           import json, urllib.request, urllib.error
           req = urllib.request.Request(
               f'http://127.0.0.1:{self.port}{path}',
               data=json.dumps(body).encode(), method='POST',
               headers={'Content-Type': 'application/json'})
           try:
               with urllib.request.urlopen(req) as r:
                   return r.status, json.loads(r.read() or b'{}')
           except urllib.error.HTTPError as e:
               return e.code, json.loads(e.read() or b'{}')

       def test_correct_credentials_returns_token(self):
           code, body = self._post('/api/auth/token',
                                    {'user': 'alice', 'password': 'secret',
                                     'device': 'iphone'})
           self.assertEqual(code, 200)
           self.assertIn('token', body)
           self.assertIn('expires_at', body)

       def test_wrong_password_returns_401(self):
           code, _ = self._post('/api/auth/token',
                                 {'user': 'alice', 'password': 'wrong',
                                  'device': 'iphone'})
           self.assertEqual(code, 401)
   ```

   If `_start_test_server` doesn't exist, look at existing `TestHTTPApi` and mirror its boot pattern (likely `threading.Thread`).

- [ ] **Step 2: Confirm failure**

- [ ] **Step 3: Wire route in `server.py`**

   In POST dispatch:

   ```python
   elif self.path == "/api/auth/token":
       self._handle_auth_token()
   ```

   Add handler on the same class:

   ```python
   def _handle_auth_token(self):
       body = self._read_json_body()
       user = body.get("user", "")
       password = body.get("password", "")
       device = body.get("device", "unknown")
       if not _check_user_password(user, password):
           self.server._log.info("auth_token_denied", user=user, device=device)
           self._send_json(401, {"error": "invalid_credentials"})
           return
       if not hasattr(self.server, "_token_auth"):
           from server_modules import token_auth
           self.server._token_auth = token_auth.TokenAuth(self.server._state_store)
       token = self.server._token_auth.issue(user, device)
       rec = self.server._token_auth.validate(token)
       self.server._log.info("auth_token_issued", user=user, device=device)
       self._send_json(200, {"token": token, "expires_at": rec["expires_at"]})
   ```

   `_check_user_password` is the existing credential-check function. Locate it via:

   ```bash
   grep -n "def _check\|password" server.py | head
   ```

- [ ] **Step 4: Run tests**

   ```bash
   python3 -m unittest test_server.TestAuthTokenEndpoint -v
   ```

- [ ] **Step 5: Commit**

   ```bash
   git add server.py test_server.py
   git commit -m "feat(auth): POST /api/auth/token endpoint"
   ```

---

## Task 9: POST /api/auth/refresh endpoint + revoke endpoint

**Files:**
- Modify: `server.py`
- Modify: `test_server.py`

- [ ] **Step 1: Failing tests**

   ```python
   class TestAuthRefresh(unittest.TestCase):
       def setUp(self):
           from test_server import _start_test_server
           self.port, self.shutdown = _start_test_server(auth='alice:secret')
           import json, urllib.request
           with urllib.request.urlopen(urllib.request.Request(
                   f'http://127.0.0.1:{self.port}/api/auth/token', method='POST',
                   data=json.dumps({'user': 'alice', 'password': 'secret',
                                     'device': 'iphone'}).encode(),
                   headers={'Content-Type': 'application/json'})) as r:
               self.token = json.loads(r.read())['token']

       def tearDown(self):
           self.shutdown()

       def test_refresh_returns_new_token(self):
           import json, urllib.request
           with urllib.request.urlopen(urllib.request.Request(
                   f'http://127.0.0.1:{self.port}/api/auth/refresh', method='POST',
                   headers={'Authorization': 'Bearer ' + self.token})) as r:
               body = json.loads(r.read())
               self.assertNotEqual(body['token'], self.token)
               self.assertIn('expires_at', body)

       def test_logout_revokes(self):
           import urllib.request, urllib.error
           with urllib.request.urlopen(urllib.request.Request(
                   f'http://127.0.0.1:{self.port}/api/auth/logout', method='POST',
                   headers={'Authorization': 'Bearer ' + self.token})) as r:
               self.assertEqual(r.status, 200)
           # Token now invalid
           try:
               urllib.request.urlopen(urllib.request.Request(
                   f'http://127.0.0.1:{self.port}/api/auth/refresh', method='POST',
                   headers={'Authorization': 'Bearer ' + self.token}))
               self.fail('expected 401')
           except urllib.error.HTTPError as e:
               self.assertEqual(e.code, 401)
   ```

- [ ] **Step 2: Routes + handlers**

   In POST dispatch:

   ```python
   elif self.path == "/api/auth/refresh":
       self._handle_auth_refresh()
   elif self.path == "/api/auth/logout":
       self._handle_auth_logout()
   ```

   Handlers:

   ```python
   def _handle_auth_refresh(self):
       token = self._bearer_token()
       new = self.server._token_auth.refresh(token) if token else None
       if not new:
           self._send_json(401, {"error": "invalid_or_expired"})
           return
       rec = self.server._token_auth.validate(new)
       self._send_json(200, {"token": new, "expires_at": rec["expires_at"]})

   def _handle_auth_logout(self):
       token = self._bearer_token()
       if token:
           self.server._token_auth.revoke(token)
       self._send_json(200, {"ok": True})

   def _bearer_token(self) -> str:
       h = self.headers.get("Authorization", "")
       return h[7:].strip() if h.startswith("Bearer ") else ""
   ```

- [ ] **Step 3: Run tests, commit**

   ```bash
   python3 -m unittest test_server.TestAuthRefresh -v
   git add server.py test_server.py
   git commit -m "feat(auth): refresh and logout endpoints"
   ```

---

## Task 10: Bearer auth middleware + frontend fetch wrapper

**Files:**
- Modify: `server.py` (auth gate used by every protected route)
- Modify: `websh.js`
- Modify: `test_server.py`, `tests/frontend/test_pwa.js`

- [ ] **Step 1: Failing backend tests**

   ```python
   class TestBearerAuth(unittest.TestCase):
       def setUp(self):
           from test_server import _start_test_server
           self.port, self.shutdown = _start_test_server(auth='alice:secret')
           import json, urllib.request
           with urllib.request.urlopen(urllib.request.Request(
                   f'http://127.0.0.1:{self.port}/api/auth/token', method='POST',
                   data=json.dumps({'user': 'alice', 'password': 'secret',
                                     'device': 'iphone'}).encode(),
                   headers={'Content-Type': 'application/json'})) as r:
               self.token = json.loads(r.read())['token']

       def tearDown(self):
           self.shutdown()

       def test_bearer_token_authenticates_protected_get(self):
           import urllib.request
           with urllib.request.urlopen(urllib.request.Request(
                   f'http://127.0.0.1:{self.port}/api/config',
                   headers={'Authorization': 'Bearer ' + self.token})) as r:
               self.assertEqual(r.status, 200)

       def test_bad_bearer_rejected(self):
           import urllib.request, urllib.error
           try:
               urllib.request.urlopen(urllib.request.Request(
                   f'http://127.0.0.1:{self.port}/api/config',
                   headers={'Authorization': 'Bearer nope'}))
               self.fail('expected 401')
           except urllib.error.HTTPError as e:
               self.assertEqual(e.code, 401)
   ```

- [ ] **Step 2: Implement `_check_auth` and use it**

   Locate the existing auth check (search `cookie\|session_id\|authenticated` in `server.py`). Add:

   ```python
   def _check_auth(self):
       """Return identity dict {user, device} or None."""
       token = self._bearer_token()
       if token:
           identity = getattr(self.server, "_token_auth", None) and \
                       self.server._token_auth.validate(token)
           if identity:
               return identity
           return None  # explicit bad bearer → reject; no fallthrough
       # Existing cookie-based fallback
       cookie_user = self._existing_cookie_check()  # adapt to actual name
       if cookie_user:
           return {"user": cookie_user, "device": "cookie"}
       return None
   ```

   In each protected route, replace `if not <existing_check>:` with `if not self._check_auth():`. Search for the gate pattern:

   ```bash
   grep -n "_existing_cookie_check\|self.send_error(401)\|not authenticated" server.py
   ```

- [ ] **Step 3: Backend tests green**

   ```bash
   python3 -m unittest test_server.TestBearerAuth test_server.TestHTTPApi -v
   ```

- [ ] **Step 4: Failing jsdom test**

   Create `tests/frontend/test_pwa.js`:

   ```javascript
   const fs = require('fs');
   const path = require('path');
   const REPO = path.resolve(__dirname, '..', '..');
   const html = fs.readFileSync(path.join(REPO, 'index.html'), 'utf8');
   const js = fs.readFileSync(path.join(REPO, 'websh.js'), 'utf8');

   let passed = 0, failed = 0;
   function ok(cond, msg) {
     if (cond) passed++;
     else { failed++; console.log('FAIL: ' + msg); }
   }

   ok(js.includes('/api/auth/token'), 'websh.js calls /api/auth/token');
   ok(js.includes('Authorization') && js.includes('Bearer'),
      'websh.js sends Authorization: Bearer header');
   ok(js.includes('localStorage'), 'websh.js persists token in localStorage');
   ok(js.includes('/api/auth/refresh'), 'websh.js handles token refresh');

   console.log(`auth: ${passed} passed, ${failed} failed`);
   if (failed) process.exit(1);
   ```

- [ ] **Step 5: Implement frontend in `websh.js`**

   Near the top:

   ```javascript
   const WEBSH_TOKEN_KEY = 'websh_m_token';
   const WEBSH_TOKEN_EXP_KEY = 'websh_m_token_exp';

   function detectDeviceLabel() {
     const ua = navigator.userAgent;
     if (/iPhone/.test(ua)) return 'iPhone';
     if (/iPad/.test(ua)) return 'iPad';
     if (/Android/.test(ua)) return 'Android';
     return 'web';
   }

   function getToken() { return localStorage.getItem(WEBSH_TOKEN_KEY); }
   function setToken(t, expiresAt) {
     if (t) {
       localStorage.setItem(WEBSH_TOKEN_KEY, t);
       if (expiresAt) localStorage.setItem(WEBSH_TOKEN_EXP_KEY, String(expiresAt));
     } else {
       localStorage.removeItem(WEBSH_TOKEN_KEY);
       localStorage.removeItem(WEBSH_TOKEN_EXP_KEY);
     }
   }

   async function loginWithCredentials(user, password) {
     const r = await fetch('/api/auth/token', {
       method: 'POST',
       headers: {'Content-Type': 'application/json'},
       body: JSON.stringify({user, password, device: detectDeviceLabel()}),
     });
     if (!r.ok) throw new Error('login_failed');
     const {token, expires_at} = await r.json();
     setToken(token, expires_at);
     return token;
   }

   async function tryRefresh() {
     const t = getToken();
     if (!t) return false;
     const r = await fetch('/api/auth/refresh', {
       method: 'POST',
       headers: {'Authorization': 'Bearer ' + t},
     });
     if (!r.ok) { setToken(null); return false; }
     const {token, expires_at} = await r.json();
     setToken(token, expires_at);
     return true;
   }

   const _origFetch = window.fetch.bind(window);
   window.fetch = async (input, init) => {
     const url = typeof input === 'string' ? input : input.url;
     if (url.startsWith('/api/')) {
       const t = getToken();
       if (t) {
         init = init || {};
         init.headers = new Headers(init.headers || {});
         init.headers.set('Authorization', 'Bearer ' + t);
       }
     }
     let r = await _origFetch(input, init);
     if (r.status === 401 && url.startsWith('/api/') && url !== '/api/auth/token') {
       const refreshed = await tryRefresh();
       if (refreshed) r = await _origFetch(input, init);
     }
     return r;
   };
   ```

- [ ] **Step 6: Run tests**

   ```bash
   cd tests/frontend && node test_pwa.js && node test_connect.js
   ```

- [ ] **Step 7: Commit**

   ```bash
   git add server.py websh.js test_server.py tests/frontend/test_pwa.js
   git commit -m "feat(auth): bearer middleware + frontend fetch wrapper with refresh"
   ```

---

# Phase 3 — Push core

## Task 11: VAPID keypair generation + persistence

**Files:**
- Create: `server_modules/push.py` (keypair section only in this task)
- Modify: `test_server.py`

- [ ] **Step 1: Failing tests**

   ```python
   class TestVapidKeypair(unittest.TestCase):
       def setUp(self):
           from server_modules import state_store, push
           self.tmp = tempfile.NamedTemporaryFile(delete=False, suffix='.json')
           self.tmp.close()
           os.unlink(self.tmp.name)
           self.store = state_store.StateStore(self.tmp.name)
           self.push = push.WebPush(self.store)

       def tearDown(self):
           if os.path.exists(self.tmp.name):
               os.unlink(self.tmp.name)

       def test_keypair_generated_on_first_call(self):
           pub = self.push.public_key_uncompressed()
           self.assertEqual(len(pub), 65)
           self.assertEqual(pub[0:1], b'\x04')

       def test_keypair_persists(self):
           pub1 = self.push.public_key_uncompressed()
           from server_modules import state_store, push
           store2 = state_store.StateStore(self.tmp.name)
           push2 = push.WebPush(store2)
           self.assertEqual(push2.public_key_uncompressed(), pub1)
   ```

- [ ] **Step 2: Implement keypair section of `server_modules/push.py`**

   ```python
   """Web Push (RFC 8030) with VAPID (RFC 8292).

   This file is built up in three layered tasks:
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
           self._priv = self._load_or_create()
           self._vapid_subject = vapid_subject

       def _load_or_create(self):
           pem = self._store.get(self.STATE_KEY_PRIV)
           if pem:
               return serialization.load_pem_private_key(pem.encode("ascii"),
                                                          password=None)
           priv = ec.generate_private_key(ec.SECP256R1())
           pem = priv.private_bytes(
               encoding=serialization.Encoding.PEM,
               format=serialization.PrivateFormat.PKCS8,
               encryption_algorithm=serialization.NoEncryption(),
           ).decode("ascii")
           self._store.set(self.STATE_KEY_PRIV, pem)
           return priv

       def public_key_uncompressed(self) -> bytes:
           return self._priv.public_key().public_bytes(
               encoding=serialization.Encoding.X962,
               format=serialization.PublicFormat.UncompressedPoint,
           )

       def public_key_b64url(self) -> str:
           return _b64url(self.public_key_uncompressed()).decode("ascii")
   ```

- [ ] **Step 3: Run tests, commit**

   ```bash
   python3 -m unittest test_server.TestVapidKeypair -v
   git add server_modules/push.py test_server.py
   git commit -m "feat(push): VAPID keypair generation and persistence"
   ```

---

## Task 12: VAPID JWT signing

**Files:**
- Modify: `server_modules/push.py`
- Modify: `test_server.py`

- [ ] **Step 1: Failing test**

   ```python
   class TestVapidJwt(unittest.TestCase):
       def setUp(self):
           from server_modules import state_store, push
           self.tmp = tempfile.NamedTemporaryFile(delete=False, suffix='.json')
           self.tmp.close(); os.unlink(self.tmp.name)
           self.store = state_store.StateStore(self.tmp.name)
           self.push = push.WebPush(self.store, vapid_subject='mailto:a@b.com')

       def tearDown(self):
           if os.path.exists(self.tmp.name): os.unlink(self.tmp.name)

       def test_jwt_has_three_parts(self):
           jwt = self.push._vapid_jwt('https://push.example.com')
           self.assertEqual(jwt.count('.'), 2)

       def test_jwt_payload_includes_aud_exp_sub(self):
           import json, base64
           jwt = self.push._vapid_jwt('https://push.example.com')
           payload_b64 = jwt.split('.')[1]
           payload_b64 += '=' * (-len(payload_b64) % 4)
           payload = json.loads(base64.urlsafe_b64decode(payload_b64))
           self.assertEqual(payload['aud'], 'https://push.example.com')
           self.assertIn('exp', payload)
           self.assertEqual(payload['sub'], 'mailto:a@b.com')
   ```

- [ ] **Step 2: Append to `server_modules/push.py`**

   Add imports at top:

   ```python
   import json
   import time
   from cryptography.hazmat.primitives import hashes
   from cryptography.hazmat.primitives.asymmetric import utils as asym_utils
   ```

   Add method on `WebPush`:

   ```python
   def _vapid_jwt(self, endpoint_origin: str) -> str:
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
   ```

- [ ] **Step 3: Run tests, commit**

   ```bash
   python3 -m unittest test_server.TestVapidJwt -v
   git add server_modules/push.py test_server.py
   git commit -m "feat(push): VAPID JWT signing helper"
   ```

---

## Task 13: AES128GCM payload encryption (RFC 8291)

**Files:**
- Modify: `server_modules/push.py`
- Modify: `test_server.py`

- [ ] **Step 1: Failing test**

   ```python
   class TestPushEncrypt(unittest.TestCase):
       def setUp(self):
           from server_modules import state_store, push
           self.tmp = tempfile.NamedTemporaryFile(delete=False, suffix='.json')
           self.tmp.close(); os.unlink(self.tmp.name)
           self.store = state_store.StateStore(self.tmp.name)
           self.push = push.WebPush(self.store)

       def tearDown(self):
           if os.path.exists(self.tmp.name): os.unlink(self.tmp.name)

       def test_encrypt_produces_non_empty_blob(self):
           from cryptography.hazmat.primitives.asymmetric import ec
           from cryptography.hazmat.primitives import serialization
           import base64
           recv = ec.generate_private_key(ec.SECP256R1())
           recv_pub = recv.public_key().public_bytes(
               encoding=serialization.Encoding.X962,
               format=serialization.PublicFormat.UncompressedPoint,
           )
           sub = {
               'endpoint': 'https://push.example/abc',
               'keys': {
                   'p256dh': base64.urlsafe_b64encode(recv_pub).rstrip(b'=').decode(),
                   'auth': base64.urlsafe_b64encode(b'\x11' * 16).rstrip(b'=').decode(),
               },
           }
           blob = self.push._encrypt(sub, b'hello')
           # header (16 salt + 4 rs + 1 idlen + 65 keyid) + ciphertext (>= 1 + 16 tag)
           self.assertGreater(len(blob), 16 + 4 + 1 + 65 + 16)
   ```

- [ ] **Step 2: Append to `server_modules/push.py`**

   Add imports:

   ```python
   import os
   import struct
   from cryptography.hazmat.primitives.ciphers.aead import AESGCM
   from cryptography.hazmat.primitives.kdf.hkdf import HKDF
   ```

   Add method on `WebPush`:

   ```python
   def _encrypt(self, subscription: dict, payload_bytes: bytes) -> bytes:
       recv_pub = _b64url_decode(subscription["keys"]["p256dh"])
       auth_secret = _b64url_decode(subscription["keys"]["auth"])

       eph = ec.generate_private_key(ec.SECP256R1())
       eph_pub = eph.public_key().public_bytes(
           encoding=serialization.Encoding.X962,
           format=serialization.PublicFormat.UncompressedPoint,
       )

       recv_pub_obj = ec.EllipticCurvePublicKey.from_encoded_point(
           ec.SECP256R1(), recv_pub)
       ecdh_secret = eph.exchange(ec.ECDH(), recv_pub_obj)

       info = b"WebPush: info\x00" + recv_pub + eph_pub
       prk_key = HKDF(algorithm=hashes.SHA256(), length=32,
                      salt=auth_secret, info=info).derive(ecdh_secret)

       salt = os.urandom(16)
       cek = HKDF(algorithm=hashes.SHA256(), length=16, salt=salt,
                  info=b"Content-Encoding: aes128gcm\x00").derive(prk_key)
       nonce = HKDF(algorithm=hashes.SHA256(), length=12, salt=salt,
                    info=b"Content-Encoding: nonce\x00").derive(prk_key)

       plaintext = payload_bytes + b"\x02"
       ciphertext = AESGCM(cek).encrypt(nonce, plaintext, None)

       rs = 4096
       header = salt + struct.pack("!IB", rs, len(eph_pub)) + eph_pub
       return header + ciphertext
   ```

- [ ] **Step 3: Run tests, commit**

   ```bash
   python3 -m unittest test_server.TestPushEncrypt -v
   git add server_modules/push.py test_server.py
   git commit -m "feat(push): AES128GCM payload encryption per RFC 8291"
   ```

---

## Task 14: send() with retry/backoff + 410 cleanup callback

**Files:**
- Modify: `server_modules/push.py`
- Modify: `test_server.py`

- [ ] **Step 1: Failing tests**

   ```python
   class TestPushSend(unittest.TestCase):
       def setUp(self):
           from server_modules import state_store, push
           self.tmp = tempfile.NamedTemporaryFile(delete=False, suffix='.json')
           self.tmp.close(); os.unlink(self.tmp.name)
           self.store = state_store.StateStore(self.tmp.name)
           self.push = push.WebPush(self.store)

           from cryptography.hazmat.primitives.asymmetric import ec
           from cryptography.hazmat.primitives import serialization
           import base64
           recv = ec.generate_private_key(ec.SECP256R1())
           recv_pub = recv.public_key().public_bytes(
               encoding=serialization.Encoding.X962,
               format=serialization.PublicFormat.UncompressedPoint,
           )
           self.sub = {
               'endpoint': 'https://push.example/abc',
               'keys': {
                   'p256dh': base64.urlsafe_b64encode(recv_pub).rstrip(b'=').decode(),
                   'auth': base64.urlsafe_b64encode(b'\x22' * 16).rstrip(b'=').decode(),
               },
           }

       def tearDown(self):
           if os.path.exists(self.tmp.name): os.unlink(self.tmp.name)

       def test_send_calls_post_with_vapid(self):
           captured = {}
           def fake_post(url, body, headers):
               captured.update({'url': url, 'body': body, 'headers': headers})
               return 201, ''
           status = self.push.send(self.sub, {'msg': 'hi'}, _post=fake_post,
                                    _sleep=lambda s: None)
           self.assertEqual(status, 201)
           self.assertEqual(captured['headers']['Content-Encoding'], 'aes128gcm')
           self.assertIn('Authorization', captured['headers'])

       def test_send_retries_on_5xx(self):
           calls = []
           def flaky(url, body, headers):
               calls.append(1)
               return (503, 'service unavailable') if len(calls) < 3 else (201, '')
           status = self.push.send(self.sub, {'msg': 'hi'}, _post=flaky,
                                    _sleep=lambda s: None)
           self.assertEqual(len(calls), 3)
           self.assertEqual(status, 201)

       def test_send_gives_up_after_max_retries(self):
           def always_fail(url, body, headers):
               return 503, 'service unavailable'
           status = self.push.send(self.sub, {'msg': 'hi'}, _post=always_fail,
                                    _sleep=lambda s: None)
           self.assertEqual(status, 503)

       def test_send_invokes_cleanup_on_410(self):
           cleaned = []
           def on_410(endpoint):
               cleaned.append(endpoint)
           def post_410(url, body, headers):
               return 410, 'gone'
           status = self.push.send(self.sub, {'msg': 'hi'},
                                    _post=post_410, _sleep=lambda s: None,
                                    on_subscription_gone=on_410)
           self.assertEqual(status, 410)
           self.assertEqual(cleaned, ['https://push.example/abc'])
   ```

- [ ] **Step 2: Append to `server_modules/push.py`**

   Add imports:

   ```python
   import urllib.error
   import urllib.request
   ```

   Add the `send()` method on `WebPush`:

   ```python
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
       endpoint = subscription["endpoint"]
       from urllib.parse import urlparse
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
       for attempt, wait in enumerate(backoffs + [None]):
           status, _ = post(endpoint, body, headers)
           last_status = status
           if status in (404, 410):
               if on_subscription_gone:
                   on_subscription_gone(endpoint)
               return status
           if 200 <= status < 300:
               return status
           if 400 <= status < 500 and status != 408 and status != 429:
               # Permanent client error
               return status
           if wait is None:
               break  # out of retries
           _sleep(wait)
       return last_status
   ```

- [ ] **Step 3: Run tests, commit**

   ```bash
   python3 -m unittest test_server.TestPushSend -v
   git add server_modules/push.py test_server.py
   git commit -m "feat(push): send with retry/backoff + 410-based subscription cleanup"
   ```

---

## Task 15: push_subs persistence module + 410 callback wiring

**Files:**
- Create: `server_modules/push_subs.py`
- Modify: `test_server.py`

- [ ] **Step 1: Failing tests**

   ```python
   class TestPushSubs(unittest.TestCase):
       def setUp(self):
           from server_modules import state_store, push_subs
           self.tmp = tempfile.NamedTemporaryFile(delete=False, suffix='.json')
           self.tmp.close(); os.unlink(self.tmp.name)
           self.store = state_store.StateStore(self.tmp.name)
           self.subs = push_subs.PushSubs(self.store)

       def tearDown(self):
           if os.path.exists(self.tmp.name): os.unlink(self.tmp.name)

       def test_add_and_list(self):
           sub = {'endpoint': 'https://p/a',
                  'keys': {'p256dh': 'P', 'auth': 'A'}}
           self.subs.add('alice', 'iphone', sub)
           out = self.subs.list_for_user('alice')
           self.assertEqual(len(out), 1)

       def test_dedup_by_endpoint(self):
           sub = {'endpoint': 'https://p/a',
                  'keys': {'p256dh': 'P', 'auth': 'A'}}
           self.subs.add('alice', 'iphone', sub)
           self.subs.add('alice', 'iphone', sub)
           self.assertEqual(len(self.subs.list_for_user('alice')), 1)

       def test_remove_by_endpoint(self):
           sub = {'endpoint': 'https://p/a',
                  'keys': {'p256dh': 'P', 'auth': 'A'}}
           self.subs.add('alice', 'iphone', sub)
           self.subs.remove_by_endpoint('https://p/a')
           self.assertEqual(self.subs.list_for_user('alice'), [])
   ```

- [ ] **Step 2: Implement `server_modules/push_subs.py`**

   ```python
   """Per-user push subscription persistence."""
   import time


   class PushSubs:
       KEY = "push_subscriptions"

       def __init__(self, store):
           self._store = store

       def _all(self) -> dict:
           return self._store.read().get(self.KEY, {})

       def _save(self, data: dict) -> None:
           full = self._store.read()
           full[self.KEY] = data
           self._store.write(full)

       def add(self, user: str, device: str, subscription: dict) -> None:
           data = self._all()
           user_subs = [s for s in data.get(user, [])
                        if s["subscription"]["endpoint"] != subscription["endpoint"]]
           user_subs.append({
               "device": device,
               "subscription": subscription,
               "added_at": int(time.time()),
           })
           data[user] = user_subs
           self._save(data)

       def remove_by_endpoint(self, endpoint: str) -> None:
           """Used both for explicit unsubscribe and for 410-cleanup callback."""
           data = self._all()
           for user, lst in list(data.items()):
               data[user] = [s for s in lst
                              if s["subscription"]["endpoint"] != endpoint]
           self._save(data)

       def list_for_user(self, user: str) -> list:
           return list(self._all().get(user, []))
   ```

- [ ] **Step 3: Run tests, commit**

   ```bash
   python3 -m unittest test_server.TestPushSubs -v
   git add server_modules/push_subs.py test_server.py
   git commit -m "feat(push): subscription persistence with endpoint dedup"
   ```

---

# Phase 4 — Push endpoints

## Task 16: GET /api/push/vapid-key endpoint

**Files:**
- Modify: `server.py`
- Modify: `test_server.py`

- [ ] **Step 1: Failing test**

   ```python
   class TestVapidKeyEndpoint(unittest.TestCase):
       def setUp(self):
           from test_server import _start_test_server
           self.port, self.shutdown = _start_test_server(auth='alice:secret')

       def tearDown(self):
           self.shutdown()

       def test_returns_base64url_pubkey(self):
           import json, urllib.request
           with urllib.request.urlopen(
                   f'http://127.0.0.1:{self.port}/api/push/vapid-key') as r:
               body = json.loads(r.read())
               self.assertIn('public_key', body)
               self.assertGreaterEqual(len(body['public_key']), 80)
   ```

- [ ] **Step 2: Add route + handler**

   GET dispatch:

   ```python
   elif self.path == "/api/push/vapid-key":
       self._handle_vapid_key()
   ```

   Handler (uses lazy-init helper):

   ```python
   def _ensure_push_components(self):
       if hasattr(self.server, "_web_push"):
           return
       from server_modules import push as _p, push_subs as _ps
       self.server._web_push = _p.WebPush(self.server._state_store)
       self.server._push_subs = _ps.PushSubs(self.server._state_store)

   def _handle_vapid_key(self):
       self._ensure_push_components()
       self._send_json(200, {"public_key": self.server._web_push.public_key_b64url()})
   ```

- [ ] **Step 3: Run tests, commit**

   ```bash
   python3 -m unittest test_server.TestVapidKeyEndpoint -v
   git add server.py test_server.py
   git commit -m "feat(push): GET /api/push/vapid-key endpoint"
   ```

---

## Task 17: POST/DELETE /api/push/subscribe endpoints

**Files:**
- Modify: `server.py`
- Modify: `test_server.py`

- [ ] **Step 1: Failing tests**

   ```python
   class TestPushSubscribeEndpoint(unittest.TestCase):
       def setUp(self):
           from test_server import _start_test_server
           import json, urllib.request
           self.port, self.shutdown = _start_test_server(auth='alice:secret')
           with urllib.request.urlopen(urllib.request.Request(
                   f'http://127.0.0.1:{self.port}/api/auth/token', method='POST',
                   data=json.dumps({'user': 'alice', 'password': 'secret',
                                     'device': 'iphone'}).encode(),
                   headers={'Content-Type': 'application/json'})) as r:
               self.token = json.loads(r.read())['token']

       def tearDown(self):
           self.shutdown()

       def _req(self, method, path, body=None):
           import json, urllib.request, urllib.error
           data = json.dumps(body).encode() if body is not None else None
           req = urllib.request.Request(
               f'http://127.0.0.1:{self.port}{path}',
               data=data, method=method, headers={
                   'Authorization': 'Bearer ' + self.token,
                   'Content-Type': 'application/json',
               })
           try:
               with urllib.request.urlopen(req) as r:
                   return r.status, json.loads(r.read() or b'{}')
           except urllib.error.HTTPError as e:
               return e.code, json.loads(e.read() or b'{}')

       def test_subscribe_persists(self):
           sub = {'endpoint': 'https://push.example/abc',
                  'keys': {'p256dh': 'P', 'auth': 'A'}}
           status, _ = self._req('POST', '/api/push/subscribe', sub)
           self.assertEqual(status, 200)

       def test_unsubscribe(self):
           sub = {'endpoint': 'https://push.example/zzz',
                  'keys': {'p256dh': 'P', 'auth': 'A'}}
           self._req('POST', '/api/push/subscribe', sub)
           status, _ = self._req('DELETE', '/api/push/subscribe',
                                  {'endpoint': sub['endpoint']})
           self.assertEqual(status, 200)
   ```

- [ ] **Step 2: Add routes**

   POST dispatch:

   ```python
   elif self.path == "/api/push/subscribe":
       self._handle_push_subscribe()
   ```

   Add `do_DELETE` if missing:

   ```python
   def do_DELETE(self):
       if self.path == "/api/push/subscribe":
           self._handle_push_unsubscribe()
       else:
           self.send_error(404)
   ```

   Handlers:

   ```python
   def _handle_push_subscribe(self):
       identity = self._check_auth()
       if not identity:
           self.send_error(401); return
       sub = self._read_json_body()
       if not sub.get("endpoint") or not sub.get("keys", {}).get("p256dh"):
           self._send_json(400, {"error": "invalid_subscription"}); return
       self._ensure_push_components()
       self.server._push_subs.add(identity["user"], identity.get("device", "?"), sub)
       self.server._log.info("push_subscribed", user=identity["user"],
                              device=identity.get("device"))
       self._send_json(200, {"ok": True})

   def _handle_push_unsubscribe(self):
       identity = self._check_auth()
       if not identity:
           self.send_error(401); return
       body = self._read_json_body()
       endpoint = body.get("endpoint", "")
       if not endpoint:
           self._send_json(400, {"error": "endpoint_required"}); return
       self._ensure_push_components()
       self.server._push_subs.remove_by_endpoint(endpoint)
       self._send_json(200, {"ok": True})
   ```

- [ ] **Step 3: Run tests, commit**

   ```bash
   python3 -m unittest test_server.TestPushSubscribeEndpoint -v
   git add server.py test_server.py
   git commit -m "feat(push): POST/DELETE /api/push/subscribe endpoints"
   ```

---

## Task 18: POST /api/sessions/<id>/notify-config

**Files:**
- Modify: `server.py`
- Modify: `test_server.py`

- [ ] **Step 1: Failing test**

   ```python
   class TestNotifyConfig(unittest.TestCase):
       def setUp(self):
           from test_server import _start_test_server
           import json, urllib.request
           self.port, self.shutdown = _start_test_server(auth='alice:secret')
           with urllib.request.urlopen(urllib.request.Request(
                   f'http://127.0.0.1:{self.port}/api/auth/token', method='POST',
                   data=json.dumps({'user': 'alice', 'password': 'secret',
                                     'device': 'iphone'}).encode(),
                   headers={'Content-Type': 'application/json'})) as r:
               self.token = json.loads(r.read())['token']

       def tearDown(self):
           self.shutdown()

       def test_set_returns_200_and_state(self):
           import json, urllib.request
           with urllib.request.urlopen(urllib.request.Request(
                   f'http://127.0.0.1:{self.port}/api/sessions/sess-1/notify-config',
                   method='POST',
                   data=json.dumps({'on_hook': True}).encode(),
                   headers={'Authorization': 'Bearer ' + self.token,
                             'Content-Type': 'application/json'})) as r:
               self.assertEqual(r.status, 200)
               body = json.loads(r.read())
               self.assertTrue(body['on_hook'])
   ```

- [ ] **Step 2: Route + handler**

   ```python
   elif self.path.startswith("/api/sessions/") and self.path.endswith("/notify-config"):
       self._handle_notify_config()
   ```

   Handler:

   ```python
   def _handle_notify_config(self):
       identity = self._check_auth()
       if not identity:
           self.send_error(401); return
       parts = self.path.split("/")
       if len(parts) != 5:
           self._send_json(400, {"error": "bad_path"}); return
       session_id = parts[3]
       body = self._read_json_body()
       on_hook = bool(body.get("on_hook", False))
       state = self.server._state_store.read()
       cfg = state.setdefault("notify_config", {})
       cfg[session_id] = {"on_hook": on_hook, "user": identity["user"]}
       self.server._state_store.write(state)
       self._send_json(200, {"on_hook": on_hook})
   ```

- [ ] **Step 3: Run tests, commit**

   ```bash
   python3 -m unittest test_server.TestNotifyConfig -v
   git add server.py test_server.py
   git commit -m "feat(push): per-session notify-config endpoint"
   ```

---

# Phase 5 — Webhook + per-session secret + env injection

## Task 19: notify_webhook module with per-session secrets + rate limiting

**Files:**
- Create: `server_modules/notify_webhook.py`
- Modify: `test_server.py`

**Why:** The endpoint agents call. Per-session secret (generated at `/api/connect`, NOT a single per-server secret) limits the blast radius of a leak. Rate limiting protects the push gateway quota.

- [ ] **Step 1: Failing tests**

   ```python
   class TestNotifyWebhookModule(unittest.TestCase):
       def setUp(self):
           from server_modules import state_store, push, push_subs, notify_webhook
           self.tmp = tempfile.NamedTemporaryFile(delete=False, suffix='.json')
           self.tmp.close(); os.unlink(self.tmp.name)
           self.store = state_store.StateStore(self.tmp.name)
           self.wp = push.WebPush(self.store)
           self.subs = push_subs.PushSubs(self.store)
           self.nw = notify_webhook.NotifyWebhook(self.store, self.subs, self.wp,
                                                   rate_limit_per_min=2)

       def tearDown(self):
           if os.path.exists(self.tmp.name): os.unlink(self.tmp.name)

       def test_per_session_secret_issuance(self):
           secret = self.nw.issue_session_secret('sess-1')
           self.assertTrue(len(secret) >= 32)
           # Same call returns same secret (idempotent)
           self.assertEqual(self.nw.issue_session_secret('sess-1'), secret)

       def test_validate_session_secret(self):
           s = self.nw.issue_session_secret('sess-1')
           self.assertTrue(self.nw.validate('sess-1', s))
           self.assertFalse(self.nw.validate('sess-1', 'wrong'))
           self.assertFalse(self.nw.validate('sess-2', s))   # secret is per-session

       def test_dispatch_zero_when_no_subs(self):
           self.nw.issue_session_secret('sess-1')
           # No notify_config + no subscriptions
           sent = self.nw.dispatch('sess-1', 'stop', None)
           self.assertEqual(sent, 0)

       def test_rate_limit_per_minute(self):
           self.nw.issue_session_secret('sess-1')
           # First 2 allowed
           self.assertTrue(self.nw.consume_rate('1.2.3.4'))
           self.assertTrue(self.nw.consume_rate('1.2.3.4'))
           # 3rd blocked (limit set to 2 per min in setUp)
           self.assertFalse(self.nw.consume_rate('1.2.3.4'))
   ```

- [ ] **Step 2: Implement `server_modules/notify_webhook.py`**

   ```python
   """Webhook receiver for agent hooks, with per-session secrets and rate limiting."""
   import secrets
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
           self._minute_bucket: dict[str, deque] = {}
           self._hour_bucket: dict[str, deque] = {}

       # --- per-session secrets ------------------------------------------------
       def _secrets(self) -> dict:
           return self._store.read().get(self.SECRETS_KEY, {})

       def _save_secrets(self, secrets_dict: dict) -> None:
           data = self._store.read()
           data[self.SECRETS_KEY] = secrets_dict
           self._store.write(data)

       def issue_session_secret(self, session_id: str) -> str:
           cur = self._secrets()
           if session_id in cur:
               return cur[session_id]
           cur[session_id] = secrets.token_urlsafe(32)
           self._save_secrets(cur)
           return cur[session_id]

       def revoke_session(self, session_id: str) -> None:
           cur = self._secrets()
           cur.pop(session_id, None)
           self._save_secrets(cur)

       def validate(self, session_id: str, provided: str) -> bool:
           if not provided:
               return False
           expected = self._secrets().get(session_id)
           if not expected:
               return False
           return secrets.compare_digest(provided, expected)

       # --- rate limit ---------------------------------------------------------
       def consume_rate(self, source: str) -> bool:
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
               m.append(now); h.append(now)
               return True

       # --- dispatch -----------------------------------------------------------
       def dispatch(self, session_id: str, payload_type: str, message: str | None) -> int:
           state = self._store.read()
           cfg = state.get("notify_config", {}).get(session_id)
           if not cfg or not cfg.get("on_hook"):
               return 0
           user = cfg.get("user")
           subs = self._subs.list_for_user(user)
           sent = 0
           for sub_record in subs:
               self._push.send(
                   sub_record["subscription"],
                   {"session_id": session_id, "type": payload_type, "message": message or ""},
                   on_subscription_gone=self._subs.remove_by_endpoint,
               )
               sent += 1
           return sent
   ```

- [ ] **Step 3: Run tests, commit**

   ```bash
   python3 -m unittest test_server.TestNotifyWebhookModule -v
   git add server_modules/notify_webhook.py test_server.py
   git commit -m "feat(push): notify webhook with per-session secrets + rate limit"
   ```

---

## Task 20: POST /api/notify endpoint

**Files:**
- Modify: `server.py`
- Modify: `test_server.py`

- [ ] **Step 1: Failing HTTP tests**

   ```python
   class TestNotifyEndpoint(unittest.TestCase):
       def setUp(self):
           from test_server import _start_test_server
           self.port, self.shutdown = _start_test_server(auth='alice:secret')
           # Get a token
           import json, urllib.request
           with urllib.request.urlopen(urllib.request.Request(
                   f'http://127.0.0.1:{self.port}/api/auth/token', method='POST',
                   data=json.dumps({'user': 'alice', 'password': 'secret',
                                     'device': 'iphone'}).encode(),
                   headers={'Content-Type': 'application/json'})) as r:
               self.token = json.loads(r.read())['token']
           # Provision a per-session secret via the helper endpoint added in this task
           with urllib.request.urlopen(urllib.request.Request(
                   f'http://127.0.0.1:{self.port}/api/sessions/sess-1/issue-secret',
                   method='POST',
                   headers={'Authorization': 'Bearer ' + self.token})) as r:
               self.secret = json.loads(r.read())['secret']

       def tearDown(self):
           self.shutdown()

       def test_no_secret_returns_401(self):
           import urllib.request, urllib.error, json
           try:
               urllib.request.urlopen(urllib.request.Request(
                   f'http://127.0.0.1:{self.port}/api/notify', method='POST',
                   data=json.dumps({'session_id': 'sess-1', 'type': 'stop'}).encode(),
                   headers={'Content-Type': 'application/json'}))
               self.fail('expected 401')
           except urllib.error.HTTPError as e:
               self.assertEqual(e.code, 401)

       def test_valid_secret_returns_202(self):
           import urllib.request, json
           with urllib.request.urlopen(urllib.request.Request(
                   f'http://127.0.0.1:{self.port}/api/notify', method='POST',
                   data=json.dumps({'session_id': 'sess-1', 'type': 'stop'}).encode(),
                   headers={'Content-Type': 'application/json',
                             'X-Secret': self.secret})) as r:
               self.assertEqual(r.status, 202)

       def test_wrong_secret_returns_401(self):
           import urllib.request, urllib.error, json
           try:
               urllib.request.urlopen(urllib.request.Request(
                   f'http://127.0.0.1:{self.port}/api/notify', method='POST',
                   data=json.dumps({'session_id': 'sess-1', 'type': 'stop'}).encode(),
                   headers={'Content-Type': 'application/json',
                             'X-Secret': 'wrong'}))
               self.fail('expected 401')
           except urllib.error.HTTPError as e:
               self.assertEqual(e.code, 401)
   ```

- [ ] **Step 2: Add routes**

   POST dispatch:

   ```python
   elif self.path == "/api/notify":
       self._handle_notify()
   elif self.path.startswith("/api/sessions/") and self.path.endswith("/issue-secret"):
       self._handle_issue_session_secret()
   ```

   Handlers:

   ```python
   def _ensure_notify_components(self):
       if hasattr(self.server, "_notify"):
           return
       self._ensure_push_components()
       from server_modules import notify_webhook as nw
       self.server._notify = nw.NotifyWebhook(
           self.server._state_store, self.server._push_subs, self.server._web_push,
       )

   def _handle_issue_session_secret(self):
       identity = self._check_auth()
       if not identity:
           self.send_error(401); return
       parts = self.path.split("/")
       if len(parts) != 5:
           self._send_json(400, {"error": "bad_path"}); return
       session_id = parts[3]
       self._ensure_notify_components()
       secret = self.server._notify.issue_session_secret(session_id)
       self._send_json(200, {"secret": secret})

   def _handle_notify(self):
       self._ensure_notify_components()
       src = self.client_address[0]
       if not self.server._notify.consume_rate(src):
           self.server._log.warn("notify_rate_limited", src=src)
           self.send_response(429); self.end_headers(); return
       body = self._read_json_body()
       session_id = body.get("session_id", "")
       provided = self.headers.get("X-Secret", "")
       if not session_id or not self.server._notify.validate(session_id, provided):
           self.server._log.warn("notify_unauthorised", src=src, session=session_id)
           self.send_error(401); return
       ptype = body.get("type", "stop")
       message = body.get("message")
       sent = self.server._notify.dispatch(session_id, ptype, message)
       self.server._log.info("notify_dispatched", session=session_id,
                              type=ptype, count=sent)
       self._send_json(202, {"dispatched": sent})
   ```

- [ ] **Step 3: Run tests, commit**

   ```bash
   python3 -m unittest test_server.TestNotifyEndpoint -v
   git add server.py test_server.py
   git commit -m "feat(push): /api/notify webhook with rate limit + per-session secret validation"
   ```

---

## Task 21: Env var injection at SSH spawn (per-session secret)

**Files:**
- Create: `server_modules/ssh_command.py`
- Modify: `server.py` (locate existing SSH spawn, swap to new builder)
- Modify: `test_server.py`

- [ ] **Step 1: Find existing SSH spawn location**

   ```bash
   grep -n "ssh\|subprocess.Popen\|pty.fork\|os.execvp" server.py | head -30
   ```

   Identify the function that constructs the argv list passed to `ssh`. Note its name.

- [ ] **Step 2: Failing test**

   ```python
   class TestSshCommandBuilder(unittest.TestCase):
       def test_env_prefix_present_when_session_id_provided(self):
           from server_modules import ssh_command as sc
           cmd = sc.build(
               host='example.com', user='dev', port=22,
               session_id='sess-1',
               notify_url='https://my-websh-m/api/notify',
               notify_secret='SUPER',
           )
           joined = ' '.join(cmd)
           self.assertIn("WEBSH_SESSION_ID='sess-1'", joined)
           self.assertIn("WEBSH_NOTIFY_URL='https://my-websh-m/api/notify'", joined)
           self.assertIn("WEBSH_NOTIFY_SECRET='SUPER'", joined)

       def test_no_prefix_when_no_session_id(self):
           from server_modules import ssh_command as sc
           cmd = sc.build(host='example.com', user='dev', port=22)
           joined = ' '.join(cmd)
           self.assertNotIn("WEBSH_SESSION_ID", joined)

       def test_shell_escapes_single_quotes(self):
           from server_modules import ssh_command as sc
           cmd = sc.build(host='ex.com', user='dev', port=22, session_id="abc'def")
           joined = ' '.join(cmd)
           self.assertIn(r"WEBSH_SESSION_ID='abc'\''def'", joined)
   ```

- [ ] **Step 3: Implement `server_modules/ssh_command.py`**

   ```python
   """SSH command builder with optional websh-m env-var prefix."""


   def _q(s: str) -> str:
       return str(s).replace("'", "'\\''")


   def build(
       host: str,
       user: str = "",
       port: int = 22,
       session_id: str | None = None,
       notify_url: str | None = None,
       notify_secret: str | None = None,
       extra_options: dict | None = None,
   ) -> list[str]:
       cmd = ["ssh", "-tt"]
       if port and port != 22:
           cmd += ["-p", str(port)]
       for k, v in (extra_options or {}).items():
           cmd += ["-o", f"{k}={v}"]
       target = f"{user}@{host}" if user else host

       env_prefix_parts: list[str] = []
       if session_id:
           env_prefix_parts.append(f"WEBSH_SESSION_ID='{_q(session_id)}'")
       if notify_url:
           env_prefix_parts.append(f"WEBSH_NOTIFY_URL='{_q(notify_url)}'")
       if notify_secret:
           env_prefix_parts.append(f"WEBSH_NOTIFY_SECRET='{_q(notify_secret)}'")
       env_prefix = " ".join(env_prefix_parts)

       remote_cmd = (
           f"{env_prefix} exec $SHELL -l" if env_prefix else "exec $SHELL -l"
       )
       cmd += [target, remote_cmd]
       return cmd
   ```

- [ ] **Step 4: Run module tests**

   ```bash
   python3 -m unittest test_server.TestSshCommandBuilder -v
   ```

- [ ] **Step 5: Wire into `/api/connect` in `server.py`**

   In the connect handler, after generating `session_id`, before spawning:

   ```python
   self._ensure_notify_components()
   secret = self.server._notify.issue_session_secret(session_id)
   notify_url = "{scheme}://{host}/api/notify".format(
       scheme=("https" if self.headers.get("X-Forwarded-Proto") == "https" else "http"),
       host=self.headers.get("Host", "127.0.0.1:8765"),
   )
   from server_modules import ssh_command
   cmd = ssh_command.build(
       host=host, user=user, port=port,
       session_id=session_id,
       notify_url=notify_url,
       notify_secret=secret,
       extra_options=ssh_opts,
   )
   ```

   Replace whatever ad-hoc argv-list-building existed.

- [ ] **Step 6: Run full backend tests (regression)**

   ```bash
   python3 -m unittest test_server -v
   ```

- [ ] **Step 7: Commit**

   ```bash
   git add server_modules/ssh_command.py server.py test_server.py
   git commit -m "feat(push): env-var injection at SSH spawn with per-session secret"
   ```

---

# Phase 6 — PWA shell

## Task 22: manifest + iOS meta tags + green icon wiring

**Files:**
- Create: `assets/manifest.webmanifest`
- Modify: `index.html`
- Create: `tests/frontend/test_pwa.js` (extends Task 10's start)

- [ ] **Step 1: Create `assets/manifest.webmanifest`**

   ```json
   {
     "name": "websh-m",
     "short_name": "websh-m",
     "description": "Mobile-first SSH terminal with agent push notifications.",
     "start_url": "/?source=pwa",
     "display": "standalone",
     "background_color": "#0a1f0a",
     "theme_color": "#2da64f",
     "orientation": "any",
     "icons": [
       {
         "src": "/assets/websh-logo-green.svg",
         "sizes": "any",
         "type": "image/svg+xml",
         "purpose": "any"
       },
       {
         "src": "/assets/websh-logo-green-192.png",
         "sizes": "192x192",
         "type": "image/png",
         "purpose": "any maskable"
       }
     ]
   }
   ```

- [ ] **Step 2: Add manifest + iOS meta to `<head>` of `index.html`**

   ```html
   <link rel="manifest" href="/assets/manifest.webmanifest">
   <meta name="theme-color" content="#2da64f">
   <meta name="apple-mobile-web-app-capable" content="yes">
   <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
   <meta name="apple-mobile-web-app-title" content="websh-m">
   <link rel="apple-touch-icon" href="/assets/websh-logo-green.svg">
   ```

- [ ] **Step 3: Add a tiny raster fallback icon**

   Many platforms still want a PNG for installability. Generate from the SVG:

   ```bash
   # On dev box (Linux), one option:
   sudo apt-get install -y librsvg2-bin
   rsvg-convert -w 192 -h 192 assets/websh-logo-green.svg \
                -o assets/websh-logo-green-192.png
   ```

   Or use an online SVG-to-PNG converter. Commit the resulting PNG.

- [ ] **Step 4: Append manifest assertions to `tests/frontend/test_pwa.js`**

   ```javascript
   ok(html.includes('rel="manifest"'),
      'manifest <link> present');
   ok(html.includes('/assets/manifest.webmanifest'),
      'manifest href correct');
   ok(html.includes('apple-mobile-web-app-capable'),
      'iOS PWA-capable meta present');
   ok(html.includes('theme-color'),
      'theme-color meta present');
   ```

- [ ] **Step 5: Run tests, commit**

   ```bash
   cd tests/frontend && node test_pwa.js
   git add assets/manifest.webmanifest assets/websh-logo-green-192.png index.html \
            tests/frontend/test_pwa.js
   git commit -m "feat(pwa): web app manifest, iOS meta, green PWA icon"
   ```

---

## Task 23: service-worker.js with offline app-shell

**Files:**
- Create: `assets/service-worker.js`
- Modify: `websh.js` (register SW on load)
- Modify: `tests/frontend/test_pwa.js`

- [ ] **Step 1: Failing test**

   ```javascript
   const swSrc = fs.readFileSync(path.join(REPO, 'assets/service-worker.js'), 'utf8');
   ok(swSrc.includes("addEventListener('install'"),
      'SW has install handler');
   ok(swSrc.includes("addEventListener('activate'"),
      'SW has activate handler');
   ok(swSrc.includes("addEventListener('fetch'"),
      'SW has fetch handler for offline app-shell');
   ok(swSrc.includes('SW_VERSION') || swSrc.includes('CACHE_VERSION'),
      'SW has a versioned cache name');
   ```

- [ ] **Step 2: Implement `assets/service-worker.js`**

   ```javascript
   // websh-m service worker.
   const SW_VERSION = 'websh-m-v1';
   const APP_SHELL = [
     '/',
     '/index.html',
     '/websh.js',
     '/assets/manifest.webmanifest',
     '/assets/websh-logo-green.svg',
     '/assets/mobile.css',
     '/assets/mobile-quickreply.js',
     '/assets/push-subscription.js',
   ];

   self.addEventListener('install', (event) => {
     event.waitUntil(
       caches.open(SW_VERSION).then(c => c.addAll(APP_SHELL))
         .then(() => self.skipWaiting())
     );
   });

   self.addEventListener('activate', (event) => {
     event.waitUntil(
       caches.keys()
         .then(keys => Promise.all(keys.filter(k => k !== SW_VERSION).map(k => caches.delete(k))))
         .then(() => self.clients.claim())
     );
   });

   // App-shell caching: serve known static assets from cache when offline.
   // For /api/* requests, always pass through (no caching).
   self.addEventListener('fetch', (event) => {
     const url = new URL(event.request.url);
     if (url.pathname.startsWith('/api/')) return;  // pass through
     event.respondWith(
       caches.match(event.request).then(hit => hit || fetch(event.request))
     );
   });
   ```

- [ ] **Step 3: Register SW in `websh.js`**

   Near the top:

   ```javascript
   if ('serviceWorker' in navigator) {
     window.addEventListener('load', () => {
       navigator.serviceWorker.register('/assets/service-worker.js', {scope: '/'})
         .catch(err => console.warn('SW registration failed:', err));
     });
   }
   ```

- [ ] **Step 4: Run tests, commit**

   ```bash
   cd tests/frontend && node test_pwa.js && node test_connect.js
   git add assets/service-worker.js websh.js tests/frontend/test_pwa.js
   git commit -m "feat(pwa): service worker with versioned offline app-shell cache"
   ```

---

## Task 24: SW push event handler + notification actions

**Files:**
- Modify: `assets/service-worker.js`
- Modify: `tests/frontend/test_pwa.js`

- [ ] **Step 1: Failing test**

   ```javascript
   ok(swSrc.includes("addEventListener('push'"),
      'SW has push event handler');
   ok(swSrc.includes('showNotification'),
      'push handler shows a Notification');
   ok(swSrc.includes("'Open'") || swSrc.includes('"Open"'),
      'notification has Open action');
   ok(swSrc.includes("'Acknowledge'") || swSrc.includes('"Acknowledge"'),
      'notification has Acknowledge action');
   ```

   (Note: re-read `swSrc` at this point to pick up changes from this task.)

- [ ] **Step 2: Append to `assets/service-worker.js`**

   ```javascript
   self.addEventListener('push', (event) => {
     let payload = {};
     try { if (event.data) payload = event.data.json(); } catch (_) {}

     const title = payload.type === 'stop' ? 'Agent finished' : 'websh-m';
     const body  = payload.type === 'stop'
                    ? `Session ${payload.session_id || ''} just finished.`
                    : (payload.message || '');

     event.waitUntil(
       self.registration.showNotification(title, {
         body,
         icon: '/assets/websh-logo-green.svg',
         badge: '/assets/websh-logo-green.svg',
         tag: 'websh-m-' + (payload.session_id || 'unknown'),
         renotify: true,
         data: payload,
         actions: [
           { action: 'open',        title: 'Open' },
           { action: 'acknowledge', title: 'Acknowledge' },
         ],
       })
     );
   });
   ```

- [ ] **Step 3: Run tests, commit**

   ```bash
   cd tests/frontend && node test_pwa.js
   git add assets/service-worker.js tests/frontend/test_pwa.js
   git commit -m "feat(pwa): SW push handler with Open/Acknowledge actions"
   ```

---

## Task 25: SW notificationclick → deep-link to session tab

**Files:**
- Modify: `assets/service-worker.js`
- Modify: `tests/frontend/test_pwa.js`

- [ ] **Step 1: Failing test**

   ```javascript
   ok(swSrc.includes("addEventListener('notificationclick'"),
      'SW has notificationclick handler');
   ok(swSrc.includes('openWindow') || swSrc.includes('focus'),
      'notificationclick focuses or opens a window');
   ok(swSrc.includes("'acknowledge'") || swSrc.includes('"acknowledge"'),
      'notificationclick handles the acknowledge action explicitly');
   ```

- [ ] **Step 2: Append**

   ```javascript
   self.addEventListener('notificationclick', (event) => {
     event.notification.close();
     const action = event.action;
     const data = event.notification.data || {};
     const sessionId = data.session_id;

     if (action === 'acknowledge') {
       // Dismiss only. No window opens.
       return;
     }

     const targetUrl = sessionId ? `/?session=${encodeURIComponent(sessionId)}` : '/';
     event.waitUntil((async () => {
       const wins = await self.clients.matchAll({
         type: 'window', includeUncontrolled: true,
       });
       for (const w of wins) {
         if (sessionId) {
           w.postMessage({type: 'focus-session', session_id: sessionId});
         }
         return w.focus();
       }
       return self.clients.openWindow(targetUrl);
     })());
   });
   ```

- [ ] **Step 3: Run tests, commit**

   ```bash
   cd tests/frontend && node test_pwa.js
   git add assets/service-worker.js tests/frontend/test_pwa.js
   git commit -m "feat(pwa): notificationclick deep-link with Acknowledge handling"
   ```

---

# Phase 7 — Mobile UI

## Task 26: mobile.css responsive overrides

**Files:**
- Create: `assets/mobile.css`
- Modify: `index.html`
- Modify: `tests/frontend/test_pwa.js`

- [ ] **Step 1: Create `assets/mobile.css`**

   ```css
   /* Mobile + touch overrides for websh-m.
    * Loaded conditionally via media query in <head>.
    * Goals: edge-to-edge terminal, ≥44px tap targets, room for quick-reply,
    * safe-area-inset support for iOS notch, accessible focus rings.
    */

   /* Tabs / pane chrome */
   .pane-tab, .pane-tab-close {
     min-height: 44px;
     padding: 8px 12px;
     font-size: 14px;
   }

   /* Toolbar shrink */
   header, .header, #toolbar { padding: 6px 8px; font-size: 14px; }

   /* Terminal area: leave room for quick-reply (44px) above keyboard */
   #terminal, .xterm, .terminal-wrap {
     bottom: calc(44px + env(safe-area-inset-bottom, 0px)) !important;
   }

   /* Quick-reply bar */
   #mobile-quickreply {
     position: fixed; left: 0; right: 0;
     bottom: env(safe-area-inset-bottom, 0px);
     height: 44px;
     background: #1a1a1a;
     border-top: 1px solid #2da64f;
     display: flex; align-items: stretch; justify-content: space-around;
     z-index: 1000;
   }
   #mobile-quickreply button {
     flex: 1; background: transparent; color: #ddd; border: none;
     border-right: 1px solid #333;
     font-family: monospace; font-size: 13px; min-height: 44px;
   }
   #mobile-quickreply button:last-child { border-right: none; }
   #mobile-quickreply button:active { background: #2da64f; color: #000; }
   #mobile-quickreply button.latched { background: #2da64f; color: #000; }
   #mobile-quickreply button:focus-visible {
     outline: 2px solid #2da64f; outline-offset: -2px;
   }

   /* Install hint banner */
   #install-hint {
     position: fixed; left: 8px; right: 8px;
     bottom: calc(60px + env(safe-area-inset-bottom, 0px));
     background: #2da64f; color: #000; padding: 10px 12px;
     border-radius: 6px; font-size: 13px; z-index: 1001;
     box-shadow: 0 2px 8px rgba(0,0,0,0.5);
   }
   #install-hint .close {
     float: right; background: none; border: none; color: #000;
     font-size: 22px; line-height: 1; padding: 4px 8px;
   }
   ```

- [ ] **Step 2: Conditional load in `index.html` `<head>`**

   ```html
   <link rel="stylesheet" href="/assets/mobile.css"
         media="(max-width: 768px) or (pointer: coarse)">
   ```

- [ ] **Step 3: Append assertions**

   ```javascript
   ok(html.includes('href="/assets/mobile.css"'),
      'mobile.css linked');
   ok(html.match(/href="\/assets\/mobile\.css"[\s\S]*?media=/),
      'mobile.css has media query');
   ```

- [ ] **Step 4: Run tests, commit**

   ```bash
   cd tests/frontend && node test_pwa.js
   git add assets/mobile.css index.html tests/frontend/test_pwa.js
   git commit -m "feat(mobile): responsive CSS with iOS safe-area + a11y focus"
   ```

---

## Task 27: mobile-quickreply.js with ARIA + Ctrl-latch

**Files:**
- Create: `assets/mobile-quickreply.js`
- Modify: `index.html` (DOM container + script tag)
- Modify: `tests/frontend/test_pwa.js`

- [ ] **Step 1: Failing test**

   ```javascript
   const {JSDOM} = require('jsdom');
   const quickJs = fs.readFileSync(path.join(REPO, 'assets/mobile-quickreply.js'), 'utf8');
   const dom = new JSDOM(
     '<!doctype html><html><body><div id="mobile-quickreply"></div></body></html>',
     {runScripts: 'outside-only'},
   );
   const win = dom.window;
   const sent = [];
   win.websh_sendKey = s => sent.push(s);
   win.eval(quickJs);
   win.WebshQuickReply.init();
   const bar = win.document.getElementById('mobile-quickreply');
   ok(bar.children.length >= 6, 'bar has ≥6 buttons');
   const tab = [...bar.children].find(b => b.textContent === 'Tab');
   ok(!!tab.getAttribute('aria-label'), 'Tab button has aria-label');
   tab.click();
   ok(sent.includes('\t'), 'Tab tap sends \\t');

   sent.length = 0;
   const ctrl = [...bar.children].find(b => b.textContent === 'Ctrl');
   ctrl.click();
   ok(ctrl.classList.contains('latched'), 'Ctrl latches');
   win.WebshQuickReply.handleNextChar('c');
   ok(sent.includes(String.fromCharCode(3)), 'Ctrl+c sends 0x03');
   ok(!ctrl.classList.contains('latched'), 'latch clears after use');
   ```

- [ ] **Step 2: Implement `assets/mobile-quickreply.js`**

   ```javascript
   // Quick-reply bar above the on-screen keyboard.
   // window.websh_sendKey(str) is provided by the host page to forward to xterm.

   (function () {
     const KEYS = [
       {label: 'Esc',  aria: 'Send Escape',           send: '\x1b'},
       {label: 'Ctrl', aria: 'Latch Control modifier', latch: 'ctrl'},
       {label: 'Tab',  aria: 'Send Tab',              send: '\t'},
       {label: '↑',    aria: 'Send arrow up',         send: '\x1b[A'},
       {label: '↓',    aria: 'Send arrow down',       send: '\x1b[B'},
       {label: '|',    aria: 'Send pipe character',   send: '|'},
     ];

     let latch = null;
     const buttons = {};

     function send(s) {
       if (typeof window.websh_sendKey === 'function') window.websh_sendKey(s);
     }
     function clearLatch() {
       latch = null;
       for (const b of Object.values(buttons)) b.classList.remove('latched');
     }
     function handleNextChar(ch) {
       if (latch === 'ctrl') {
         const c = ch.toLowerCase();
         if (c >= 'a' && c <= 'z') {
           send(String.fromCharCode(c.charCodeAt(0) - 96));
           clearLatch();
           return true;
         }
       }
       clearLatch();
       return false;
     }

     function init() {
       const bar = document.getElementById('mobile-quickreply');
       if (!bar) return;
       bar.setAttribute('role', 'toolbar');
       bar.setAttribute('aria-label', 'Terminal quick reply');
       bar.innerHTML = '';
       for (const k of KEYS) {
         const btn = document.createElement('button');
         btn.textContent = k.label;
         btn.setAttribute('aria-label', k.aria);
         btn.setAttribute('type', 'button');
         btn.addEventListener('click', () => {
           if (k.latch) {
             if (latch === k.latch) clearLatch();
             else { clearLatch(); latch = k.latch; btn.classList.add('latched'); }
           } else {
             send(k.send); clearLatch();
           }
         });
         bar.appendChild(btn);
         buttons[k.label] = btn;
       }
     }

     window.WebshQuickReply = {init, handleNextChar, _latch: () => latch};
   })();
   ```

- [ ] **Step 3: DOM container + script in `index.html`**

   Just before `</body>`:

   ```html
   <div id="mobile-quickreply"></div>
   <script src="/assets/mobile-quickreply.js" defer></script>
   ```

- [ ] **Step 4: Run tests, commit**

   ```bash
   cd tests/frontend && node test_pwa.js
   git add assets/mobile-quickreply.js index.html tests/frontend/test_pwa.js
   git commit -m "feat(mobile): quick-reply bar with ARIA labels and Ctrl-latch"
   ```

---

## Task 28: Wire quick-reply into xterm input via `websh.js`

**Files:**
- Modify: `websh.js`
- Modify: `tests/frontend/test_pwa.js`

- [ ] **Step 1: Failing assertions**

   ```javascript
   ok(jsSrc.includes('websh_sendKey'),
      'websh.js exposes websh_sendKey');
   ok(jsSrc.includes('WebshQuickReply.init'),
      'websh.js initialises the quick-reply bar');
   ok(jsSrc.includes('WebshQuickReply.handleNextChar'),
      'websh.js routes keystrokes through latch check');
   ```

- [ ] **Step 2: Wire into existing onData**

   Find the existing `term.onData(...)` handler (search `onData(`). Wrap:

   ```javascript
   term.onData((data) => {
     if (window.WebshQuickReply &&
         data.length === 1 &&
         window.WebshQuickReply.handleNextChar(data)) {
       return;
     }
     sendInput(data);   // existing sender
   });

   window.websh_sendKey = (s) => sendInput(s);

   window.addEventListener('DOMContentLoaded', () => {
     if (window.WebshQuickReply) window.WebshQuickReply.init();
   });
   ```

   Adapt `sendInput` to whatever websh.js currently calls for `/api/input`.

- [ ] **Step 3: Run tests, commit**

   ```bash
   cd tests/frontend && node test_pwa.js && node test_connect.js
   git add websh.js tests/frontend/test_pwa.js
   git commit -m "feat(mobile): wire quick-reply bar into xterm input pipeline"
   ```

---

# Phase 8 — Frontend push integration

## Task 29: push-subscription.js page-side helper

**Files:**
- Create: `assets/push-subscription.js`
- Modify: `index.html`
- Modify: `tests/frontend/test_pwa.js`

- [ ] **Step 1: Failing test**

   ```javascript
   const pushSrc = fs.readFileSync(path.join(REPO, 'assets/push-subscription.js'), 'utf8');
   ok(pushSrc.includes('Notification.requestPermission'),
      'requests notification permission');
   ok(pushSrc.includes('pushManager'),
      'uses PushManager');
   ok(pushSrc.includes('/api/push/vapid-key'),
      'fetches VAPID public key');
   ok(pushSrc.includes('/api/push/subscribe'),
      'POSTs subscription to backend');
   ok(pushSrc.includes('WebshPush'),
      'exposes window.WebshPush');
   ```

- [ ] **Step 2: Implement `assets/push-subscription.js`**

   ```javascript
   // Page-side helpers for Web Push.
   // Exposes window.WebshPush = { subscribe, unsubscribe, isSubscribed, listen }.
   (function () {
     function b64urlToUint8(b64url) {
       const pad = '='.repeat((4 - b64url.length % 4) % 4);
       const b64 = (b64url + pad).replace(/-/g, '+').replace(/_/g, '/');
       const raw = atob(b64);
       const arr = new Uint8Array(raw.length);
       for (let i = 0; i < raw.length; i++) arr[i] = raw.charCodeAt(i);
       return arr;
     }

     async function reg() {
       if (!('serviceWorker' in navigator)) throw new Error('no_sw');
       return navigator.serviceWorker.ready;
     }

     async function subscribe() {
       if (Notification.permission !== 'granted') {
         const p = await Notification.requestPermission();
         if (p !== 'granted') throw new Error('permission_denied');
       }
       const r = await reg();
       const keyResp = await fetch('/api/push/vapid-key');
       const {public_key} = await keyResp.json();
       const sub = await r.pushManager.subscribe({
         userVisibleOnly: true,
         applicationServerKey: b64urlToUint8(public_key),
       });
       await fetch('/api/push/subscribe', {
         method: 'POST',
         headers: {'Content-Type': 'application/json'},
         body: JSON.stringify(sub.toJSON()),
       });
       return sub;
     }

     async function unsubscribe() {
       const r = await reg();
       const sub = await r.pushManager.getSubscription();
       if (!sub) return;
       await fetch('/api/push/subscribe', {
         method: 'DELETE',
         headers: {'Content-Type': 'application/json'},
         body: JSON.stringify({endpoint: sub.endpoint}),
       });
       await sub.unsubscribe();
     }

     async function isSubscribed() {
       const r = await reg();
       return !!(await r.pushManager.getSubscription());
     }

     function listen(onFocusSession) {
       if (!('serviceWorker' in navigator)) return;
       navigator.serviceWorker.addEventListener('message', (event) => {
         if (event.data && event.data.type === 'focus-session') {
           onFocusSession(event.data.session_id);
         }
       });
     }

     window.WebshPush = {subscribe, unsubscribe, isSubscribed, listen};
   })();
   ```

- [ ] **Step 3: Load it in `index.html`**

   ```html
   <script src="/assets/push-subscription.js" defer></script>
   ```

- [ ] **Step 4: Run tests, commit**

   ```bash
   cd tests/frontend && node test_pwa.js
   git add assets/push-subscription.js index.html tests/frontend/test_pwa.js
   git commit -m "feat(push): page-side subscription helper module"
   ```

---

## Task 30: Per-session "Notify when finished" toggle + SW message listener

**Files:**
- Modify: `websh.js`
- Modify: `tests/frontend/test_pwa.js`

- [ ] **Step 1: Failing test**

   ```javascript
   ok(jsSrc.includes('/notify-config'),
      'websh.js calls notify-config endpoint');
   ok(jsSrc.includes('WebshPush.subscribe'),
      'websh.js triggers subscribe when toggle enabled');
   ok(jsSrc.includes('on_hook'),
      'websh.js sends on_hook field');
   ok(jsSrc.includes('focus-session') || jsSrc.includes('WebshPush.listen'),
      'websh.js listens for focus-session messages from SW');
   ```

- [ ] **Step 2: Implement (adapt to actual settings-sheet markup)**

   In `websh.js`:

   ```javascript
   async function toggleSessionNotify(sessionId, enabled) {
     if (enabled) {
       try { await window.WebshPush.subscribe(); }
       catch (e) {
         alert('Could not enable notifications: ' + e.message);
         return false;
       }
     }
     const r = await fetch(`/api/sessions/${encodeURIComponent(sessionId)}/notify-config`, {
       method: 'POST',
       headers: {'Content-Type': 'application/json'},
       body: JSON.stringify({on_hook: enabled}),
     });
     return r.ok;
   }

   if (window.WebshPush) {
     window.WebshPush.listen((sessionId) => {
       if (typeof selectTabBySessionId === 'function') {
         selectTabBySessionId(sessionId);
       }
     });
   }
   ```

   Add the checkbox to whichever per-session settings sheet exists (search for "Persistent" toggle to find the right spot).

- [ ] **Step 3: Run tests, commit**

   ```bash
   cd tests/frontend && node test_pwa.js && node test_connect.js
   git add websh.js tests/frontend/test_pwa.js
   git commit -m "feat(push): per-session Notify toggle + SW focus-session listener"
   ```

---

## Task 31: Setup-push modal with multi-agent snippet (Claude/Codex/Aider)

**Files:**
- Modify: `index.html` (toolbar button)
- Modify: `websh.js` (modal logic)
- Modify: `tests/frontend/test_pwa.js`

- [ ] **Step 1: Failing test**

   ```javascript
   ok(jsSrc.includes('openPushSetupModal'),
      'modal opener exposed');
   ok(jsSrc.includes('/issue-secret'),
      'modal calls /api/sessions/<id>/issue-secret');
   ok(jsSrc.includes('Claude') && jsSrc.includes('Codex'),
      'modal mentions Claude + Codex (Aider too)');
   ```

- [ ] **Step 2: Add toolbar button + modal code**

   In `websh.js`:

   ```javascript
   async function openPushSetupModal(sessionId) {
     // Get a fresh per-session secret (idempotent for that session)
     const r = await fetch(`/api/sessions/${encodeURIComponent(sessionId)}/issue-secret`, {
       method: 'POST',
     });
     if (!r.ok) {
       alert('Could not issue session secret: HTTP ' + r.status);
       return;
     }
     const {secret} = await r.json();
     const url = `${location.origin}/api/notify`;

     // Common curl call referenced by every snippet
     const curlCmd = `curl -fsS -X POST "$WEBSH_NOTIFY_URL" -H "X-Secret: $WEBSH_NOTIFY_SECRET" -d "{\\"session_id\\":\\"$WEBSH_SESSION_ID\\",\\"type\\":\\"stop\\"}"`;

     const claudeJson = JSON.stringify({
       hooks: { Stop: [{ matcher: '', hooks: [{ type: 'command', command: curlCmd }] }] }
     }, null, 2);

     const codexHint = '# In your Codex CLI config / shell wrapper, on agent exit:\n' + curlCmd;
     const aiderHint = '# In ~/.aider.conf.yml under post_session_command:\npost_session_command: |\n  ' + curlCmd;

     const dialog = document.createElement('div');
     dialog.id = 'push-setup-modal';
     dialog.innerHTML = `
       <h2>Enable agent push for this session</h2>
       <p>Notify URL: <code>${url}</code><br>
         The per-session secret is injected as <code>$WEBSH_NOTIFY_SECRET</code> automatically.</p>

       <h3>Claude Code (~/.claude/settings.json)</h3>
       <pre id="snippet-claude">${claudeJson.replace(/</g, '&lt;')}</pre>
       <button data-copy="snippet-claude">Copy Claude snippet</button>

       <h3>Codex CLI</h3>
       <pre id="snippet-codex">${codexHint.replace(/</g, '&lt;')}</pre>
       <button data-copy="snippet-codex">Copy Codex snippet</button>

       <h3>Aider (~/.aider.conf.yml)</h3>
       <pre id="snippet-aider">${aiderHint.replace(/</g, '&lt;')}</pre>
       <button data-copy="snippet-aider">Copy Aider snippet</button>

       <hr>
       <button id="push-setup-close">Close</button>
     `;
     document.body.appendChild(dialog);

     dialog.querySelectorAll('[data-copy]').forEach(btn => {
       btn.onclick = () => {
         const id = btn.getAttribute('data-copy');
         navigator.clipboard.writeText(document.getElementById(id).textContent);
       };
     });
     document.getElementById('push-setup-close').onclick = () => dialog.remove();
   }

   window.openPushSetupModal = openPushSetupModal;
   ```

   In `index.html`, add toolbar button near other session controls:

   ```html
   <button id="btn-push-setup" onclick="openPushSetupModal(currentSessionId())">Setup push</button>
   ```

- [ ] **Step 3: Run tests, commit**

   ```bash
   cd tests/frontend && node test_pwa.js
   git add index.html websh.js tests/frontend/test_pwa.js
   git commit -m "feat(push): setup-push modal with Claude/Codex/Aider snippets"
   ```

---

# Phase 9 — iOS install hint

## Task 32: iOS Add-to-Home-Screen hint banner

**Files:**
- Modify: `websh.js`
- Modify: `tests/frontend/test_pwa.js`

- [ ] **Step 1: Failing test**

   ```javascript
   ok(jsSrc.includes('install-hint'),
      'install hint element id present');
   ok(jsSrc.includes('standalone') || jsSrc.includes('display-mode'),
      'detects PWA installed state');
   ok(jsSrc.includes('sessionStorage'),
      'remembers dismissal for the session');
   ```

- [ ] **Step 2: Add hint logic**

   ```javascript
   function isPwaInstalled() {
     if (window.matchMedia && window.matchMedia('(display-mode: standalone)').matches) return true;
     if (window.navigator.standalone === true) return true;
     return false;
   }
   function isIos() {
     return /iPad|iPhone|iPod/.test(navigator.userAgent) && !window.MSStream;
   }
   function maybeShowInstallHint() {
     if (isPwaInstalled()) return;
     if (sessionStorage.getItem('install-hint-dismissed')) return;
     const el = document.createElement('div');
     el.id = 'install-hint';
     el.innerHTML = isIos()
       ? 'Add websh-m to your home screen for push notifications. Tap <strong>Share</strong> → <strong>Add to Home Screen</strong>. <button class="close" aria-label="dismiss">&times;</button>'
       : 'Install websh-m as an app from your browser menu to enable push. <button class="close" aria-label="dismiss">&times;</button>';
     document.body.appendChild(el);
     el.querySelector('.close').onclick = () => {
       sessionStorage.setItem('install-hint-dismissed', '1');
       el.remove();
     };
   }
   window.addEventListener('DOMContentLoaded', maybeShowInstallHint);
   ```

- [ ] **Step 3: Run tests, commit**

   ```bash
   cd tests/frontend && node test_pwa.js
   git add websh.js tests/frontend/test_pwa.js
   git commit -m "feat(pwa): iOS Add-to-Home-Screen hint banner"
   ```

---

# Phase 10 — Docs

## Task 33: ARCHITECTURE.md + SECURITY.md + CHANGELOG.md

**Files:**
- Create: `docs/ARCHITECTURE.md`
- Create: `docs/SECURITY.md`
- Create: `CHANGELOG.md`

- [ ] **Step 1: Create `docs/ARCHITECTURE.md`**

   ```markdown
   # websh-m Architecture

   ## Module map

   ```
   server.py                      # HTTP dispatcher (legacy single-file router)
   server_modules/
   ├── state_store.py             # Atomic JSON state file
   ├── struct_log.py              # JSON-line structured logger
   ├── token_auth.py              # Bearer token issue/validate/refresh/revoke
   ├── push.py                    # VAPID + AES128GCM + retry/410-cleanup sender
   ├── push_subs.py               # Per-user subscription persistence
   ├── notify_webhook.py          # Per-session secrets, rate limit, dispatch
   └── ssh_command.py             # ssh argv builder with env-var injection
   ```

   ## Data flow: agent finishes → push lands on phone

   1. websh-m spawns SSH with `WEBSH_*` env vars inlined; `notify_webhook.issue_session_secret()` generates a fresh secret per `/api/connect`.
   2. Agent (Claude/Codex/Aider) runs inside the session. Its Stop hook curl-POSTs `/api/notify` with the session's secret.
   3. `notify_webhook.validate()` checks the secret; `dispatch()` looks up subscribers via `notify_config[session_id].user → push_subs.list_for_user(user)`.
   4. `push.send()` encrypts each payload (AES128GCM, RFC 8291), signs a VAPID JWT (RFC 8292), POSTs to the browser's push service endpoint. Retries on 5xx with exponential backoff (1s, 5s, 30s). 404/410 trigger `push_subs.remove_by_endpoint()`.
   5. Browser push service delivers to the device. SW `push` event fires, shows a notification with Open/Acknowledge actions.
   6. User taps Open → `notificationclick` opens the PWA at `/?session=<id>` or focuses the existing tab.

   ## State storage

   All persistent state lives in a single JSON file (default `~/.websh-m/state.json`, override via `WEBSH_M_STATE`). Top-level keys:

   - `vapid_private_pem` — VAPID keypair PEM.
   - `tokens` — issued bearer tokens with `{user, device, issued_at, expires_at}`.
   - `push_subscriptions` — per-user lists of `{device, subscription, added_at}`.
   - `notify_config` — per-session `{on_hook, user}`.
   - `session_secrets` — per-session webhook secrets.

   Atomic writes via `os.replace(tmp, path)`. Single-process server, threading.Lock guards concurrent reads/writes. Migration to SQLite is a v0.2 candidate.

   ## Security model

   - Bearer tokens have a 90-day TTL; refresh extends; logout revokes.
   - Webhook secret is per-session, validated with `secrets.compare_digest`.
   - Rate limit on `/api/notify` (default 10/min, 100/hour per source IP).
   - Push gateway only sees encrypted payloads (AES128GCM with per-recipient ECDH key).
   - All secrets at rest in `state.json` — protect file permissions (mode 0600). Document in DEPLOY.md.
   ```

- [ ] **Step 2: Create `docs/SECURITY.md`**

   ```markdown
   # Security policy

   ## Reporting a vulnerability

   Please email **security@gorev.space** with details. Do not file a public GitHub issue for security bugs.

   We aim to acknowledge within 72 hours and patch within 30 days for high-severity issues.

   ## Scope

   - websh-m server (HTTP API, push delivery, env-var injection)
   - PWA client (auth flow, service worker)
   - Default deploy artifacts (Docker, systemd)

   Out of scope: bugs that require already-authenticated administrative access; bugs in third-party agents (Claude Code, Codex, Aider).
   ```

- [ ] **Step 3: Create `CHANGELOG.md`**

   ```markdown
   # Changelog

   All notable changes to this project will be documented in this file. The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

   ## [Unreleased]

   ## [0.1.0] — 2026-05-XX

   ### Added
   - Forked from `gorevds/websh`; rebranded as `websh-m`.
   - PWA shell: manifest, service worker (offline app-shell, push handler, notificationclick).
   - Mobile-responsive CSS overrides; quick-reply bar with ARIA labels.
   - iOS "Add to Home Screen" hint banner.
   - Bearer-token auth with 90-day TTL, refresh, revoke.
   - Web Push (RFC 8030) with VAPID (RFC 8292) and AES128GCM payload encryption (RFC 8291).
   - Per-session webhook secrets injected as `WEBSH_*` env vars at SSH spawn.
   - `/api/notify` webhook with rate limiting + secret validation.
   - Notification actions: Open (deep-links to session tab) + Acknowledge.
   - Push delivery resilience: retry with exponential backoff; 410-based subscription cleanup.
   - Structured JSON logging.
   - Dockerfile, systemd unit, nginx config example.
   - Lint pipeline: ruff + black + pre-commit + CI lint job.
   - Docs: ARCHITECTURE.md, DEPLOY.md, SECURITY.md, push-setup.md.
   ```

- [ ] **Step 4: Commit**

   ```bash
   git add docs/ARCHITECTURE.md docs/SECURITY.md CHANGELOG.md
   git commit -m "docs: ARCHITECTURE, SECURITY, CHANGELOG for v0.1.0"
   ```

---

## Task 34: DEPLOY.md + push-setup.md

**Files:**
- Create: `docs/DEPLOY.md`
- Create: `docs/push-setup.md`
- Create: `deploy/nginx/websh-m.conf`

- [ ] **Step 1: Create `deploy/nginx/websh-m.conf`**

   ```nginx
   # Reverse-proxy for websh-m. Adjust server_name + cert paths.
   server {
       listen 443 ssl http2;
       server_name websh-m.example.com;

       ssl_certificate /etc/letsencrypt/live/websh-m.example.com/fullchain.pem;
       ssl_certificate_key /etc/letsencrypt/live/websh-m.example.com/privkey.pem;

       location / {
           proxy_pass http://127.0.0.1:8765;
           proxy_http_version 1.1;
           proxy_set_header Host              $host;
           proxy_set_header X-Real-IP         $remote_addr;
           proxy_set_header X-Forwarded-For   $proxy_add_x_forwarded_for;
           proxy_set_header X-Forwarded-Proto $scheme;
       }

       # Critical: disable buffering for SSE so streamed output reaches the client.
       location /api/stream {
           proxy_pass http://127.0.0.1:8765;
           proxy_http_version 1.1;
           proxy_buffering off;
           proxy_cache off;
           gzip off;
           proxy_read_timeout 24h;
           proxy_set_header Host              $host;
           proxy_set_header X-Real-IP         $remote_addr;
           proxy_set_header X-Forwarded-For   $proxy_add_x_forwarded_for;
           proxy_set_header X-Forwarded-Proto $scheme;
       }
   }
   server {
       listen 80;
       server_name websh-m.example.com;
       return 301 https://$host$request_uri;
   }
   ```

- [ ] **Step 2: Create `docs/DEPLOY.md`**

   ```markdown
   # Deploying websh-m

   Three supported paths.

   ## 1. Docker (recommended)

   ```bash
   docker pull ghcr.io/gorevds/websh-m:0.1.0
   docker run -d --name websh-m \
     -p 127.0.0.1:8765:8765 \
     -v /opt/websh-m:/home/websh \
     -e WEBSH_M_STATE=/home/websh/state.json \
     -e WEBSH_M_CONFIG=/home/websh/config.json \
     ghcr.io/gorevds/websh-m:0.1.0
   ```

   Front with nginx (template at `deploy/nginx/websh-m.conf`). HTTPS is mandatory — browsers require it for Service Worker registration.

   ## 2. systemd

   ```bash
   sudo useradd -r -s /usr/sbin/nologin websh
   sudo mkdir -p /opt/websh-m /var/lib/websh-m
   sudo chown websh:websh /var/lib/websh-m
   git clone https://github.com/gorevds/websh-m /opt/websh-m
   cd /opt/websh-m
   sudo -u websh pip install --user -r requirements.txt
   sudo cp deploy/systemd/websh-m.service /etc/systemd/system/
   sudo systemctl daemon-reload
   sudo systemctl enable --now websh-m
   ```

   ## 3. Development

   ```bash
   git clone https://github.com/gorevds/websh-m
   cd websh-m
   pip install -r requirements.txt
   python3 server.py
   ```

   ## Configuration

   - `WEBSH_M_STATE` — path to the persistent state file. Default `~/.websh-m/state.json`.
   - `WEBSH_M_CONFIG` — path to `config.json` (server-side connection profiles, same format as `websh.json.example`).
   - Plus all websh env vars (`MAX_SESSIONS`, `SESSION_TIMEOUT`, etc.).

   ## Backup and restore

   Everything persistent is in **one file**: `$WEBSH_M_STATE`. Back it up by `cp`. To restore: stop service, replace the file, start service. PWAs subscribed before restoration continue working (VAPID keypair restored too).

   ## File permissions

   The state file holds bearer tokens and the VAPID private key. Set mode 0600:

   ```bash
   chmod 600 /opt/websh-m/state.json
   ```

   ## iOS push gotchas

   - Push only works for **installed PWAs** (Add to Home Screen). Browser tab does not receive push.
   - iOS Safari 16.4 or newer required.
   - Notification permission must be granted while running from the home-screen icon (not from the Safari tab).
   - If push silently stops working, try: re-open from home-screen icon, go to Settings → websh-m → Notifications → toggle off/on.
   ```

- [ ] **Step 3: Create `docs/push-setup.md`**

   Already drafted in the modal logic; put the same content here so it's discoverable on GitHub:

   ```markdown
   # Enabling agent push notifications

   When you connect from websh-m, three environment variables are injected into the remote shell:

   - `WEBSH_NOTIFY_URL` — full URL of your websh-m server's `/api/notify` endpoint.
   - `WEBSH_NOTIFY_SECRET` — per-session secret (fresh on every `/api/connect`).
   - `WEBSH_SESSION_ID` — the session this hook should report under.

   Configure your agent to curl the notify endpoint on completion.

   ## Claude Code

   Append to `~/.claude/settings.json` on the remote machine:

   ```json
   {
     "hooks": {
       "Stop": [{
         "matcher": "",
         "hooks": [{
           "type": "command",
           "command": "curl -fsS -X POST \"$WEBSH_NOTIFY_URL\" -H \"X-Secret: $WEBSH_NOTIFY_SECRET\" -d \"{\\\"session_id\\\":\\\"$WEBSH_SESSION_ID\\\",\\\"type\\\":\\\"stop\\\"}\""
         }]
       }]
     }
   }
   ```

   ## Codex CLI

   Wrap your codex invocation:

   ```sh
   codex run "$@"
   curl -fsS -X POST "$WEBSH_NOTIFY_URL" -H "X-Secret: $WEBSH_NOTIFY_SECRET" \
     -d "{\"session_id\":\"$WEBSH_SESSION_ID\",\"type\":\"stop\"}"
   ```

   ## Aider

   In `~/.aider.conf.yml`:

   ```yaml
   post_session_command: |
     curl -fsS -X POST "$WEBSH_NOTIFY_URL" -H "X-Secret: $WEBSH_NOTIFY_SECRET" \
       -d "{\"session_id\":\"$WEBSH_SESSION_ID\",\"type\":\"stop\"}"
   ```

   ## Custom agents

   The webhook contract is:

   - POST `$WEBSH_NOTIFY_URL`
   - Header `X-Secret: $WEBSH_NOTIFY_SECRET`
   - JSON body: `{"session_id": "<WEBSH_SESSION_ID>", "type": "stop"|"input_needed", "message": "<optional preview>"}`

   Hook anything that emits a "done" signal to this shape.
   ```

- [ ] **Step 4: Commit**

   ```bash
   git add docs/DEPLOY.md docs/push-setup.md deploy/nginx/websh-m.conf
   git commit -m "docs: DEPLOY.md + push-setup.md + nginx config example"
   ```

---

# Phase 11 — Operations: Docker + systemd update

## Task 35: Update Dockerfile + systemd unit for websh-m

**Files:**
- Modify: `deploy/Dockerfile`
- Modify: `deploy/systemd/websh-m.service`

- [ ] **Step 1: Update Dockerfile**

   The forked Dockerfile probably looks like the original websh one. Update for websh-m:

   ```dockerfile
   FROM python:3-slim

   RUN apt-get update && apt-get install -y --no-install-recommends \
           openssh-client \
       && rm -rf /var/lib/apt/lists/*

   RUN useradd -r -m -d /home/websh -s /bin/false websh

   WORKDIR /app
   COPY requirements.txt .
   RUN pip install --no-cache-dir -r requirements.txt

   COPY server.py index.html websh.js ./
   COPY assets/ ./assets/
   COPY server_modules/ ./server_modules/

   USER websh

   ENV PORT=8765 HOST=0.0.0.0 \
       SESSION_TIMEOUT=300 MAX_SESSIONS=10 \
       WEBSH_M_STATE=/home/websh/state.json

   EXPOSE 8765

   CMD ["python3", "server.py"]
   ```

- [ ] **Step 2: Update systemd unit**

   `deploy/systemd/websh-m.service`:

   ```ini
   [Unit]
   Description=websh-m — mobile PWA + push for SSH agents
   After=network.target

   [Service]
   Type=simple
   User=websh
   Group=websh
   WorkingDirectory=/opt/websh-m
   Environment=PORT=8765 HOST=127.0.0.1
   Environment=WEBSH_M_STATE=/var/lib/websh-m/state.json
   Environment=MAX_SESSIONS=20
   ExecStart=/usr/bin/python3 /opt/websh-m/server.py
   Restart=on-failure
   RestartSec=5

   # Hardening
   ProtectSystem=strict
   PrivateTmp=yes
   ReadWritePaths=/tmp /var/lib/websh-m
   NoNewPrivileges=yes
   ProtectHome=yes
   PrivateDevices=yes

   [Install]
   WantedBy=multi-user.target
   ```

- [ ] **Step 3: Build smoke test**

   ```bash
   docker build -t websh-m-test -f deploy/Dockerfile .
   docker run --rm -d -p 8767:8765 --name websh-m-smoke websh-m-test
   sleep 2
   curl -s http://127.0.0.1:8767/api/ping
   docker stop websh-m-smoke
   ```

   Expected: `/api/ping` returns 200 with `{"ok": true}` or similar.

- [ ] **Step 4: Commit**

   ```bash
   git add deploy/Dockerfile deploy/systemd/websh-m.service
   git commit -m "build: update Dockerfile + systemd unit for websh-m branding + state path"
   ```

---

# Phase 12 — Release pipeline

## Task 36: Add release.yml workflow

**Files:**
- Create: `.github/workflows/release.yml`

- [ ] **Step 1: Create the workflow**

   ```yaml
   name: Release

   on:
     push:
       tags:
         - 'v*.*.*'

   jobs:
     docker:
       runs-on: ubuntu-latest
       permissions:
         contents: read
         packages: write
       steps:
         - uses: actions/checkout@v4

         - name: Log in to GHCR
           uses: docker/login-action@v3
           with:
             registry: ghcr.io
             username: ${{ github.actor }}
             password: ${{ secrets.GITHUB_TOKEN }}

         - name: Extract tag
           id: tag
           run: echo "ref=${GITHUB_REF#refs/tags/v}" >> $GITHUB_OUTPUT

         - name: Build and push
           uses: docker/build-push-action@v5
           with:
             context: .
             file: deploy/Dockerfile
             push: true
             tags: |
               ghcr.io/${{ github.repository }}:${{ steps.tag.outputs.ref }}
               ghcr.io/${{ github.repository }}:latest
             platforms: linux/amd64,linux/arm64

     release-notes:
       runs-on: ubuntu-latest
       steps:
         - uses: actions/checkout@v4
         - name: Generate release notes from CHANGELOG
           run: |
             tag="${GITHUB_REF#refs/tags/v}"
             awk "/^## \\[$tag\\]/,/^## \\[/" CHANGELOG.md \
               | sed '$d' > release-notes.md
         - name: Create GitHub Release
           uses: softprops/action-gh-release@v2
           with:
             body_path: release-notes.md
   ```

- [ ] **Step 2: Commit**

   ```bash
   git add .github/workflows/release.yml
   git commit -m "build: release workflow — Docker image + GitHub Release on tag push"
   ```

---

# Phase 13 — QA & release

## Task 37: Real-device acceptance run

**Files:** none (manual)

- [ ] **Step 1: Deploy current branch to dev server**

   ```bash
   ssh root@<dev-host>
   cd /opt/websh-m   # or wherever
   git fetch origin
   git checkout main
   pip install -r requirements.txt
   systemctl restart websh-m
   journalctl -u websh-m -f -n 0   # in another terminal; verify JSON-line boot record
   ```

- [ ] **Step 2: iPhone (iOS 16.4+) full happy-path**

   Follow the 11-step user flow from spec §8 verbatim. Record pass/fail per step.

- [ ] **Step 3: Android (Chrome) full happy-path**

- [ ] **Step 4: Non-functional verification**

   - `python3 test_server.py -v` on the dev box — all PASS.
   - `ruff check . && black --check .` — clean.
   - Send a fake `/api/notify` with bad secret → expect 401 + JSON log line.
   - Send 12 `/api/notify` calls from one IP within 60s with valid secret → 11th-12th return 429.
   - Mock the push service to return 410 for one subscription endpoint → check subscription disappears from state.json.

- [ ] **Step 5: Record QA results**

   Create `docs/qa/2026-05-XX-v0.1.0.md` with the pass/fail matrix. Commit.

---

## Task 38: Cut v0.1.0

**Files:**
- Modify: `CHANGELOG.md` (rename Unreleased → 0.1.0 + date)
- Modify: `server.py` (`__version__ = '0.1.0'`)

- [ ] **Step 1: Update version constant**

   In `server.py`:

   ```python
   __version__ = '0.1.0'
   ```

- [ ] **Step 2: Finalise CHANGELOG**

   Replace `## [Unreleased]` heading with `## [0.1.0] — YYYY-MM-DD` (today's date). Add a fresh empty `## [Unreleased]` block above.

- [ ] **Step 3: Commit**

   ```bash
   git add server.py CHANGELOG.md
   git commit -m "release: v0.1.0"
   ```

- [ ] **Step 4: Tag and push**

   ```bash
   git tag -a v0.1.0 -m "websh-m v0.1.0"
   ```

   STOP. Confirm with user before `git push --tags origin v0.1.0` — pushing a tag triggers the release workflow (Docker build + GHCR push + GitHub Release).

- [ ] **Step 5: Push tag (after user OK)**

   ```bash
   git push origin v0.1.0
   ```

- [ ] **Step 6: Verify the release pipeline succeeded**

   - Check Actions tab → `Release` workflow green.
   - Check Packages → `websh-m:0.1.0` image present.
   - Check Releases → `v0.1.0` exists with notes from CHANGELOG.

---

## Notes for the executing agent

- Run `python3 test_server.py -v` at the end of every backend-touching task.
- Run `node tests/frontend/test_connect.js && node tests/frontend/test_pwa.js` at the end of every frontend task.
- Run `ruff check . && black --check .` before any commit involving Python.
- One PR per task (or per phase if tightly coupled). **Ask before `gh pr create`** every time.
- Tag pushes are deploys. Confirm before pushing tags.
- When making the SSH env-injection change (Task 21), test against a real remote host before merging — single-quote escaping bugs only surface there.
- The state file holds secrets. Never commit it. Document permissions in DEPLOY.md.

## Estimated effort (solo with AI)

- Phases 0–1 (fork + tooling + foundations): ~1.5 days
- Phases 2–3 (auth + push core): ~3 days
- Phases 4–5 (push endpoints + webhook + env injection): ~1.5 days
- Phases 6–7 (PWA shell + mobile UI): ~2 days
- Phases 8–9 (frontend push + install hint): ~1.5 days
- Phases 10–11 (docs + Docker/systemd polish): ~1.5 days
- Phase 12 (release workflow): ~0.5 day
- Phase 13 (QA + tag): ~1 day + iteration

**Total: ~12–14 days of focused work.** Realistic for solo vibe-coding with AI assist.
