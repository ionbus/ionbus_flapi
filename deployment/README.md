# Deploy Flapi behind Caddy or Nginx

- [Develop locally](#local-development) with two Caddy test accounts.
- [Build a standalone OCI image](#standalone-oci-image) for Linux AMD64.
- [Try containers](#one-compose-file-two-profiles) with either proxy.
- [Run on separate hosts](#native-services-and-proxmox-lxc) using native services.

Local proxy tests and Compose configuration validation passed on macOS.
Docker, rootless Podman and separate-host deployment still need live testing.

The example server is a teaching application with shared simulated data.
Keep it private. Review routes, authorization, data handling and credentials
before deploying your own application. Use one Flapi process for the
in-process streams and jobs.

## Local development

From a generated example project on macOS, Windows or Linux, run

```sh
python -m ionbus_flapi.setup_proxy --dev
```

This downloads a pinned Caddy release into `.flapi-proxy`, checks its
digest and asks for two test passwords. To supply a binary, append
`--caddy PATH`. Run these commands in separate terminals in the project.

```sh
python app.py config/local_proxy.yaml
python -m ionbus_flapi.run_proxy
```

Open [Who am I?](https://localhost:8443/Example_Flapi/Grids/WhoAmI).
The project CA is local and untrusted by default. VS Code's embedded
browser can have different trust settings from an external browser.
Follow the **Local Caddy and two users** section of the example project's
README to inspect the root certificate and try two accounts. Stop the
local proxy before using port 8443 for Compose.

## Standalone OCI image

Run the commands below from `deployment/oci/` in the Flapi checkout.
This standalone image uses Pixi to install the locked Linux x86-64
environment, including Python 3.13, Robyn, FastAPI, Flask and Dash.
The browser libraries download at build time. The Compose deployment
below has its own Dockerfile and proxy settings.

### Build and export with Podman

Use a running Podman machine on macOS. If the official installer is
outside your shell path, run `export PATH="/opt/podman/bin:$PATH"`.
Check `podman machine list` and start a stopped machine with
`podman machine start`.

In `deployment/oci/`, check the lockfile and build the example for an
x86-64 host. The Pixi stage runs on the builder's native architecture
and installs the Linux x86-64 packages. On Apple Silicon, the final
stage and the smoke test still use AMD64 emulation.

```sh
version=1.5.0.0
image="localhost/flapi-demo:$version"
archive="flapi-demo-$version-linux-amd64.tar"
builder=linux/arm64  # Use linux/amd64 on an x86-64 builder.
pixi lock --check
podman build --platform linux/amd64 --format oci \
  --build-arg BUILDPLATFORM="$builder" -t "$image" .
podman image inspect "$image" --format '{{.Os}}/{{.Architecture}} {{.Id}}'
podman run --rm --platform linux/amd64 "$image" python -c \
  'import ionbus_flapi, robyn, fastapi, flask, dash; print(ionbus_flapi.__version__)'
mkdir -p ../../dist/oci
podman save --format oci-archive -o "../../dist/oci/$archive" "$image"
(cd ../../dist/oci && shasum -a 256 "$archive" > "$archive.sha256")
podman run --rm --platform linux/amd64 -p 127.0.0.1:15050:5050 "$image"
```

Confirm the reported version matches the tag. For a Linux destination,
copy both the archive and checksum together and run
`sha256sum -c flapi-demo-1.5.0.0-linux-amd64.tar.sha256` in their directory.
Keep the previous image available until the new server passes the checks.

Alternatively, use Docker Buildx with a builder supporting OCI export.

```sh
mkdir -p ../../dist/oci
docker buildx build --platform linux/amd64 --provenance=false --output type=oci,dest=../../dist/oci/flapi-demo-1.5.0.0-linux-amd64.tar .
```

Open the [local example](http://127.0.0.1:15050/Example_Flapi/). Standalone
mode has no proxy authentication. Keep it private. Robyn is the default.
To switch servers, append `python app.py config/fastapi.yaml` or
`python app.py config/flask.yaml` to the run command after the image name.
The app runs as UID 10001 and writes its example state in
`/srv/demo/.flapi-cache`. Mount a writable volume there to retain state
across replacements.

### Release checklist

1. **Before tagging**, set both Flapi pins in `deployment/oci/pixi.toml`
   to the planned release. Update the version and archive names above.
   Include these changes in the release commit so the tag requests the
   same version of Flapi.
2. **After Conda publication**, run `pixi lock` from `deployment/oci/` and
   review the resolved versions. A checkout of a tag created before
   publication needs this step because the new packages were unavailable
   when its lockfile was written. Run `pixi lock --check` before building.
3. Commit the resolved lockfile and test the image against the published
   packages. Leave the archives in `dist/oci/` outside Git.

For 1.5.0.0 the recipe update followed the release tag. Use the updated
recipe on the branch for this image. The recipe at the tag still targets
1.4.0.0.

Before switching a reverse proxy to the replacement, verify the home
page and [L2 order book](http://127.0.0.1:15050/Example_Flapi/LiveData/l2_book).
Check that the book updates with automatic sizing. Preserve the deployment's
proxy and access controls and verify sign-in and live data again through
the external URL. Switch back to the previous upstream if either fails.

### Scheduled restarts with rootless Podman

On a Linux host running systemd, let a **service** own the container and
have a **timer** restart that service. In a local Podman VM test, calling
`podman restart` directly from a short-lived timer service left the app
running but its published port unreachable. Check the URL through the
published port after every restart.

For a previously created, stopped container named `flapi-demo`, put these
three files in `~/.config/systemd/user/` as the user who owns the container.
Use a single supervisor. Do not combine these units with Compose or an
existing service managing the same container.

**flapi-demo.service**

```ini
[Unit]
Description=Flapi example server

[Service]
ExecStart=/usr/bin/podman start -a flapi-demo
ExecStop=/usr/bin/podman stop --time 30 flapi-demo
TimeoutStopSec=45s

[Install]
WantedBy=default.target
```

**flapi-nightly.service**

```ini
[Service]
Type=oneshot
ExecStart=/usr/bin/systemctl --user try-restart flapi-demo.service
```

**flapi-nightly.timer**

```ini
[Timer]
OnCalendar=*-*-* 03:00:00 America/New_York
AccuracySec=1s
Persistent=false

[Install]
WantedBy=timers.target
```

```sh
systemctl --user daemon-reload
systemctl --user enable --now flapi-demo.service flapi-nightly.timer
systemctl --user list-timers flapi-nightly.timer
```

The user service manager must be running at the scheduled time. A missed
run is skipped and a manually stopped server stays stopped. Test a restart
during a maintenance window with `systemctl --user start flapi-nightly.service`.
Check `journalctl --user -u flapi-demo.service` and request the homepage
through the published port. A service start alone does not establish readiness.

Podman sends SIGTERM and proceeds as soon as the process exits. After
30 seconds it sends SIGKILL if necessary. The outer 45-second timeout
allows time for Podman itself to finish. Allow additional time for the
new process to initialize. Live connections and in-memory jobs end.
Give each server its own writable cache directory.

This setup applies to a Podman-managed container. A Proxmox LXC created
from an OCI archive uses the Proxmox guest lifecycle. Verify that path
separately before scheduling restarts on a live host.

## One Compose file, two profiles

Run the generator from the project containing the test accounts.
Generation is offline and requires a new destination. It copies the
bcrypt password hashes and generates a fresh proxy secret. It leaves
the project and development certificates alone. Use `--users PATH` to
supply a separate Caddy users file with one name and bcrypt hash per line.

```sh
python -m ionbus_flapi.setup_deployment lab
cd lab
```

Create `.env` with one line, e.g. `FLAPI_VERSION=1.2.0.0` **once that
version is on PyPI**. Set it to the exact published version you want
with collaborative support. The Dockerfile creates a fresh example from
that version. Only `image/` goes into the build context. The container
does not use your local checkout or project edits.

Choose one profile. With Docker Compose run

```sh
docker compose --profile caddy config -q
docker compose --profile caddy up --build
```

With rootless Podman and a [Compose provider](https://docs.podman.io/en/latest/markdown/podman-compose.1.html) run

```sh
podman compose --profile caddy config
podman compose --profile caddy up --build
```

The app runs as UID 10001 with all Linux capabilities dropped. A TCP
healthcheck checks the listener. It does not test login or API responses.
Both services restart unless stopped. The proxy publishes only loopback
port 8443. The app listens on 5051
inside an [internal network](https://docs.docker.com/compose/how-tos/networking/).
The browser needs CDN access for the example libraries. Keep the project
directory private. On Windows check the directory ACL. The private
directory holds the shared key, derived snippets and password hashes.
Never commit it, dump the expanded proxy configuration or put the secret
in the image.

To rotate the key, generate a fresh deployment in a sibling directory
called `new`. Stop both services. From the current deployment directory
on Unix, replace the three matching files together. Use `install` to
replace the read-only secret and preserve the required modes.

```sh
install -m 0444 ../new/private/secret private/secret
install -m 0600 ../new/private/caddy-key private/caddy-key
install -m 0600 ../new/private/proxy-key.conf private/proxy-key.conf
```

Recreate both services so the bind mounts pick up the new files.

**Protect the generated directories.** On Unix both the project and
`private/` are owner-only (0700). The `private/secret` file is 0444
so the unprivileged app can read its individual read-only bind mount
regardless of host UID. Host privacy depends on the parent directories.
Do not widen their permissions or copy the secret to a shared directory.
For native services, install the secret with mode 0600 owned by the
service account. Check equivalent Windows ACLs before use.

- **Caddy** stores its new local CA and certificates in the
  `certificates` volume. Copy only the public root for inspection with
  `docker compose --profile caddy cp caddy:/srv/data/pki/authorities/local/root.crt ./lab-root.crt`.
  The local development CA is separate.
- **Nginx** needs a matching localhost certificate chain and private key
  in `private/localhost.crt` and `private/localhost.key`. Use Nginx 1.25.1+
  with the [HTTP/2 module](https://nginx.org/en/docs/http/ngx_http_v2_module.html)
  for multiple streaming tabs. The example limits request bodies to
  [16 MiB](https://nginx.org/en/docs/http/ngx_http_core_module.html#client_max_body_size).
  Adjust this and the application limit together if larger uploads are needed.
  For a local
  trial with OpenSSL 3, run the following from the generated directory.
  Keep the test key private and replace the pair when it expires.

  ```sh
  openssl req -x509 -newkey rsa:2048 -noenc -days 7 -subj /CN=localhost -addext subjectAltName=DNS:localhost -keyout private/localhost.key -out private/localhost.crt
  docker compose --profile nginx config -q
  docker compose --profile nginx up --build
  ```

Use `docker compose --profile caddy down` before switching, substituting
the current profile and engine. Keep the volumes to retain the CA and
SQLite changes. The two profiles share the positions volume. Recreate the
proxy if you replace the application container and its address changes.

**Rootless checklist.** Start the engine as the owner of the generated
files. The default rootless UID mapping lets container root read that
user's files. The Nginx worker reads only a separately mounted password
file after dropping privileges. Mounts use shared SELinux labels. Use a
dedicated directory. Check that the provider honors profiles, shared
labels and the internal network. Confirm that the app can write its
cache as UID 10001 and Caddy can write its data volume. Existing cache
volumes may still belong to root. Back up their contents and check the
volume owner before reusing them. Inspect UID mappings before
changing ownership. Keep key files private. Record the public root's
fingerprint and save a disk edit, then run down and up again and verify
both survived.

## Native services and Proxmox LXC

Start with two unprivileged Linux system containers on a private bridge.
Run the proxy service in one and the Python application in the other.
This layout needs no nested container engine. Example addresses are
`10.20.0.10` for the proxy and `10.20.0.11` for the application.

1. Allow inbound TCP 5051 on the app only from the proxy. Restrict the
   proxy's HTTPS port to intended clients. Never forward port 5051 on the
   router. The upstream carries the shared credential. Use an isolated
   trusted link or an encrypted tunnel between hosts.
2. Install the selected Python package in `/srv/venv` on the app host
   and place the project in `/srv/demo`. Use a dedicated `flapi` account.
   Copy the generated `proxy.yaml` to `/srv/demo/config/proxy.yaml`.
   Set `host: 10.20.0.11`, `public_url: https://flapi.example.net`,
   `proxy_secret_file: /etc/flapi/secret` and
   `example_cache_dir: /var/lib/flapi`. Transfer only `private/secret`
   to the app, readable by that account. Install `flapi.service` under
   `/etc/systemd/system/`, run `systemctl daemon-reload` and
   `systemctl enable --now flapi`. Check `journalctl -u flapi`.
   Download static files before starting the service. The unit makes
   project files read-only. Keep logs and other mutable state under
   `/var/lib/flapi` or explicitly grant narrow writable paths.
3. On the proxy host use the generated configuration for your chosen
   proxy. Replace `app:5051` with `10.20.0.11:5051`. Match the external
   hostname and port to `public_url`. Provision real user accounts and
   your chosen trusted certificate. Distribute only the necessary proxy
   files. Replace the sample account grants before using real data.
4. For Caddy, set the site address to `https://flapi.example.net`.
   Replace `tls internal` with your certificate and key paths or configure
   automatic HTTPS with a suitable validation method. Set an absolute
   writable storage path for the Caddy service. Keep the imported files
   beside the configuration in `private/`. Validate with
   `caddy validate --config /etc/caddy/Caddyfile`. The example disables
   the admin API, so restart the service for changes.
5. For Nginx, install the full config as `/etc/nginx/nginx.conf` on a
   dedicated host. Set `listen 443 ssl;`, `server_name`, certificate
   paths and upstream. With Nginx older than 1.25.1, remove `http2 on;`
   and use `listen 443 ssl http2;` instead. Use
   `/etc/nginx/private/proxy-key.conf` for the include and an absolute
   path to an htpasswd file readable by the
   worker. Check bcrypt support in the target system's crypt library.
   Set PID and temporary paths for the distribution's service unit,
   then run `nginx -t` before restarting. Preserve
   [proxy_buffering off](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_buffering)
   for SSE and streamed downloads.

Both proxies must replace the identity and proxy key, discard incoming
aliases and preserve the external Host including a nondefault port.
Keep `require_identity: true`. For a different `identity_header`, replace
the corresponding proxy header and strip its underscore aliases too.
The application reads only `get_request_context().authenticated_user`
for attribution. API handlers still check permissions and same-origin
writes. Authentication alone does not grant access to every row.

## Tailscale Serve

For a private tailnet trial on the proxy host, keep basic authentication.
Use the generated Caddyfile with the correct private backend address.
Change the site to `http://:8080`, add `bind 127.0.0.1`, and
remove `tls internal`. Run [Tailscale Serve](https://tailscale.com/kb/1242/tailscale-serve)
on that same host with `tailscale serve --bg http://127.0.0.1:8080`.
Use the HTTPS hostname from `tailscale serve status` as Flapi's
`public_url`. Inside Caddy's reverse proxy set `header_up Host` to that
exact hostname and `header_up X-Forwarded-Proto https`. Restart both
services. Restrict access with tailnet policy and test from another
authorized device. Leave public Funnel disabled. Disable this mapping
with `tailscale serve --https=443 off` when finished.

## Optional Google accounts

Use [OAuth2 Proxy's Google provider](https://oauth2-proxy.github.io/oauth2-proxy/configuration/providers/google/)
on a private listener. Register the exact HTTPS callback
`https://flapi.example.net/oauth2/callback` in Google. Configure the
client ID, client secret, secure cookie secret and redirect URL outside
Git. Use a dedicated hostname, secure cookies, `--reverse-proxy=true`,
`--set-xauthrequest=true` and an
[authenticated emails file](https://oauth2-proxy.github.io/oauth2-proxy/configuration/overview/)
with one permitted address per line. Omit wildcard and broad domain
grants. Map verified emails to application accounts explicitly.

Replace Basic authentication for this host. Route `/oauth2/*` to the
private OAuth2 Proxy service, preserving the external host and scheme.
Keep its listener inaccessible to clients. Use `/oauth2/start` to initiate
login. Return 401 for expired API requests so an edit is never redirected
and replayed at a sign-in endpoint.

- With [Caddy forward_auth](https://caddyserver.com/docs/caddyfile/directives/forward_auth),
  clear any incoming `X-Auth-Request-Email` before the auth check. In
  an ordered `route` block use `forward_auth 127.0.0.1:4180` with
  `uri /oauth2/auth` and `copy_headers X-Auth-Request-Email`. Replace
  the Basic identity assignment in the app reverse proxy with
  `header_up X-Webauth-User {http.request.header.X-Auth-Request-Email}`.
- With [Nginx auth_request](https://nginx.org/en/docs/http/ngx_http_auth_request_module.html),
  send a bodyless internal subrequest to `/oauth2/auth` with the session
  cookie and original URL. Set
  `auth_request_set $email $upstream_http_x_auth_request_email;`
  and replace the identity assignment with
  `proxy_set_header X-Webauth-User $email;`.

Preserve the other identity stripping and shared-key rules. Test a missing
email, a denied account, a spoofed header, logout and an expired session.
Review cookie forwarding and refresh behavior before handling sensitive
data. These integration notes require testing against your identity provider.

## Acceptance checks

- Open WhoAmI with each account. Check the HTTPS URL, a spoofed header,
  a missing login, direct backend rejection and private report ownership.
- Try SharedPositions in separate profiles. Confirm conflicts, Retry and
  Cancel. In LiveData/verified_pnl pause, wait for queued updates and
  resume. The verified revision should advance without a gap.
- Interrupt Grids/OrdersCSV and fetch another page. Test an upstream
  failure mid-export. Discard partial output even if HTTP 200 already
  arrived. For critical exports verify expected row counts or a separate
  digest. Measure time to first body byte and validate the complete ZIP
  from Grids/OrdersExcel. Allow enough upstream idle time for generation.
- Repeat after recreation and verify that only the proxy port is exposed.
