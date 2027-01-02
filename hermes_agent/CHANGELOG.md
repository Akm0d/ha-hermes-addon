# Changelog

## 3005-1.1.3

- Upgraded Hermes container to stable version v1.1.3.

## 3005-1.1.2

- Upgraded Hermes container to stable version v1.1.2.

## 3005-1.1.1

- Upgraded Hermes container to stable version v1.1.1.

## 3005-1.1.0

- Upgraded Hermes container to stable version v1.1.0.

## 3005-1.0.8

- Upgraded Hermes container to stable version v1.0.8.

## 3005-1.0.7

- Upgraded Hermes container to stable version v1.0.7.

## 3005-1.0.6

- Upgraded Hermes container to stable version v1.0.6.

## 3005-1.0.4

- Add opt-in, token-authenticated remote machine backend on internal port 9121 while preserving Supervisor ingress.
- Advance the add-on packaging generation to 3005 for future automatic upstream updates.

## 3004-1.0.4

- Upgraded Hermes container to stable version v1.0.4.

## 3004-1.0.3

- Upgraded Hermes container to stable version v1.0.3.

## 3004-1.0.2

- Upgraded Hermes container to stable version v1.0.2.

## 3004-1.0.0

- Upgraded Hermes container to stable version v1.0.0.

## 3004-0.23.6

- Allow native browser gateway WebSocket upgrades through authenticated Supervisor ingress when fetch-site metadata is absent, while retaining Hermes socket-ticket validation.
- Preserve explicit cross-site rejection, Supervisor peer and prefix checks, and existing bootstrap restrictions.
- Add regression coverage for the missing-metadata compatibility path and authorization boundaries.

## 3003-0.23.6

- Draft native window-ticket bootstrap through Home Assistant ingress.
- Preserve browser credentials on subsequent requests; return 503 on backend connection failure.

## 3002-0.23.6

