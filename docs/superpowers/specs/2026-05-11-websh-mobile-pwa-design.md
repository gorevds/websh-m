# websh-m: Mobile PWA with Push Notifications — Design

**Status:** draft (rev2)
**Author:** dmitrii@gorev.space
**Date:** 2026-05-11
**Branch:** `docs/mobile-pwa-spec`

## Revision history

- **rev2 (2026-05-11 evening)** — Promoted from "feature inside websh" to a standalone OSS product `websh-m`, distributed as a fork of websh. Dropped optional-cryptography gating (push is core, not optional). Per-session webhook secrets replace the single per-server secret. Added push retry with exponential backoff and 410-based subscription cleanup. Added token expiry (90-day default) with explicit refresh. Added rate-limiting on `/api/notify`. Promoted operational concerns to MVP: structured JSON logging, Dockerfile, systemd unit, nginx example, ARCHITECTURE.md, SECURITY.md, DEPLOY.md. Added notification actions and accessibility audit. Versioning + release pipeline part of v0.1.0.
- **rev1 (2026-05-11 afternoon)** — Initial design as a feature PR to gorevds/websh. Superseded.

## 1. Problem & motivation

Today websh ships a browser-based SSH terminal that runs great on desktop. Mobile usage works (the page loads) but the UX is poor: no installable shell, no push notifications, no touch-tuned controls.

The primary use case driving this work is **remotely supervising long-running AI agents** (Claude Code, Codex, Aider) on a development server. Workflow:

1. User SSH-es into a dev box from websh-m, starts `claude` on a task.
2. User puts the phone away.
3. Claude finishes (or asks for input).
4. User wants a **push notification** so they can come back and provide the next prompt without having to actively poll.

