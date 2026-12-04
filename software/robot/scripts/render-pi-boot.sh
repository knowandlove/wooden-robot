#!/usr/bin/env bash
# Pure configuration renderer; does not install files or touch services.
set -euo pipefail
[[ $# == 6 || $# == 7 ]] || { echo 'Usage: render-pi-boot.sh OUTPUT USER HOME APP NODE CHROMIUM [DATA]' >&2; exit 2; }
output=$1; robot_user=$2; robot_home=$3; app=$4; node=$5; chromium=$6; data_dir=${7:-"$app/data"}
[[ $robot_user =~ ^[a-z_][a-z0-9_-]*$ ]] || { echo 'Unsupported user name.' >&2; exit 2; }
for path in "$robot_home" "$app" "$node" "$chromium" "$data_dir"; do
  [[ $path == /* && $path =~ ^[a-zA-Z0-9_./-]+$ ]] || { echo 'Installation paths must be absolute and contain only letters, digits, /, dot, underscore or hyphen.' >&2; exit 2; }
done
mkdir -p "$output"
cat > "$output/wooden-robot.service" <<EOF
# Managed by Wooden Robot install-pi-boot v1
[Unit]
Description=Wooden Robot app and simulator core
After=network.target
StartLimitIntervalSec=60
StartLimitBurst=10

[Service]
Type=simple
User=$robot_user
WorkingDirectory=$app
Environment=NODE_ENV=production
Environment=PATH=$(dirname "$node"):/usr/local/bin:/usr/bin:/bin
Environment=PORT=3000
Environment=CORE_PORT=4100
Environment=CORE_URL=http://127.0.0.1:4100
Environment=HOST=0.0.0.0
Environment=ROBOT_DATA_DIR=$data_dir
EnvironmentFile=-$robot_home/.config/wooden-robot/environment
ExecStart=$node $app/scripts/run.mjs --production
Restart=on-failure
RestartSec=3
TimeoutStopSec=15
KillMode=control-group
UMask=0077

[Install]
WantedBy=multi-user.target
EOF
cat > "$output/wooden-robot-kiosk.service" <<EOF
# Managed by Wooden Robot install-pi-boot v1
[Unit]
Description=Wooden Robot graphical face kiosk

[Service]
Type=simple
ExecStart=/bin/bash $app/scripts/kiosk-launch.sh $chromium
Restart=always
RestartSec=5
TimeoutStopSec=15
KillMode=control-group
UMask=0077
EOF
cat > "$output/wooden-robot.desktop" <<EOF
# Managed by Wooden Robot install-pi-boot v1
[Desktop Entry]
Type=Application
Name=Wooden Robot face
Comment=Start the robot face after desktop login
Exec=/bin/bash $app/scripts/start-kiosk-session.sh
Terminal=false
X-GNOME-Autostart-enabled=true
EOF
