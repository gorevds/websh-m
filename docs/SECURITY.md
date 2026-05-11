# Security policy

## Reporting a vulnerability

Please email **security@gorev.space** with details. Do not file a public GitHub issue for security bugs.

We aim to acknowledge within 72 hours and patch within 30 days for high-severity issues.

## Scope

- websh-m server (HTTP API, push delivery, env-var injection, SSH session lifecycle)
- PWA client (auth flow, service worker, push subscription)
- Default deploy artefacts (`deploy/Dockerfile`, `deploy/systemd/websh-m.service`, `deploy/nginx/websh-m.conf`)

## Out of scope

- Bugs that require already-authenticated administrative access (e.g. the admin can already read `state.json`)
- Bugs in third-party agents (Claude Code, Codex, Aider) themselves
- Issues that only affect non-supported configurations (shared multi-tenant hosts, Python < 3.9)

## Known-acceptable v0.1.0 trade-offs

- **Plaintext password storage** in `websh.json:users`. Mode-0600 file mitigates single-tenant use; migrate to PHC argon2id before shared deployment.
- **No HTTP rate limit on `/api/auth/token`**. A brute-force attacker can guess passwords at network speed; mitigate by setting strong passwords and (preferably) gating the public endpoint behind nginx fail2ban or similar. See plan §10 risk register.
- **Bearer tokens have no per-device fingerprinting**. A stolen token works from any client until expiry or explicit logout.
