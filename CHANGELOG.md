# Changelog

All notable changes to this project will be documented in this file. The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] — 2026-05-XX

### Added
- Forked from `gorevds/websh`; rebranded as `websh-m`.
- PWA shell: manifest, service worker (offline app-shell, push handler, notificationclick).
- Mobile-responsive CSS overrides; quick-reply bar with ARIA labels and Ctrl-latch.
- iOS "Add to Home Screen" hint banner.
- Bearer-token auth with 90-day TTL, refresh, revoke.
- Web Push (RFC 8030) with VAPID (RFC 8292) and AES128GCM payload encryption (RFC 8291).
- Per-session webhook secrets injected as `WEBSH_*` env vars at SSH spawn.
- `/api/notify` webhook with rate limiting + secret validation.
- Notification actions: Open (deep-links to session tab) + Acknowledge.
- Push delivery resilience: retry with exponential backoff; 410-based subscription cleanup.
- Structured JSON logging with sensitive-kwarg redaction.
- Dockerfile, systemd unit, nginx config example.
- Lint pipeline: ruff + black + pre-commit + CI lint job.
- Docs: ARCHITECTURE.md, DEPLOY.md, SECURITY.md, push-setup.md.

### Security
- `state.json` file mode forced to 0600; parent dir 0700.
- `StateStore.update(mutator)` provides atomic read-modify-write across threads.
- `_check_user_password` uses `hmac.compare_digest` with no-short-circuit loop.
- Corrupt `state.json` triggers rename-aside and recovery to empty state.
