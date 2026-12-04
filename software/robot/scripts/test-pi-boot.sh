#!/usr/bin/env bash
# Tests pure generated files only; never calls sudo, apt, or starts/stops services.
set -euo pipefail
scripts=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
fixture=$(mktemp -d)
trap 'rm -rf -- "$fixture"' EXIT
for file in "$scripts"/install-pi-boot.sh "$scripts"/render-pi-boot.sh "$scripts"/render-labwc-autostart.sh "$scripts"/kiosk-launch.sh "$scripts"/start-kiosk-session.sh; do bash -n "$file"; done
bash "$scripts/render-pi-boot.sh" "$fixture/first" scoutbot /home/scoutbot /home/scoutbot/wooden-robot/software/robot /usr/bin/node /usr/bin/chromium
grep -Fxq 'User=scoutbot' "$fixture/first/wooden-robot.service"
grep -Fxq 'ExecStart=/usr/bin/node /home/scoutbot/wooden-robot/software/robot/scripts/run.mjs --production' "$fixture/first/wooden-robot.service"
grep -Fxq 'Environment=ROBOT_DATA_DIR=/home/scoutbot/wooden-robot/software/robot/data' "$fixture/first/wooden-robot.service"
grep -Fxq 'KillMode=control-group' "$fixture/first/wooden-robot.service"
! grep -q 'WantedBy=' "$fixture/first/wooden-robot-kiosk.service"
grep -Fxq 'Exec=/bin/bash /home/scoutbot/wooden-robot/software/robot/scripts/start-kiosk-session.sh' "$fixture/first/wooden-robot.desktop"
bash "$scripts/render-pi-boot.sh" "$fixture/second" scoutbot /home/scoutbot /home/scoutbot/wooden-robot/software/robot /home/scoutbot/.local/node/bin/node /usr/bin/chromium /home/scoutbot/robot-data
grep -Fxq 'Environment=ROBOT_DATA_DIR=/home/scoutbot/robot-data' "$fixture/second/wooden-robot.service"
grep -Fxq 'Environment=PATH=/home/scoutbot/.local/node/bin:/usr/local/bin:/usr/bin:/bin' "$fixture/second/wooden-robot.service"
if bash "$scripts/render-pi-boot.sh" "$fixture/bad" scoutbot /home/scoutbot '/home/scoutbot/bad path' /usr/bin/node /usr/bin/chromium 2>/dev/null; then echo 'Unsafe path accepted' >&2; exit 1; fi
printf '#!/bin/sh\n# Existing desktop customization\nlxpanel-pi &\n' > "$fixture/original"
bash "$scripts/render-labwc-autostart.sh" /home/scoutbot/robot "$fixture/original" "$fixture/once"
bash "$scripts/render-labwc-autostart.sh" /home/scoutbot/robot "$fixture/once" "$fixture/twice"
cmp "$fixture/once" "$fixture/twice"
grep -Fxq 'lxpanel-pi &' "$fixture/twice"
[[ $(grep -Fc '# BEGIN Wooden Robot kiosk' "$fixture/twice") == 1 ]]
printf '# BEGIN Wooden Robot kiosk\nunfinished\n' > "$fixture/malformed"
if bash "$scripts/render-labwc-autostart.sh" /home/scoutbot/robot "$fixture/malformed" "$fixture/invalid" 2>/dev/null; then echo 'Malformed block accepted' >&2; exit 1; fi
! grep -Eq -- '--no-sandbox|--disable-gpu|pkill|killall' "$scripts/kiosk-launch.sh" "$scripts/install-pi-boot.sh"
grep -Fq -- '--password-store=basic' "$scripts/kiosk-launch.sh"
grep -Fq 'http://127.0.0.1:3000/face' "$scripts/kiosk-launch.sh"
echo 'PASS: shell syntax, pinned Node/service identity/data, graphical-only kiosk, safe paths, and idempotent labwc preservation.'
