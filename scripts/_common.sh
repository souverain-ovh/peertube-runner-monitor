#!/bin/bash
# Fixed package identity; never manipulate PeerTube runner units.
prm_assert_paths() {
    [[ "$app" == peertube_runner_monitor && "$install_dir" == /var/www/peertube_runner_monitor && "$data_dir" == /var/lib/peertube_runner_monitor ]]
}

prm_stop_timers() {
    local cfg id unit
    [[ -f "/etc/systemd/system/$app@.timer" ]] || return 0
    for cfg in "$install_dir"/config/peertube_remote_runner*.json; do
        [[ -f "$cfg" ]] || continue
        id="${cfg##*/}"
        id="${id%.json}"
        [[ "$id" =~ ^peertube_remote_runner(__[0-9]{1,10})?$ ]] || return 1
        unit="$app@$id.timer"
        if systemctl is-enabled --quiet "$unit"; then
            systemctl disable --now "$unit"
        else
            systemctl stop "$unit"
        fi
        systemctl stop "$app@$id.service"
    done
}

prm_copy_sources() {
    # Sources are shipped with the package, not downloaded at install time.
    local source_dir
    source_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
    python3 "$source_dir/scripts/prepare_assets.py" --check
    install -d -o root -g "$app" -m 0750 "$install_dir"
    install -d -o root -g root -m 0755 "$install_dir/web" "$install_dir/web/fonts" "$install_dir/web/runners"
    install -d -o root -g "$app" -m 0750 "$install_dir/config" "$data_dir"
    install -o root -g "$app" -m 0640 "$source_dir/collector.py" "$source_dir/discover.py" "$install_dir/"
    install -o root -g "$app" -m 0640 "$source_dir/scripts/provision_runners.py" "$install_dir/"
    local f
    for f in index.html runner.js i18n.js runner.css theme-fonts.css favicon.png peertube-logo.svg; do
        install -o root -g root -m 0644 "$source_dir/web/$f" "$install_dir/web/$f"
    done
    for f in LibreBaskerville LibreCaslonDisplay SourceSans3; do
        install -o root -g root -m 0644 "$source_dir/web/fonts/$f.ttf" "$source_dir/web/fonts/$f-OFL.txt" "$install_dir/web/fonts/"
    done
    install -o root -g root -m 0644 "$source_dir/LICENSE" "$source_dir/LICENSE-ALF.md" "$source_dir/NOTICE.md" "$install_dir/"
}

prm_restrict_install_dir() {
    # The collector traverses the root via its own group. Nginx needs only
    # traversal, not directory listing or access to private configuration.
    chown root:"$app" "$install_dir" &&
    setfacl -b "$install_dir" &&
    setfacl -k "$install_dir" &&
    chmod 0750 "$install_dir" &&
    setfacl -m u:www-data:--x "$install_dir"
}

prm_configure() {
    # Only the privileged lifecycle script discovers runners. Never a web request.
    [[ "$path" =~ ^/[a-zA-Z0-9_-]+(/[a-zA-Z0-9_-]+)*$ ]] || { echo "Use a non-root URL path with letters, digits, underscores or hyphens." >&2; return 1; }
    prm_restrict_install_dir || return 1
    python3 -B "$install_dir/provision_runners.py" "$install_dir" "$data_dir" "$app"
    ynh_config_add --template="collector.service" --destination="/etc/systemd/system/$app@.service"
    ynh_config_add --template="collector.timer" --destination="/etc/systemd/system/$app@.timer"
    systemctl daemon-reload
}

prm_register_logo() {
    local logo_script
    logo_script="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/register_logo.py"
    # tools shell is also used by YunoHost's own permission helper. Avoid
    # nesting a normal CLI action inside the existing lifecycle operation.
    if ! PRM_LOGO_SCRIPT="$logo_script" yunohost tools shell -c \
        'import os, runpy; runpy.run_path(os.environ["PRM_LOGO_SCRIPT"], run_name="__main__")'; then
        printf 'Warning: default logo could not be registered; the monitor remains usable.\n' >&2
    fi
}

prm_start_timers() {
    local id ids
    ids=$(python3 -c 'import json,sys; print("\n".join(r["id"] for r in json.load(open(sys.argv[1]))["runners"]))' "$install_dir/web/runners.json")
    [[ -n "$ids" ]] || return 0
    while read -r id; do
        [[ "$id" =~ ^peertube_remote_runner(__[0-9]{1,10})?$ ]] || return 1
        # First collection can fail (e.g. unavailable journal); timer retries.
        if ! systemctl start "$app@$id.service"; then
            printf 'Initial collection failed for %s; inspect its service journal.\n' "$id" >&2
        fi
        systemctl enable --now "$app@$id.timer"
    done <<< "$ids"
}
