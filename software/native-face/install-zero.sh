#!/usr/bin/env bash
# Run as the normal account on Raspberry Pi OS Lite. Never run on the brain.
set -euo pipefail
fail() { echo "Error: $*" >&2; exit 1; }
[[ $EUID != 0 ]] || fail 'Run as your normal user, without sudo in front of this script.'
[[ -r /proc/device-tree/model ]] || fail 'This installer runs on the real Pi Zero only.'
model=$(tr -d '\0' </proc/device-tree/model)
[[ $model == 'Raspberry Pi Zero 2 '* ]] || fail "Expected a Pi Zero 2; found $model. The Pi 5 must keep its existing services."
[[ $(ps -p 1 -o comm=) == systemd ]] || fail 'systemd is required.'
if systemctl is-active --quiet display-manager.service; then
  fail 'Use Raspberry Pi OS Lite. This installer will not stop an active desktop.'
fi
user=$(id -un)
app=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
config="$app/face.local.json"
unit=/etc/systemd/system/wooden-robot-head.service
[[ $app =~ ^/[a-zA-Z0-9_./-]+$ ]] || fail 'Checkout path must not contain spaces or shell-special characters.'
[[ ! -L $unit && ! -L $config ]] || fail 'Refusing symlinked service or configuration.'
if [[ -e $unit ]] && ! head -n 1 "$unit" | grep -Fxq '# Managed by Wooden Robot Zero setup v1'; then
  fail "Existing $unit is not owned by this installer. Review it before installing."
fi
if [[ -e $config ]]; then
  python3 - "$config" <<'PY'
import json, sys
c=json.load(open(sys.argv[1]))
if c.get('renderer')!='native' or c.get('video_driver')!='kmsdrm' or c.get('brain_url')!='http://robot.local:3000':
    sys.exit('Existing head config differs from the requested native/robot.local setup; preserving it. Review before rerunning.')
PY
fi
sudo -v
sudo apt-get update
sudo env DEBIAN_FRONTEND=noninteractive apt-get install -y python3-pygame avahi-daemon libnss-mdns
python3 - <<'PY'
import pygame
if pygame.get_sdl_version()[0] != 2:
    raise SystemExit('Pygame must use SDL2.')
PY
for group in video render input tty; do
  getent group "$group" >/dev/null || fail "Missing device-access group $group; review the OS image."
done
# SupplementaryGroups in the service grants only this process device access.
stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT
bash "$app/render-zero-service.sh" "$user" "$app" "$config" > "$stage/head.service"
if command -v systemd-analyze >/dev/null; then
  cp "$stage/head.service" "$stage/wooden-robot-head.service"
  systemd-analyze verify "$stage/wooden-robot-head.service"
fi
backup="$HOME/.local/state/wooden-robot/zero-setup/$(date +%Y%m%d-%H%M%S)-$$"
mkdir -p -m 700 "$backup"
[[ ! -f $unit ]] || cp "$unit" "$backup/previous.service"
[[ ! -f $config ]] || cp "$config" "$backup/face.local.json"
hostname > "$backup/hostname"
systemctl get-default > "$backup/default-target"
if [[ ! -e $config ]]; then
  (umask 077; cp "$app/face.json" "$config")
fi
sudo hostnamectl set-hostname robot-head
sudo systemctl enable --now avahi-daemon
sudo install -m 644 "$stage/head.service" "$unit"
sudo systemctl daemon-reload
sudo systemctl enable wooden-robot-head.service
sudo systemctl set-default multi-user.target
sudo systemctl restart wooden-robot-head.service
printf '\nZero setup installed. Hostname: robot-head.local; brain: http://robot.local:3000\n'
printf 'The face retries every 10 seconds if the screen is not attached yet.\n'
printf 'Reboot when ready: sudo reboot\n'
printf 'Check: systemctl status wooden-robot-head.service --no-pager\n'
printf 'Logs: journalctl -u wooden-robot-head.service -n 50 --no-pager\n'
printf 'Saved previous configuration: %s\n' "$backup"
printf 'No Node, Chromium, web app, or core was installed on this head.\n'
