# User guide

PeerTube Runner Monitor provides a read-only dashboard of activity
observed in the systemd journals of PeerTube Remote Runners.

## Dashboard

The dashboard displays:

- The monitored runner and its PeerTube instance.
- The observed systemd service status.
- The number of completed jobs.
- Job types, including HLS and Web Video transcoding.
- Observed processing durations.
- Distinct observed video identifiers.
- Historical activity and available video links.
- CSV export of runner statistics.

When several runners are configured, use the runner selector
to switch between their independent statistics.

The interface supports English, French, German, Italian and Spanish.

Statistics describe activity observed in available journal entries.
They are not necessarily the complete lifetime history of a runner.

A running systemd service does not guarantee an active connection
to its PeerTube instance.

## Automatic collection

The standalone installation collects data hourly and shortly after boot.

The browser displays published snapshots. It does not collect
runner activity directly.

Refreshing the dashboard does not trigger a new collection.

## Check the runner

Replace the example identifier with your configured runner:

```bash
ID="peertube-runner"

systemctl --no-pager status "$ID.service"

journalctl --no-pager -u "$ID.service" -n 30
```

## Run a manual collection

```bash
systemctl start "peertube-runner-monitor@$ID.service"

systemctl --no-pager show \
    "peertube-runner-monitor@$ID.service" \
    -p Result -p ExecMainStatus
```

Starting the monitor collector does not restart the PeerTube runner.

## Check automatic collection

```bash
systemctl --no-pager list-timers \
    'peertube-runner-monitor@*.timer'

systemctl --no-pager status \
    "peertube-runner-monitor@$ID.timer"
```

## Troubleshooting

### No statistics

Check that the configured service name and PeerTube origin are correct.

Confirm that the journal contains recognizable PeerTube runner messages.

```bash
journalctl --no-pager -u "$ID.service" -n 50
```

### Collection failure

Inspect the collector journal:

```bash
journalctl --no-pager \
    -u "peertube-runner-monitor@$ID.service" -n 50
```

Check file permissions, configuration and available disk space.

### Outdated dashboard

Check the timer and the last collection result.

Confirm that Nginx can read the published snapshot.

Do not delete the private state to resolve a display problem.

### Authentication failure

Check the Nginx configuration and dedicated password file.

```bash
nginx -t
```

To update an existing dashboard password:

```bash
htpasswd -B /etc/nginx/prm-standalone.htpasswd prm-admin
```

### Missing runner in the selector

Check the runner configuration, regenerate the runner index
and verify the corresponding Nginx location.

Follow the additional runner procedure in
[INSTALLATION.md](INSTALLATION.md).

## Pause monitoring

```bash
systemctl disable --now \
    "peertube-runner-monitor@$ID.timer"
```

This stops future automatic collections, not the PeerTube runner.\nA collection already in progress may still finish.

To resume:

```bash
systemctl enable --now \
    "peertube-runner-monitor@$ID.timer"
```

## Historical data

Private historical data is stored in:

`/var/lib/peertube-runner-monitor/`

Published snapshots are stored separately in:

`/var/lib/peertube-runner-monitor-public/`

Keep regular backups of private historical state and configuration.

Do not manually edit state files or share them publicly.

## YunoHost installations

YunoHost installations use different paths and systemd unit names.

Use the dedicated YunoHost package documentation for installation,
maintenance and upgrades.

Do not apply the standalone filesystem instructions to an existing
YunoHost installation.

## Reporting issues

Include the application version, operating system, architecture,
installation method and relevant error messages.

Remove credentials, tokens and sensitive operational information
before sharing diagnostic logs.

See [CONTRIBUTING.md](CONTRIBUTING.md) and
[SECURITY.md](SECURITY.md).
