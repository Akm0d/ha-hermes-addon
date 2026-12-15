# Hermes Agent Add-on

![Hermes Agent Home Assistant Add-on](logo.png)

Run Hermes Agent inside Home Assistant with a native add-on wrapper around the official upstream image.

Highlights:
- Hermes OpenAI-compatible API exposed on TCP port `8642`
- Home Assistant app-network API endpoint: `http://ab25b854-hermes-agent:8642/v1`
- persistent Hermes state stored at its normal Docker home, `/opt/data`
- bundled `ripwire`, `rg`, and `rtk` developer CLIs for Hermes agents and the dashboard Terminal
- support for `amd64` and `aarch64`
- pinned to `nousresearch/hermes-agent:v2026.9.24`

## Optional remote Hermes machine (tailnet only)

The Home Assistant panel continues to use the Supervisor-only ingress proxy
on 9119 and the private gateway Webapp on 127.0.0.1:9120. Do not expose
either of these directly. Hermes v1.0.4 disables the private window-ticket
handoff when the Webapp's public authentication gate is enabled, so changing
the existing listener to a public bind would break ingress bootstrap.

For native Hermes remote-machine clients, this add-on optionally starts a
separate, headless, token-gated Hermes backend on container port **9121**.
This uses the upstream `hermes serve` compatibility backend, not a second
messaging gateway. It is not published on the HA host. The upstream command
is deprecated, so this is a compatibility approach for the pinned version
and must be revisited on upgrades.

To opt in, from the Hermes add-on's administrative shell, configure
`dashboard.public_url` in persistent `/opt/data/config.yaml` to the external
HTTPS origin (not `webapp.public_url`). If needed, configure
`dashboard.trusted_proxies` with the actual, narrowly scoped proxy IP.
Do not use a wildcard or trust the entire add-on network.

Create the opt-in credential file without printing the token:

```bash
/opt/hermes/.venv/bin/python - <<'PY'
import os
import pwd
import secrets
from pathlib import Path

user = pwd.getpwnam("hermes")
os.initgroups(user.pw_name, user.pw_gid)
os.setgid(user.pw_gid)
os.setuid(user.pw_uid)
os.umask(0o077)
path = Path("/opt/data/remote-machine.token")
if not path.exists():
    with path.open("x") as f:
        f.write(secrets.token_urlsafe(32) + "\n")
    print("Remote machine token created")
else:
    print("Token already exists; not overwritten")
PY
```

Restart the add-on. Configure Tailscale Serve to proxy its tailnet-only
HTTPS origin to `http://<hermes-addon-hostname>:9121` (use the hostname
of your installation). Do not use Funnel or forward port 9121 publicly.
Use the same HTTPS origin as the remote machine URL in Hermes, and enter
the contents of `/opt/data/remote-machine.token` as the session token.
Read it only in a private local terminal; never paste it into logs or chat.
Keep the token distinct from the private Webapp's generated session token.
Anyone who possesses it has administrative access to Hermes.

Before relying on this feature, verify:

- `GET /api/status` returns JSON with `auth_required: true` and the
  `session-token` provider through the HTTPS proxy.
- `GET /api/auth/me` with no token or a wrong token is rejected; with
  the provisioned token it succeeds.
- The remote-machine client connects, lists sessions and completes a
  harmless chat using the intended HA agent.
- Home Assistant ingress still opens and can chat, including after restart.
- A2A and the OpenAI-compatible API still work on the original ports.

To opt out, remove the remote-machine credential file and restart the
add-on, then remove only its dedicated Tailscale proxy route. The HA ingress
and the existing messaging gateway remain unchanged. Rotate the credential
by replacing the private file and restarting. Do not commit the token.
