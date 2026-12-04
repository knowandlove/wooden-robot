#!/usr/bin/env bash
# Pure renderer: no sudo or machine changes.
set -euo pipefail
[[ $# == 3 ]] || { echo 'Usage: render-zero-service.sh USER APP CONFIG' >&2; exit 2; }
user=$1 app=$2 config=$3
[[ $user =~ ^[a-z_][a-z0-9_-]*$ && $app =~ ^/[a-zA-Z0-9_./-]+$ && $config =~ ^/[a-zA-Z0-9_./-]+$ ]] || exit 2
cat <<UNIT
# Managed by Wooden Robot Zero setup v1
[Unit]
Description=Wooden Robot native head face
After=network.target systemd-user-sessions.service
Conflicts=getty@tty1.service
StartLimitIntervalSec=0

[Service]
Type=simple
User=$user
SupplementaryGroups=video render input tty
WorkingDirectory=$app
ExecStart=/usr/bin/python3 $app/face.py --config $config
Restart=always
RestartSec=10
PAMName=login
TTYPath=/dev/tty1
StandardInput=tty
StandardOutput=journal
StandardError=journal
TTYReset=yes
TTYVHangup=yes
TTYVTDisallocate=yes
KillMode=control-group
TimeoutStopSec=5
UMask=0077

[Install]
WantedBy=multi-user.target
UNIT