- Package unified webapp ingress authentication and native configuration initialization (PR #8).
- Validate and build the add-on even when the upstream image is unchanged.

## 3001-0.23.6

- Upgraded Hermes container to stable version v0.23.6.

## 3001-0.23.5

- Migrate to the gateway-hosted webapp behind Home Assistant ingress.
- Introduce packaging generation 3001 with upstream container version suffix.

## 3000.23.5-1

- Upgraded Hermes container to stable version v0.23.5.

## 3000.22.6-2

- Restore the Home Assistant add-on Docker build against upstream Hermes v0.22.6 by sourcing pinned xterm.js browser assets from an independent Node build stage instead of the upstream image's internal node_modules layout.
- Add a Docker build gate to release automation so incompatible upstream images cannot be auto-published without a successful add-on image build.

## 3000.22.6-1

- Change Home Assistant add-on versioning to 3000 plus the upstream Hermes major, so the current v0.22.6 image supersedes legacy add-on 2026.9.24-2.
- No change to the Docker image: still Hermes v0.22.6.

## 0.22.6-1

- Upgraded Hermes container to stable version v0.22.6.

## 2026.9.24-2

- Preserve user-installed Hermes plugins across Home Assistant add-on image upgrades by keeping user plugins under the persistent `/opt/data/plugins/` Hermes home.
- Add the persistent Hermes command compatibility symlink expected by `hermes doctor` without persisting image-owned application files.
- Add upgrade-persistence tests covering user plugins, sessions, memories, API credentials, bundled `ha-terminal`, restart idempotency, and image replacement.
- Make future automatic Hermes stable-container upgrades update the add-on changelog atomically.

## 2026.9.24-1

- Upgraded Hermes container to stable version v2026.9.24.

## 2026.9.21-15

- Remove the redundant Home Assistant API-key option and rely on Hermes' persistent `/opt/data/.env` key lifecycle.
- Normalize Home Assistant ingress WebSocket origin and client-identity headers for the loopback dashboard backend.

## 2026.9.21-14

- Keep rewritten bare Vite/Rolldown dependency-map paths relative so the preload runtime does not produce protocol-relative `//api/...` URLs.

## 2026.9.21-13

- Fix ingress rewriting for bare Vite/Rolldown dashboard dependency-map asset paths, keeping lazy-loaded pages under the dynamic Home Assistant ingress prefix.

## 2026.9.21-12

- Read and persist the OpenAI-compatible API bearer key through Supervisor self-options, inject it into s6 before Hermes starts, and remove obsolete Home Assistant options.

## 2026.9.21-11

- Mark ingress-adapter rewritten dashboard HTML and JavaScript as `no-store` and remove stale upstream validators.

## 2026.9.21-10

- Add globally available `ripwire`, `rg`, and `rtk` developer CLI tools, plus idempotent installation of Ripwire's official Hermes skills.

## 2026.9.21-9

- Rewrite lazy-loaded dashboard JavaScript static-resource URLs beneath the active Home Assistant ingress prefix.

## 2026.9.21-8

- Expose authenticated inbound Hermes A2A on TCP port `9900`.

## 2026.9.21-7

- Add the native `ha-terminal` Hermes dashboard plugin with an interactive PTY shell behind Home Assistant ingress.

## 2026.9.21-6

- Remove the native-config mirror, watcher, and restart machinery; Hermes now exclusively owns `/opt/data/config.yaml`.
- Configure the private upstream dashboard to bind `127.0.0.1:9120` behind the existing Home Assistant ingress adapter.
- Add Home Assistant Core and OpenAI-compatible API credentials as the only add-on options, and install the official `ha` CLI directly on `PATH`.

## 2026.9.21-5

- Refine the thin-wrapper Home Assistant ingress implementation.

## 2026.9.21-4

- Continue simplifying the add-on lifecycle around upstream Hermes supervision.

## 2026.9.21-3

- Begin the transition to upstream Hermes lifecycle management.

## 2026.9.21-2

- Replace the custom startup, nginx ingress, and web-terminal stack with the official Hermes image startup path.
- Persist Hermes' normal Docker home at `/opt/data` and expose its OpenAI-compatible API on TCP port `8642`.

## 2026.5.7-20

- Fix the full dashboard router basename by injecting the real ingress `/dashboard` prefix into the served HTML

## 2026.5.7-19

- Simplify the `/dashboard/` base-path rewrite to a relative `./` value to avoid nginx parse issues while keeping dashboard requests under the ingress subpath

## 2026.5.7-18

- Fix the nginx `/dashboard/` HTML rewrite expression by removing the invalid `$` regex syntax from the injected JavaScript replacement

## 2026.5.7-17

- Fix the nginx `/dashboard/` HTML rewrite syntax and compute the dashboard base path at runtime instead of using invalid nginx variable interpolation

## 2026.5.7-16

- Rewrite dashboard HTML at the nginx layer so `/dashboard/` no longer depends on Hermes honoring the forwarded prefix header

## 2026.5.7-15

- Publish the current custom ingress launcher and dashboard-route fixes as a new Home Assistant upgrade target

## 2026.5.7-14

- Fix launcher links by using `./dashboard/` and `./terminal/` so Home Assistant does not resolve them against the outer `/app/...` route

## 2026.5.7-13

- Fix `/dashboard/` asset and API routing by proxying Hermes dashboard subpaths explicitly

## 2026.5.7-12

- Fix the `/dashboard/` ingress route by stripping the dashboard prefix before proxying to Hermes

## 2026.5.7-11

- Keep the custom ingress launcher page as the add-on root and move the full Hermes dashboard to `/dashboard/`

## 2026.5.7-10

- Replace the root ingress view with a custom launcher page containing an embedded terminal and a button to open the full Hermes dashboard

## 2026.5.7-9

- Render the dashboard `Open Terminal` button via startup-injected JavaScript so it appears reliably with the SPA

## 2026.5.7-8

- Add the `Open Terminal` button by patching the upstream dashboard HTML at startup

## 2026.5.7-7

- Add an `Open Terminal` button to the dashboard when the terminal route is enabled

## 2026.5.7-6

- Redirect `/terminal` to `/terminal/` so Home Assistant ingress reaches the web terminal reliably

## 2026.5.7-5

- Add optional browser terminal access through ingress at `/terminal/`

## 2026.5.7-4

- Fix Home Assistant ingress `Invalid Host header` errors by forcing a loopback Host header through the internal nginx proxy

## 2026.5.7-3

- Fix Home Assistant startup by reading root-owned `/data/options.json` before Hermes drops privileges
- Split startup into a root wrapper (`run.sh`) and non-root runtime handoff (`addon-run.sh`)

## 2026.5.7-2

- Fix Home Assistant ingress blank page by adding an internal nginx proxy
- Translate Home Assistant `X-Ingress-Path` to Hermes dashboard `X-Forwarded-Prefix`
- Keep Hermes dashboard on loopback and expose ingress on port `9119`

## 2026.5.7-1

- Initial Home Assistant add-on scaffold
- Wraps `nousresearch/hermes-agent:v2026.5.7`
- Uses Home Assistant add-on `/data` as Hermes home
- Exposes Hermes dashboard through Home Assistant ingress
