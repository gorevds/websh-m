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
