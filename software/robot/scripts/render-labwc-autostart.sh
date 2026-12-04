#!/usr/bin/env bash
# Preserve user/default startup content; replace only our explicitly marked block.
set -euo pipefail
[[ $# == 3 ]] || { echo 'Usage: render-labwc-autostart.sh APP INPUT-OR-DASH OUTPUT' >&2; exit 2; }
app=$1; input=$2; output=$3
[[ $app =~ ^/[a-zA-Z0-9_./-]+$ ]] || { echo 'Unsupported app path.' >&2; exit 2; }
if [[ $input == - ]]; then
  printf '#!/bin/sh\n' > "$output"
else
  awk '
  $0 == "# BEGIN Wooden Robot kiosk" { if (inside || seen++) exit 2; inside=1; next }
  $0 == "# END Wooden Robot kiosk" { if (!inside) exit 2; inside=0; next }
  !inside { print }
  END { if (inside) exit 2 }
  ' "$input" > "$output" || { rm -f -- "$output"; echo 'Malformed or duplicate Wooden Robot block; inspect labwc autostart.' >&2; exit 2; }
fi
cat >> "$output" <<EOF
# BEGIN Wooden Robot kiosk
/bin/bash $app/scripts/start-kiosk-session.sh &
# END Wooden Robot kiosk
EOF
