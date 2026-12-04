#!/usr/bin/env bash
# XDG autostart entrypoint: desktop session environment belongs in the user manager.
set -euo pipefail
[[ -n ${DISPLAY:-}${WAYLAND_DISPLAY:-} ]] || { echo 'Start from the graphical desktop session.' >&2; exit 1; }
variables=()
for name in DISPLAY WAYLAND_DISPLAY XAUTHORITY XDG_RUNTIME_DIR DBUS_SESSION_BUS_ADDRESS XDG_SESSION_TYPE; do
  [[ -n ${!name:-} ]] && variables+=("$name")
done
systemctl --user import-environment "${variables[@]}"
systemctl --user start wooden-robot-kiosk.service
