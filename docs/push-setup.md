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

## Troubleshooting

- **No push arrives.** Check: (a) phone is the PWA-installed variant, not a Safari tab; (b) per-session "Notify when finished" toggle is on; (c) the agent actually invoked the hook (test by curling the snippet manually from the remote shell).
- **401 Unauthorized from `/api/notify`.** The per-session secret rotates on each `/api/connect`. If you reconnected, copy a fresh snippet from the Setup push modal.
- **429 Too Many Requests.** You're sending more than 10 notifications/minute. Likely a script bug; back off or break up the workload.