A native iOS/Android app would also work, but native push notifications are technically impossible to deliver without a centralised piece controlled by the app publisher (APNs is bound to the app's bundle ID). That conflicts with the "drop-in, no central infrastructure" philosophy this product inherits from websh.

The solution: a standalone fork (`gorevds/websh-m`) that turns the web frontend into an installable **PWA** with **Web Push (VAPID)**. Web Push is an IETF standard that delivers notifications without any infrastructure operated by the project authors — each self-hosted server is its own push origin.

## 2. Goals

- Ship as a **polished standalone OSS product** under `gorevds/websh-m`. Not a feature branch in another repo.
- Persistent SSH sessions survive phone reboot, app close, and network changes (true via tmux on remote; PWA reuses this).
- Push notification when an AI agent on a remote machine finishes its work, **without** requiring a centralised relay operated by the websh-m authors.
- Self-hoster deploy story is: `docker run -d ghcr.io/gorevds/websh-m` (Docker) or `git clone && systemctl enable --now websh-m` (systemd). Documented in DEPLOY.md.
- One codebase serves desktop and mobile (existing websh frontend, mobile additions progressive).
- Installable on iOS Safari 16.4+ and modern Android Chrome via Add to Home Screen.
- **Production-ready posture in v0.1.0:** structured logging, push retry, subscription cleanup, token expiry, rate-limited webhook, per-session secrets, real CI with lint, real release pipeline.

## 3. Non-goals

- **App Store / Google Play distribution.** Native app distribution is incompatible with the no-central-infrastructure constraint (see Problem section).
- **Native push on non-PWA browsers / non-installed sites.** iOS Safari only honours Web Push for PWAs that have been added to home screen — this limitation is accepted.
- **Multi-user websh-m** (multiple distinct accounts on one server). websh is currently single-tenant; this design does not change that.
- **Auto-installation of Claude Code hooks on the remote.** Setup is a one-time manual copy-paste from a UI-provided snippet.
- **Silence/idle detection of long-running commands in v0.1.0.** v0.1.0 relies on agent-emitted hooks. Generic idle heuristics are deferred.
- **End-to-end encryption of push payloads beyond what VAPID provides.** TLS-to-push-service is sufficient for our threat model.

## 4. High-level architecture

```
┌────────────────────────────┐         ┌───────────────────────────┐         ┌──────────────────┐
│  PWA in the browser        │         │  websh-m server           │  SSH    │  Remote host(s)  │
│  (iOS Safari/Android       │  HTTPS  │  (forked websh + new)     │  ─────► │                  │
│  Chrome → Add to Home)     │  ─────► │                           │         │  bash + tmux     │
│                            │         │  - PTY SSH subprocess     │  ◄───── │  + Claude Code   │
│  - xterm.js                │  ◄─SSE──│  - VAPID push sender      │         │                  │
│  - service worker          │         │  - /api/notify webhook    │         └──────────────────┘
│  - mobile UI overlay       │         │  - token-based auth       │
│  - quick-reply bar         │         │                           │
└─────────────┬──────────────┘         └─────────────┬─────────────┘
              │                                      │
              │     Web Push (RFC 8030, VAPID)       │
              │ ◄────────────────────────────────────┘
              │   via Mozilla autopush / Apple Push /
              │   browser-vendor public push service
              │   (no infrastructure owned by websh-m authors)
```

**Defining property:** the only piece a websh-m user operates is **their own server**. Push goes from that server directly to the push service operated by the user's browser vendor (Apple, Mozilla, Google), via the standard Web Push protocol with VAPID. The websh-m project authors run nothing.

## 5. Components

### 5.0 Repository layout (websh-m as fork of websh)

websh-m is a fork of `gorevds/websh`, rebranded and extended. It inherits MIT License (Copyright (c) 2025 dolonet) and adds Copyright (c) 2026 gorevds for new code. The existing GitHub Actions CI, Dockerfile, systemd unit, frontend test harness, and `test_server.py` baseline are kept and extended.

```
websh-m/
├── server.py                              # existing (extended)
├── server_modules/                        # NEW — split-out modules
│   ├── __init__.py
│   ├── state_store.py                     # atomic JSON state file
│   ├── token_auth.py                      # bearer tokens + expiry + refresh
│   ├── push.py                            # VAPID + AES128GCM + retry
│   ├── push_subs.py                       # subscription persistence
│   ├── notify_webhook.py                  # /api/notify + per-session secrets
│   ├── ssh_command.py                     # build_ssh_command with env injection
│   └── struct_log.py                      # JSON-lines structured logging
├── index.html                             # existing (small additions)
├── websh.js                               # existing (small additions)
├── assets/
│   ├── manifest.webmanifest               # NEW
│   ├── service-worker.js                  # NEW
│   ├── mobile.css                         # NEW
│   ├── mobile-quickreply.js               # NEW
│   ├── push-subscription.js               # NEW
│   ├── websh-logo-green.svg               # NEW — green-themed icon
│   └── websh-logo-green-192.png           # NEW — fallback raster
├── tests/
│   ├── frontend/
│   │   ├── test_connect.js                # existing
│   │   └── test_pwa.js                    # NEW
│   └── unit/                              # optional split
├── test_server.py                         # existing (extended)
├── deploy/                                # NEW
│   ├── Dockerfile                         # moved + updated for cryptography
│   ├── systemd/websh-m.service            # adapted
│   └── nginx/websh-m.conf                 # NEW
├── docs/
│   ├── ARCHITECTURE.md                    # NEW
│   ├── DEPLOY.md                          # NEW
│   ├── SECURITY.md                        # NEW
│   ├── push-setup.md                      # NEW (Claude/Codex/Aider hook recipes)
│   └── auth-fail-detection.md             # existing (kept)
├── .github/
│   ├── workflows/
│   │   ├── tests.yml                      # existing (extended with lint)
│   │   └── release.yml                    # NEW
│   ├── ISSUE_TEMPLATE/                    # NEW
│   ├── PULL_REQUEST_TEMPLATE.md           # NEW
│   └── dependabot.yml                     # NEW
├── .pre-commit-config.yaml                # NEW
├── pyproject.toml                         # NEW — ruff/black/mypy config; no full packaging
├── requirements.txt                       # NEW — `cryptography>=41`
├── CHANGELOG.md                           # NEW
├── README.md                              # existing (rewritten for websh-m)
├── LICENSE                                # existing (MIT, both copyrights)
└── CONTRIBUTING.md                        # existing or NEW
```

**Module decomposition rationale:** `server.py` stays as the HTTP dispatcher to minimise refactoring risk to working code. Every new responsibility lives in `server_modules/<name>.py` with a single purpose. Frontend keeps vanilla JS but adopts ESM module imports (`<script type="module">`) for new code — no bundler.

### 5.1 Frontend (PWA additions)

| Asset | Purpose |
|---|---|
| `assets/manifest.webmanifest` | PWA manifest: name `websh-m`, theme colour green, icons, standalone display mode. |
| `assets/service-worker.js` | Registers via `navigator.serviceWorker`. Caches app shell for offline boot. Handles `push` events → shows `Notification` with Open/Acknowledge actions. Handles `notificationclick` → focuses PWA and routes to the right session tab. |
| `assets/mobile.css` | Responsive overrides loaded when viewport is narrow or pointer is coarse. Touch-friendly tap targets (≥44px), full-bleed terminal, iOS safe-area insets, focus-visible outlines. |
| `assets/mobile-quickreply.js` | Renders a fixed bar above the on-screen keyboard with ARIA labels. Hardcoded keys: `Esc`, `Ctrl`, `Tab`, `↑`, `↓`, `|`. Tapping `Ctrl` latches it for the next regular key. |
| `assets/push-subscription.js` | `window.WebshPush.subscribe()` / `unsubscribe()` / `listen()`. Talks to `/api/push/vapid-key` + `/api/push/subscribe`. |
| Per-session settings sheet | Toggle "Notify when finished" (push on hook). |

### 5.2 Backend (extensions to existing `server.py`)

| Module / endpoint | Purpose |
|---|---|
| `server_modules/state_store.py` | Atomic JSON read/write to `~/.websh-m/state.json`. |
| `server_modules/struct_log.py` | JSON-line structured logging with sensitive-kwarg redaction. |
| `server_modules/token_auth.py` | Bearer tokens with 90-day TTL, refresh, revoke. |
| `server_modules/push.py` | VAPID keypair + JWT signing + AES128GCM encryption + send with retry/backoff + 410-cleanup callback. |
| `server_modules/push_subs.py` | Subscription persistence per user with endpoint dedup. |
| `server_modules/notify_webhook.py` | Per-session secret store + rate-limited webhook dispatcher. |
| `server_modules/ssh_command.py` | `build()` for ssh argv with optional `WEBSH_*` env-var prefix. |
| `POST /api/auth/token` | Issue token from username+password. |
| `POST /api/auth/refresh` | Extend token; old token is revoked. |
| `POST /api/auth/logout` | Revoke current token. |
| `GET /api/push/vapid-key` | Public VAPID key (no auth). |
| `POST /api/push/subscribe`, `DELETE /api/push/subscribe` | Manage browser push subscription. |
| `POST /api/sessions/<id>/issue-secret` | Per-session secret generation (used by setup-push modal). |
| `POST /api/sessions/<id>/notify-config` | Per-session: `{on_hook: bool}`. |
| `POST /api/notify` | Webhook for agent hooks. Rate-limited. Validates per-session secret. |

Existing endpoints (`/api/connect`, `/api/input`, `/api/stream`, `/api/upload`, `/api/download`, profile handling, `/api/ping`) are unchanged.

### 5.3 Remote-side integration (one-time setup by user)

On the remote development host, the user adds a hook to `~/.claude/settings.json`:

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

The hook references three environment variables (`WEBSH_NOTIFY_URL`, `WEBSH_NOTIFY_SECRET`, `WEBSH_SESSION_ID`) that websh-m injects into the SSH session's shell environment (see §6.3). The hook is generic across agents — Codex, Aider, or any other tool with a similar hook mechanism can use the same endpoint and payload format. Snippets for all three agents are surfaced in the "Setup push" modal in the UI.

## 6. Data flows

### 6.1 First-time login and PWA install

```
1. User opens https://websh-m.example/ in Safari (iOS) or Chrome (Android).
2. Login screen. POST /api/auth/token returns long-lived bearer token + expires_at.
3. Token persisted client-side (implementation choice between localStorage and HttpOnly cookie) and used to authenticate all API calls.
4. Browser shows "Add to Home Screen" hint (iOS requires manual Share → Add).
5. User adds to home screen. PWA icon appears.
6. User opens from home screen → standalone mode (no Safari chrome).
7. App prompts: "Allow notifications?" → user grants.
8. PushManager.subscribe() → endpoint URL returned by browser's push service.
9. POST /api/push/subscribe registers it server-side, tied to the user.
```

### 6.2 Opening a session

```
1. GET /api/profiles — list of saved connections (server-side).
2. User picks a profile → POST /api/connect.
3. Server spawns ssh+tmux PTY subprocess. Returns session_id.
   notify_webhook.issue_session_secret(session_id) generates a fresh
   per-session secret stored under state.json:session_secrets.
4. (See §6.3 for env var injection at this step.)
5. App opens EventSource on /api/stream?session=<id>.
6. xterm.js renders incoming output.
7. Keystrokes POST /api/input.
```

### 6.3 Env var injection (hook→session binding)

When websh-m spawns the SSH PTY for a new session, it generates a **fresh webhook secret for that session only** and injects three WEBSH_* env vars into the remote shell so any agent run inside inherits them.

Implementation: instead of `ssh user@host`, websh-m invokes:

```sh
ssh user@host -t "WEBSH_SESSION_ID='$session_id' \
                  WEBSH_NOTIFY_URL='$base_url/api/notify' \
                  WEBSH_NOTIFY_SECRET='$per_session_secret' \
                  exec \$SHELL -l"
```

The variables are inlined at the start of the remote command, so they are part of the environment of the user's login shell. Every subprocess (including Claude Code) inherits them.

**Per-session secret rationale:** earlier rev1 used a single per-server secret. The risk: if a user records their terminal, takes a screenshot, or shares their `~/.claude/settings.json`, the secret leaks. With per-session secrets:
- A leaked secret only authorises pushes for the one already-finished session.
- Rotation is automatic — the next `/api/connect` generates a new secret.
- An attacker who scrapes a secret from a public repo can only spam pushes for a session that no longer exists.

The per-session secret is stored server-side in `state.json:session_secrets` and validated on `/api/notify`. It is destroyed when the session is torn down. If the websh-m server is restarted, the per-session secret in the session record persists in state.json; the running tmux session's WEBSH_NOTIFY_SECRET env var continues to match. Document this in DEPLOY.md.

`$session_id` is unique per websh-m session, so the hook payload reliably identifies which session finished.

### 6.4 App backgrounded → foregrounded

```
- Browser tab/PWA loses foreground → EventSource closes (~30s on iOS).
- SSH+tmux session on websh-m server keeps running, output buffers in the PTY.
- User returns to PWA → reconnects EventSource with ?resume=true.
- Server replays buffered output since last byte, then continues live stream.
```

This is unchanged from current websh behaviour; included for completeness.

### 6.5 Agent finishes — push delivery

```
1. claude finishes responding on remote host.
2. Claude Code fires its Stop hook → curl POST /api/notify with
   { session_id, type: "stop" } and X-Secret header.
3. Rate limit checked (default 10/min, 100/hour per source IP).
4. Per-session secret validated via secrets.compare_digest.
5. notify_webhook.dispatch() looks up notify_config[session_id].user,
   then push_subs.list_for_user(user) for endpoints.
6. For each subscription: push.send() encrypts payload (AES128GCM),
   signs VAPID JWT, POSTs. Retries on 5xx with backoff (1s, 5s, 30s).
   On 404/410, push_subs.remove_by_endpoint() cleans the dead sub.
7. Browser push service delivers to device (Apple Push for Safari,
   FCM-or-equivalent for Chrome — handled transparently).
8. Service worker receives the push event → shows Notification
   "Claude finished in '<session>'" with Open/Acknowledge actions.
```

### 6.6 Push tap → deep-link to session

```
1. User taps the notification (or the Open action button).
2. Service worker's notificationclick handler fires.
3. If PWA already running: postMessage to the client with target session_id;
   client switches to that tab.
4. If PWA not running: clients.openWindow('/?session=<id>'). PWA boots,
   reads the query param, restores the session and selects its tab.
5. Acknowledge action button dismisses only (no window opens).
```

## 7. MVP scope (v0.1.0)

The goal is **a polished product release**, not a tech demo. The scope below reflects what's needed for a credible OSS launch.

In — product features:
1. Mobile-responsive layout that makes existing websh-m usable on phone portrait.
2. PWA scaffolding: manifest, service worker, Add to Home Screen, offline app-shell.
3. Quick-reply bar with fixed keys (`Esc`, `Ctrl`, `Tab`, `↑`, `↓`, `|`) and ARIA labels for accessibility.
4. Touch-adapted tabs UI for 2–3 concurrent sessions.
5. Web Push subscription flow with the per-session "Notify when finished" toggle.
6. `POST /api/notify` webhook with **rate limiting** + UI page that shows copy-pasteable Claude / Codex / Aider hook snippets.
7. Token-based auth (bearer) with **expiry (90-day default) + refresh endpoint**.
8. Env var injection (`WEBSH_SESSION_ID`, `WEBSH_NOTIFY_URL`, `WEBSH_NOTIFY_SECRET`) at SSH spawn time — secret is **per-session**, generated fresh on each `/api/connect`.
9. Service worker push handler with deep-link to the originating session's tab.
10. **Notification action buttons** ("Open", "Acknowledge") in the system notification — no need to launch the PWA to dismiss.
11. **Push delivery resilience**: retry with exponential backoff on 5xx; auto-cleanup of subscriptions on 404/410 from push service.
12. iOS "Add to Home Screen" install hint banner.

In — operational essentials:
13. **Structured JSON logging** (line-per-event) across server modules.
14. `/api/ping` (existing) + minimal `/api/health` returning service status + push availability.
15. **Dockerfile** updated for websh-m + `cryptography` dependency.
16. **systemd unit** (`websh-m.service`) adapted from websh's, including hardening (ProtectSystem, PrivateTmp).
17. **nginx config example** (`deploy/nginx/websh-m.conf`) with SSE-buffering disabled.
18. **CI lint pass**: `ruff` + `black --check` added to existing GitHub Actions workflow.
19. **pre-commit hooks**: ruff, black, basic JS sanity.

In — documentation:
20. **README.md** rewritten for websh-m (project description, install, screenshots, demo URL).
21. **ARCHITECTURE.md** with module map + data-flow diagrams.
22. **DEPLOY.md** with Docker, systemd, nginx, backup/restore.
23. **SECURITY.md** with responsible-disclosure contact.
24. **CHANGELOG.md** following Keep-a-Changelog format.
25. **docs/push-setup.md** with copy-pasteable hook configs for Claude Code, Codex, Aider.

In — release:
26. Tagged `v0.1.0` GitHub Release with release notes (auto-generated from CHANGELOG).
27. Docker image published to GitHub Container Registry (ghcr.io/gorevds/websh-m).
28. Acceptance run on real iPhone + Android device.

Out (deferred to v0.2 or later, with reasons):

| Feature | Reason for deferring |
|---|---|
| Silence/idle background watcher | Hook-driven coverage is enough for the primary use case (Claude/agents). Generic `make` / `pytest` runs not yet covered. |
| Customisable quick-reply snippets | Fixed bar covers 90% of TUI navigation. Custom snippets need server-side persistence + per-user management UI. |
| Biometric unlock (WebAuthn) | Hardware-backed Keychain is already a strong default for the token; biometric adds polish, not security. |
| File upload from mobile | Existing ControlMaster upload UX is desktop-tuned; needs touch redesign + safe-area handling. |
| `Notification` (not just `Stop`) hook | `Stop` covers "Claude finished"; Notification adds "Claude needs your attention". Worth adding once hook ergonomics are battle-tested. |
| Smart push payload with last-message preview | Requires parsing the agent's TUI; brittle. |
| Multi-user websh-m server | websh-m is single-tenant; multi-user is a separate architectural project. |
| Real-time per-tab agent-state indicator | Requires either hook-on-every-state-change or terminal output parsing. Higher engineering cost. |
| Push de-duplication beyond per-session secret | Per-session secret already prevents cross-session noise. Per-event dedup is a refinement. |
| Metrics endpoint (Prometheus) | Polished, but the audience for self-hosted single-user installs rarely runs Prometheus. |

Out forever / out of scope:
- App Store / Google Play distribution (see Non-goals).
- Two-factor authentication via TOTP/SMS (rely on Keychain + biometric).
- End-to-end encryption of push payloads beyond TLS (the receiving SW only delivers to the same origin).
- Native desktop wrapper (Electron/Tauri).
- Internationalisation / RTL in v0.1.0 (English-only first; structure strings so i18n is trivial to add).

## 8. Acceptance criteria for v0.1.0

The product is considered ready for release when **all** of the following pass:

**End-to-end happy path (real devices):**
1. On a clean Debian server: `docker run -d --name websh-m -p 8765:8765 -v /opt/websh-m:/home/websh ghcr.io/gorevds/websh-m:0.1.0` brings up websh-m. Alternatively: `git clone && pip install -r requirements.txt && systemctl enable --now websh-m`.
2. User opens `https://my-websh-m/` on a real iPhone running iOS 16.4+ in **Safari**.
3. Logs in with username/password. Token persists across browser quits.
4. Add to Home Screen via Share menu.
5. Opens from home screen, grants notifications permission.
6. Connects to a remote dev host with tmux-backed persistence.
7. Copies the Claude hook snippet from the websh-m UI into `~/.claude/settings.json` on the remote. UI shows the snippet pre-filled with the user's URL + per-session secret reference.
8. Starts `claude "do some task that takes 2 minutes"`.
9. Locks the phone and waits.
10. When Claude finishes, the phone vibrates with a notification: "Claude finished in '<remote-name>'", with action buttons "Open" and "Acknowledge".
11. Tapping the notification opens websh-m to the correct session, showing the full Claude output.

Equivalent flow on Android Chrome.

**Non-functional gates:**
12. `python3 test_server.py -v` — all tests pass on Python 3.9 + 3.12 (CI matrix).
13. `node tests/frontend/test_connect.js && node tests/frontend/test_pwa.js` — green.
14. `ruff check . && black --check .` — no findings.
15. Push sender survives a forced 503 from a fake push service (retries 3 times, gives up cleanly).
16. Push sender removes the subscription when the fake push service returns 410.
17. Rate-limit on `/api/notify` blocks the 11th request in the same minute from the same IP.
18. Bearer token issued more than 90 days ago is rejected with 401.
19. Webhook with wrong `X-Secret` returns 401 (whether the secret is for another session or random garbage).
20. Server logs are valid JSON lines, parseable by `jq` line-by-line.

**Docs & release gates:**
21. README has install instructions, screenshots, demo link, version badge.
22. ARCHITECTURE.md describes the module layout.
23. DEPLOY.md covers Docker, systemd, nginx, backup/restore.
24. SECURITY.md lists the disclosure contact.
25. CHANGELOG.md has a `0.1.0` entry.
26. Git tag `v0.1.0` exists, GitHub Release auto-created.
27. Docker image `ghcr.io/gorevds/websh-m:0.1.0` pullable by anyone.

## 9. Tech stack & dependencies

**Frontend:** Vanilla JS organised as ESM modules (`<script type="module">`). HTML5, CSS3. xterm.js loaded from CDN (existing). Native browser APIs:
- Service Worker API (offline shell, push)
- Push API + Notifications API (with action buttons)
- Web App Manifest

No bundler, no build step. Modern Safari and Chrome support ESM natively; we accept that older browsers may need polyfills (not in v0.1.0 scope).

**Backend:** Python 3.9+ (matching websh's existing CI matrix).

Required runtime dependency:
- `cryptography>=41` (PyPI) — for VAPID JWT signing (ECDSA P-256) and AES128GCM payload encryption per RFC 8291. This is a **hard dependency** in websh-m; push is the product's core feature. (Differs from websh, which is stdlib-only.)

Required stdlib (notable):
- `sqlite3` — currently unused; reserved for future migration from JSON state store.
- `secrets` — token generation.
- `hmac.compare_digest` — secret comparison.

Development dependencies (not required for runtime):
- `pytest` (existing — websh ships with `unittest` style but pytest discovers them)
- `ruff` — fast linter
- `black` — formatter
- `mypy` — type checker for new modules (non-strict mode)
- `pre-commit` — hook orchestrator

**No optional gating.** If `cryptography` is missing, websh-m refuses to start with a clear error message ("install requirements.txt"). This is simpler, has fewer code paths, and matches user expectations for a push-focused product.

**State storage:** atomic JSON file at `~/.websh-m/state.json` (or `WEBSH_M_STATE` env override). Single file, single process, atomic write via `os.replace`. Migration to SQLite is a v0.2 candidate if the user base grows past simple single-tenant use.

## 10. Risks & mitigations

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| iOS Safari Web Push reliability (Apple's implementation has historical bugs). | Medium | Push silently dropped occasionally. | Real-device testing before release. Document known Apple bugs in DEPLOY.md. Add foreground in-app badge as fallback. |
| User doesn't Add to Home Screen → iOS won't deliver push. | High during onboarding | Feature appears broken. | Onboarding hint banner that explicitly states "Add to Home Screen or push won't work on iOS"; iOS-specific screenshots in README. |
| xterm.js touch UX is awkward for some operations (copy, resize). | Medium | Friction for advanced users. | Quick-reply bar covers most cases. Document workarounds. Defer deeper improvements to v0.2. |
| Webhook secret leaks (shell history, screen recording, screenshot). | Medium | Attacker who knows the secret can spoof pushes for that **one** session only. | **Per-session secrets** (regenerated on each `/api/connect`); rotation when secret leaks is automatic on next connect. Rate-limiting on `/api/notify` blunts spam. |
| Push service returns persistent 4xx (subscription expired / unsubscribed). | High over time | Subscription table grows; wasted work on every push. | Auto-cleanup on `404`/`410` responses; subscription record removed from state. |
| Push service returns transient `5xx` / network error. | Medium | Single push lost. | Exponential backoff retry (3 attempts: 1s, 5s, 30s) inside the sender. Beyond that, drop the notification (not the subscription). |
| Bearer token leaks (XSS, malware, lost device). | Medium | Full SSH access until rotated. | **90-day default token TTL**; logout endpoint revokes; admin can `rm` the state file's tokens entry to force re-login on all devices. |
| Rate-unlimited `/api/notify` lets an attacker exhaust the push gateway quota. | Medium | Push service throttles real notifications. | Per-source IP + per-session-secret rate limit (e.g. 10/min, 100/hour); responses logged. |
| VAPID keypair lives on disk — losing it forces every PWA to re-subscribe. | Low | Existing subscriptions become unreachable. | Backup-script (`scripts/backup-state.sh`) referenced in DEPLOY.md. Restore is `cp state.json` + restart. |
| Service worker debugging is hard. | Medium during dev | Slow iteration. | Chrome DevTools for SW debugging; budget extra time. Plan task includes structured logging in the SW. |
| Forked code drifts from upstream websh (security fixes, bug fixes). | Medium over time | Diverging security posture, missed fixes. | `upstream-websh` remote configured by Task 1; periodic merge from upstream documented in CONTRIBUTING.md. |

## 11. Open questions tracked through brainstorming + rev2 challenges

All resolved during design:

| Question | Decision | Rev |
|---|---|---|
| Auth model | Bearer token with 90-day TTL + refresh. Biometric unlock (WebAuthn) deferred. | rev2 added expiry |
| Connection profiles location | Server-only. | rev1 |
| Agent state detection | Hooks first; idle-heuristics deferred to v0.2. | rev1 |
| Push infrastructure | Web Push with VAPID. No central infrastructure. | rev1 |
| Native vs PWA | PWA — accepted the trade-off of no App Store presence. | rev1 |
| Branding | "websh-m", green icon variant. | rev1 |
| Hook→session binding | Env var injection at SSH spawn — explicit `WEBSH_SESSION_ID`. | rev1 |
| Push tap target | Deep-link to specific session tab. | rev1 |
| Repo strategy | **Standalone product as fork of websh** (not feature PR). | rev2 |
| `cryptography` dep handling | **Hard runtime dep**, no optional gating. | rev2 |
| Webhook secret scope | **Per-session** (generated on `/api/connect`), not per-server. | rev2 |
| Push reliability | Retry with exponential backoff + auto-cleanup on 404/410. | rev2 |
| Rate-limit `/api/notify` | Per-source + per-secret; default 10/min, 100/hour. | rev2 |
| Notification actions | Inline "Open" / "Acknowledge" buttons in SW notification. | rev2 |
| Logging | Structured JSON, per-event lines. | rev2 |
| State storage | JSON file (atomic write). SQLite is v0.2+ if scale demands. | rev2 |
| Frontend module style | ESM modules, no bundler. | rev2 |

Small items resolved during implementation:
- Theme colour: `#2da64f` (settled in rev1).
- `requirements.txt` is a real file at repo root (no longer "tentative").

## 11a. Deployment & operations

The polished product needs a real deploy story. v0.1.0 supports three paths:

1. **Docker (recommended for new self-hosters):** `docker run -d --name websh-m -p 8765:8765 -v ~/.websh-m:/home/websh -e WEBSH_M_CONFIG=/home/websh/config.json ghcr.io/gorevds/websh-m:0.1.0`
2. **systemd unit (recommended for existing Linux servers):** `cp deploy/systemd/websh-m.service /etc/systemd/system/; systemctl enable --now websh-m`
3. **bare `python3 server.py` (development / curiosity):** clone, `pip install -r requirements.txt`, run.

nginx config provided as a known-good template (SSE-buffering off, gzip off for SSE path).

Backup: state file is `~/.websh-m/state.json`. `cp` it, you have a backup. Document this in DEPLOY.md.

## 11b. Versioning & release process

Semantic Versioning. `0.x` line during pre-stable iteration; `1.0.0` once feature-set is frozen and real-device QA is consistently green for one month.

Release checklist:
1. CHANGELOG.md updated under "Unreleased" → renamed to the new version.
2. Bump version constant in `server.py` (or `pyproject.toml` when packaging is added).
3. `git tag v0.1.0 -m 'websh-m v0.1.0'` and push.
4. GitHub Actions `release.yml` workflow builds and publishes Docker image to ghcr.io, attaches CHANGELOG section to GitHub Release.
5. Announce on README (live demo URL), and optionally a one-paragraph thread.

## 12. Implementation order (rough)

Concrete sequencing is in `docs/superpowers/plans/2026-05-11-websh-m-implementation.md`. Phases:

0. **Fork & rebrand** — fork websh, rename, update remotes, README, branding. Verify existing CI green.
1. **Tooling** — add ruff/black/mypy, pre-commit, extend CI with lint.
2. **Foundations** — state-store module, structured logging module.
3. **Auth** — bearer token with expiry, refresh endpoint, middleware.
4. **Push core** — VAPID, encryption, sender with retry + 410 cleanup, subscription persistence, subscribe/unsubscribe endpoints.
5. **Webhook + per-session secret + env injection** — notify endpoint with rate limiting, per-session secrets, `build_ssh_command` extension.
6. **PWA shell** — manifest, service worker (install + offline app-shell + push + notificationclick), iOS install hint.
7. **Mobile UI** — responsive CSS, quick-reply bar with ARIA, wire into terminal input.
8. **Frontend push integration** — page-side subscribe helper, per-session toggle, setup-push modal with Claude/Codex/Aider snippets, notification actions.
9. **Operations** — Docker image build, systemd unit, nginx example, health endpoint.
10. **Docs** — README rewrite, ARCHITECTURE.md, DEPLOY.md, SECURITY.md, CHANGELOG.md.
11. **QA** — real-device acceptance run on iPhone + Android.
12. **Release** — v0.1.0 tag + Docker image push + GitHub Release.

Each phase produces one or more independent PRs; phases 0–2 are sequential, phases 3–8 have parallelisation room (auth + push are independent), phase 9–12 are sequential close-out.
