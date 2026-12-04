#!/usr/bin/env bash
# Runs only inside wooden-robot-kiosk.service in the logged-in desktop session.
set -euo pipefail
[[ $# == 1 && -x $1 ]] || { echo 'Pass the installed Chromium executable.' >&2; exit 1; }
[[ -n ${DISPLAY:-}${WAYLAND_DISPLAY:-} && -n ${XDG_RUNTIME_DIR:-} ]] || { echo 'Waiting for a graphical desktop session; start through desktop autostart.' >&2; exit 1; }
chromium=$1
exec 9>"$XDG_RUNTIME_DIR/wooden-robot-kiosk.lock"
flock -n 9 || { echo 'Another Wooden Robot kiosk already owns the session lock.' >&2; exit 1; }
# Optional head presentation selector. Absence preserves the existing browser.
face_config="$HOME/.config/wooden-robot/face.json"
if [[ -f $face_config ]]; then
  native_face="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../../native-face" && pwd)/face.py"
  exec /usr/bin/python3 "$native_face" --config "$face_config"
fi
profile="$HOME/.local/share/wooden-robot/chromium-kiosk"
mkdir -p "$profile"
chmod 700 "$profile"
echo 'Waiting for the robot app at /face…'
until curl --fail --silent --max-time 3 http://127.0.0.1:3000/api/state >/dev/null &&
      curl --fail --silent --max-time 3 http://127.0.0.1:3000/face >/dev/null; do
  sleep 2
done
echo 'Starting the Wooden Robot face kiosk.'
# Keep Chromium's normal sandbox and GPU acceleration. A dedicated profile keeps
# this kiosk separate from personal browsing. Basic password storage avoids a
# desktop keyring unlock prompt; do not sign into personal accounts in this profile.
exec "$chromium" --user-data-dir="$profile" --no-first-run --no-default-browser-check \
  --password-store=basic --disable-session-crashed-bubble --kiosk http://127.0.0.1:3000/face
