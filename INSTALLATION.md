# Standalone installation

PeerTube Runner Monitor is a read-only monitoring application for
PeerTube Remote Runners managed by systemd.

It does not require YunoHost, Docker, Node.js or a database at runtime.
It does not install, configure, restart or control PeerTube runners.

For YunoHost installations, use the dedicated YunoHost package instead.

## 1. Supported environments

The standalone installation procedure has been tested on:

- Debian 12 AMD64, inside an Incus/LXC container.
- Debian 13 AMD64, inside an Incus/LXC container.
- Debian 13 ARM64, inside a QEMU virtual machine.

These tests used simulated runner logs, real systemd services,
real journal collection and Nginx.

Other Linux distributions have not been validated.

## 2. Prerequisites

- A working PeerTube Remote Runner managed by systemd.
- Python 3.11 or later.
- systemd and journald.
- Nginx.
- Administrative access to the host.
- Access to the journal of the monitored service.

The monitor must run on the host where the runner journal is available.

The examples below use `peertube-runner.service` and
`https://video.example.org`. Replace them with your actual service
name and PeerTube instance origin.

Run the installation commands in a root Bash shell.

## 3. Install dependencies

```bash
apt-get update

apt-get install -y --no-install-recommends \
    python3 nginx apache2-utils curl ca-certificates
```

On a fresh system, installing Nginx may enable its default HTTP site.
Review your firewall and existing Nginx configuration before proceeding.

Do not remove existing websites from a shared server.

## 4. Obtain the application

Download the source archive of a published release from the project
repository and verify its SHA256 checksum against the published checksum.

Extract the verified archive into a trusted directory.

Enter the extracted source directory before running:

```bash
SRC="$(pwd -P)"

test -f "$SRC/collector.py"
test -f "$SRC/discover.py"

python3 "$SRC/scripts/prepare_assets.py" --check
```

The following instructions assume a fresh installation.
Do not overwrite an existing installation or its historical data.

## 5. Identify your runner

```bash
systemctl --no-pager list-units \
    --type=service --all | grep -i peertube
```

Inspect the selected service:

```bash
systemctl --no-pager status peertube-runner.service

journalctl --no-pager \
    -u peertube-runner.service -n 30
```

The collector supports simple systemd service names using ASCII letters,
digits, underscores and hyphens, starting with a letter or digit.

Names must be between 1 and 128 characters, excluding `.service`.

Systemd instance names containing `@`, paths, spaces and shell
metacharacters are not supported.

The reserved YunoHost naming convention remains supported.

## 6. Create the dedicated account

```bash
useradd --system --user-group --no-create-home \
    --shell /usr/sbin/nologin prm-collector
```

The collector receives journal access through its systemd unit,
not through permanent membership in the systemd-journal group.

## 7. Install application files

```bash
APP="/opt/peertube-runner-monitor"
CONF="/etc/peertube-runner-monitor"
DATA="/var/lib/peertube-runner-monitor"
PUBLIC="/var/lib/peertube-runner-monitor-public"

install -d -o root -g root -m 0755 \
    "$APP" "$APP/web/fonts"

install -o root -g root -m 0644 \
    "$SRC"/{collector.py,discover.py,LICENSE,LICENSE-ALF.md,NOTICE.md} \
    "$APP/"

install -o root -g root -m 0644 \
    "$SRC"/web/{index.html,runner.js,i18n.js,runner.css,theme-fonts.css,favicon.png,peertube-logo.svg} \
    "$APP/web/"

install -o root -g root -m 0644 \
    "$SRC"/web/fonts/{LibreBaskerville,LibreCaslonDisplay,SourceSans3}{.ttf,-OFL.txt} \
    "$APP/web/fonts/"

install -d -o root -g prm-collector \
    -m 0750 "$CONF" "$DATA"

install -d -o root -g www-data \
    -m 0755 "$PUBLIC"
```

## 8. Configure a runner

Set the actual service name without the `.service` suffix
and the corresponding PeerTube origin:

```bash
ID="peertube-runner"
ORIGIN="https://video.example.org"

(
set -Eeuo pipefail
umask 077

python3 -B - "$ID" "$ORIGIN" <<'CONFIG'
import sys

sys.path.insert(0, "/opt/peertube-runner-monitor")

from collector import validate_config

validate_config({
    "unit": sys.argv[1] + ".service",
    "instance": sys.argv[2],
})
CONFIG

test "$(systemctl show "$ID.service" \
    -p LoadState --value)" = loaded

for TARGET in "$CONF/$ID.json" "$DATA/$ID" "$PUBLIC/$ID"
do
    test ! -e "$TARGET"
    test ! -L "$TARGET"
done

install -d -o prm-collector -g prm-collector \
    -m 0700 "$DATA/$ID"

install -d -o prm-collector -g www-data \
    -m 2750 "$PUBLIC/$ID"

python3 - "$CONF/$ID.json" "$ID" "$ORIGIN" <<'CONFIG'
import json
import sys

with open(sys.argv[1], "x") as f:
    json.dump({
        "unit": sys.argv[2] + ".service",
        "instance": sys.argv[3],
    }, f)
    f.write(chr(10))
CONFIG

chown root:prm-collector "$CONF/$ID.json"
chmod 0640 "$CONF/$ID.json"
)
```

The origin must contain the scheme and hostname, with a port
if required. Do not include an API path, credentials or a query string.

Do not continue if the configuration block fails.\n\nEach runner has a separate configuration, historical state
and published snapshot.

Do not reuse an existing history directory for another
runner or PeerTube origin.

## 9. Install the systemd units

```bash
install -o root -g root -m 0644 \
    "$SRC"/systemd/peertube-runner-monitor@.{service,timer} \
    /etc/systemd/system/

systemd-analyze verify \
    /etc/systemd/system/peertube-runner-monitor@.service \
    /etc/systemd/system/peertube-runner-monitor@.timer

systemctl daemon-reload

systemctl start "peertube-runner-monitor@$ID.service"

systemctl --no-pager show \
    "peertube-runner-monitor@$ID.service" \
    -p Result -p ExecMainStatus
```

The expected result is `Result=success` and `ExecMainStatus=0`.

The collector is a oneshot service. It normally becomes inactive
after a successful collection.

Check the published snapshot and permissions:

```bash
test -s "$PUBLIC/$ID/monitor.json"

runuser -u www-data -- test -r "$PUBLIC/$ID/monitor.json"
runuser -u www-data -- test ! -w "$PUBLIC/$ID/monitor.json"
runuser -u www-data -- test ! -r "$DATA/$ID/state.json"
runuser -u www-data -- test ! -r "$CONF/$ID.json"
```

## 10. Generate the runner index

```bash
python3 -B - <<'PY'
import json
import sys
from pathlib import Path

app = Path("/opt/peertube-runner-monitor")
sys.path.insert(0, str(app))

from discover import manifest
from collector import atomic_json

conf = Path("/etc/peertube-runner-monitor")
configs = [json.loads(p.read_text()) for p in sorted(conf.glob("*.json"))]

assert configs, "No runner configuration found"

atomic_json(
    app / "web/runners.json",
    manifest(configs),
    mode=0o644,
)
PY
```

This operation uses the manually configured runners.
It does not require YunoHost discovery.

## 11. Configure Nginx authentication

Create a dedicated password file:

```bash
htpasswd -c -B /etc/nginx/prm-standalone.htpasswd prm-admin

chown root:www-data /etc/nginx/prm-standalone.htpasswd
chmod 0640 /etc/nginx/prm-standalone.htpasswd
```

Choose a strong password when prompted.

Use `-c` only when creating the password file for the first time.
It overwrites an existing file.

## 12. Configure the web interface

Create `/etc/nginx/conf.d/prm-standalone.conf` with the following
configuration.

Replace both occurrences of `peertube-runner` in the runner
location and alias with your configured runner identifier.

