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
sudo -u websh pip install --user cryptography
sudo cp deploy/systemd/websh-m.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now websh-m
```

## 3. Development

```bash
git clone https://github.com/gorevds/websh-m
cd websh-m
pip install cryptography
python3 server.py
```

## Configuration

- `WEBSH_M_STATE` — path to the persistent state file. Default `~/.websh-m/state.json`.
- `WEBSH_M_CONFIG` — path to `config.json` (server-side connection profiles + users list). Same format as `websh.json.example`. (Legacy `WEBSH_CONFIG` env var also honoured for backwards compatibility.)
- `WEBSH_M_DISABLE_STATE=1` — disable persistence init (used by some tests; not for production).
- Plus all upstream websh env vars (`MAX_SESSIONS`, `SESSION_TIMEOUT`, `PORT`, etc.).

## Configuring users

In `websh.json` (or wherever `WEBSH_M_CONFIG` points), add:

```json
{
  "users": [
    {"name": "admin", "password": "your-strong-password"}
  ],
  "connections": [...]
}
```

Passwords are PLAINTEXT in v0.1.0. Ensure the config file is mode 0600 and not committed to version control. Future versions will migrate to argon2id hashes.

## Backup and restore

Everything persistent is in **one file**: `$WEBSH_M_STATE`. Back it up by `cp`. To restore: stop service, replace the file, start service. PWAs subscribed before restoration continue working (VAPID keypair restored too).

```bash
# Backup
cp /var/lib/websh-m/state.json /var/backups/websh-m-state-$(date +%Y%m%d).json

# Restore
sudo systemctl stop websh-m
sudo cp /var/backups/websh-m-state-YYYYMMDD.json /var/lib/websh-m/state.json
sudo chown websh:websh /var/lib/websh-m/state.json
sudo chmod 600 /var/lib/websh-m/state.json
sudo systemctl start websh-m
```

## File permissions

The state file holds bearer tokens and the VAPID private key. websh-m enforces mode 0600 on every write, but the initial directory should also be mode 0700:

```bash
sudo chmod 700 /var/lib/websh-m
sudo chmod 600 /var/lib/websh-m/state.json
```

## iOS push gotchas

- Push only works for **installed PWAs** (Add to Home Screen). Browser tab does not receive push.
- iOS Safari 16.4 or newer required.
- Notification permission must be granted while running from the home-screen icon (not from the Safari tab).
- If push silently stops working, try: re-open from home-screen icon, go to Settings → websh-m → Notifications → toggle off/on.

## nginx configuration

The template at `deploy/nginx/websh-m.conf` covers the two critical bits:
- SSE buffering OFF on `/api/stream` (otherwise the terminal output stalls in nginx's buffer).
- HTTP→HTTPS redirect on port 80.

Adjust `server_name` and SSL cert paths for your domain. Let's Encrypt is the common choice.
