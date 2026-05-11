"""SSH command builder with optional websh-m env-var prefix.

Two entry points:

* ``build(...)`` returns a complete ``["ssh", ...]`` argv list with the
  WEBSH_* env vars inlined into a trailing ``exec $SHELL -l`` remote
  command. This is the standalone form referenced by the v0.1.0 plan
  and used by callers that want a from-scratch command without the
  legacy ControlMaster / persistent-tmux machinery in
  ``SSHSession._spawn``.

* ``build_env_prefix(...)`` exposes only the
  ``WEBSH_SESSION_ID='...' WEBSH_NOTIFY_URL='...' WEBSH_NOTIFY_SECRET='...'``
  fragment so the existing ``_spawn`` builder (which has its own
  argv-construction with tmux specifics) can splice the prefix into
  its remote command without losing those features.

Shell-escaping uses the single-quote-safe trick: inside a single-quoted
POSIX shell literal, ``'`` is not interpreted, so to embed a literal
single quote we close the quote, emit an escaped ``'``, and reopen.
``'abc'\\''def'`` parses as ``abc'def``. This is robust against ``$``,
``\\``, newlines, and command substitution because the surrounding
single quotes prevent ANY interpolation. The session_id is
server-generated today (so an attacker would need to compromise the
server to influence it) but defence in depth matters — a future
endpoint that lets user-supplied strings flow into session ids would
otherwise be a shell-injection sink.
"""

from __future__ import annotations


def _q(s) -> str:
    """Escape ``s`` for safe inclusion inside a single-quoted shell literal.

    Caller must wrap the return value in literal single quotes:
    ``f\"'{_q(value)}'\"``.
    """
    return str(s).replace("'", "'\\''")


def build_env_prefix(
    session_id: str | None = None,
    notify_url: str | None = None,
    notify_secret: str | None = None,
) -> str:
    """Return the ``WEBSH_FOO='...'`` prefix string (no trailing space).

    Inline form — the produced string is meant to immediately precede a
    single command (``exec $SHELL -l``). The vars set inline only apply
    to that command's environment; child processes spawned by that
    command inherit them via the usual POSIX env mechanism.

    Returns ``""`` when no value is supplied so callers can splice
    unconditionally:

        prefix = build_env_prefix(...)
        remote_cmd = f"{prefix} exec $SHELL -l" if prefix else "exec $SHELL -l"

    Order is fixed: SESSION_ID, NOTIFY_URL, NOTIFY_SECRET. Stable
    ordering lets log scrapers and tests rely on a predictable layout.
    """
    parts: list[str] = []
    if session_id:
        parts.append(f"WEBSH_SESSION_ID='{_q(session_id)}'")
    if notify_url:
        parts.append(f"WEBSH_NOTIFY_URL='{_q(notify_url)}'")
    if notify_secret:
        parts.append(f"WEBSH_NOTIFY_SECRET='{_q(notify_secret)}'")
    return " ".join(parts)


def build_env_exports(
    session_id: str | None = None,
    notify_url: str | None = None,
    notify_secret: str | None = None,
) -> str:
    """Return ``export WEBSH_FOO='...'; ...`` statements (no trailing space).

    Multi-statement form for remote commands that have more than one
    line / pipe / `;` separator — e.g. the persistent-tmux command
    that backgrounds a watchdog before exec'ing tmux. Inline-prefix
    semantics only attach env to the immediate `exec`; an `export`
    survives the rest of the script and is inherited by every child
    (tmux server, login shell, agent process).

    Returns ``""`` when nothing supplied so callers can splice
    unconditionally. Trailing space is intentional so concatenation
    with the next statement reads naturally:

        f"{build_env_exports(...)}exec tmux ..."
    """
    parts: list[str] = []
    if session_id:
        parts.append(f"export WEBSH_SESSION_ID='{_q(session_id)}'")
    if notify_url:
        parts.append(f"export WEBSH_NOTIFY_URL='{_q(notify_url)}'")
    if notify_secret:
        parts.append(f"export WEBSH_NOTIFY_SECRET='{_q(notify_secret)}'")
    if not parts:
        return ""
    return "; ".join(parts) + "; "


def build(
    host: str,
    user: str = "",
    port: int = 22,
    session_id: str | None = None,
    notify_url: str | None = None,
    notify_secret: str | None = None,
    extra_options: dict | None = None,
) -> list[str]:
    """Build a standalone ``ssh`` argv list with the WEBSH_* env prefix.

    This is the simple form for callers that don't need the legacy
    ControlMaster / persistent-tmux features. ``SSHSession._spawn``
    uses ``build_env_prefix`` instead and keeps its own argv builder.
    """
    cmd: list[str] = ["ssh", "-tt"]
    if port and port != 22:
        cmd += ["-p", str(port)]
    for k, v in (extra_options or {}).items():
        cmd += ["-o", f"{k}={v}"]
    target = f"{user}@{host}" if user else host

    env_prefix = build_env_prefix(
        session_id=session_id, notify_url=notify_url, notify_secret=notify_secret
    )
    remote_cmd = f"{env_prefix} exec $SHELL -l" if env_prefix else "exec $SHELL -l"
    cmd += [target, remote_cmd]
    return cmd