```nginx
server {
    listen 127.0.0.1:8081;
    server_name localhost;

    root /opt/peertube-runner-monitor/web;
    index index.html;

    auth_basic "PeerTube Runner Monitor";
    auth_basic_user_file /etc/nginx/prm-standalone.htpasswd;

    autoindex off;
    disable_symlinks on;

    add_header Cache-Control "no-store" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Referrer-Policy "no-referrer" always;
    add_header Content-Security-Policy "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; font-src 'self'; connect-src 'self'; base-uri 'none'; object-src 'none'; frame-ancestors 'none'; form-action 'none'" always;

    location = /runners/peertube-runner/monitor.json {
        alias /var/lib/peertube-runner-monitor-public/peertube-runner/monitor.json;
        limit_except GET { deny all; }
    }

    location / {
        limit_except GET { deny all; }

        if ($uri !~ "^/(|index\.html|runner\.js|i18n\.js|runner\.css|theme-fonts\.css|favicon\.png|peertube-logo\.svg|fonts/(LibreBaskerville|LibreCaslonDisplay|SourceSans3)\.ttf|runners\.json)$") {
            return 404;
        }

        try_files $uri $uri/ =404;
    }
}
```

Validate and activate the configuration:

```bash
nginx -t

systemctl enable --now nginx
systemctl reload nginx
```

The monitor listens only on `127.0.0.1:8081`.

On a dedicated host, disable the unused default Nginx website
if appropriate. Preserve existing websites on shared servers.

## 13. Verify HTTP access

Without authentication, the following request must return HTTP 401:

```bash
curl --noproxy '*' -sS -o /dev/null -w '%{http_code}\n' \
    http://127.0.0.1:8081/
```

With valid authentication, the following request must return HTTP 200:

```bash
curl --noproxy '*' -u prm-admin -sS -o /dev/null -w '%{http_code}\n' \
    "http://127.0.0.1:8081/runners/$ID/monitor.json"
```

An authenticated request for private state must return HTTP 404:

```bash
curl --noproxy '*' -u prm-admin -sS -o /dev/null -w '%{http_code}\n' \
    "http://127.0.0.1:8081/runners/$ID/state.json"
```

Do not proceed if private files are accessible.

## 14. Enable automatic collection

```bash
systemctl enable --now "peertube-runner-monitor@$ID.timer"

systemctl --no-pager list-timers \
    'peertube-runner-monitor@*.timer'
```

By default, the timer runs hourly and two minutes after boot.

## 15. Access the dashboard

From your workstation, create an SSH tunnel:

```bash
ssh -N -o ExitOnForwardFailure=yes \
    -L 127.0.0.1:18081:127.0.0.1:8081 \
    user@your-server
```

Open the following address in your browser:

http://127.0.0.1:18081/

Authenticate using the dedicated Nginx account.

The SSH command intentionally remains active while the tunnel is open.
Press Ctrl+C to close it.

For remote web access without an SSH tunnel, configure an authenticated
HTTPS reverse proxy. Do not expose HTTP Basic Authentication over
an unencrypted network.

## 16. Add another runner

For each additional runner:

1. Repeat section 8 with a different service identifier and origin.
2. Run its collector as described in section 9.
3. Regenerate the runner index using section 10.
4. Add a dedicated exact Nginx location for its published snapshot.
5. Validate and reload Nginx.
6. Verify authenticated and unauthenticated HTTP access.
7. Enable its timer.

The dashboard will offer a runner selector.

Each runner keeps its own historical data.

## 17. Security considerations

- Keep application files and configurations owned by root.
- Never expose private state files or raw system journals through Nginx.
- Keep the dashboard authenticated.
- Preserve the systemd hardening options.
- The systemd-journal supplementary group grants broad journal access.
  Filtering by service name is not a journal access-control boundary.
- Published snapshots may contain operational metadata and video identifiers.
- LXC images may override some systemd hardening settings, including
  NoNewPrivileges, ProtectControlGroups and ProtectKernelTunables.
- Runtime confinement was tested in a Debian 13 ARM64 virtual machine.
- These tests are not a comprehensive security audit.

## 18. Backups and upgrades

Back up runner configurations, private historical data and the web
server configuration before upgrading.

Stop monitor timers and ensure the corresponding collectors have
finished before copying historical state.

Never remove historical data as part of a routine update.

The migration of the collector from version 2.0.0 to the standalone
candidate was tested without historical data loss.

A complete automated standalone upgrade procedure is not yet provided.

See [USAGE.md](USAGE.md) for daily operation and troubleshooting.
