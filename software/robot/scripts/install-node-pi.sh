#!/usr/bin/env bash
# Official ARM64 Node archive, pinned and SHA-256 checked. No sudo required.
set -euo pipefail
if [[ $(uname -m) != aarch64 || $(getconf LONG_BIT) != 64 ]]; then
  echo 'Use this installer on Raspberry Pi OS 64-bit (aarch64).' >&2
  exit 1
fi
if [[ $EUID == 0 ]]; then
  echo 'Run as your normal Pi desktop user, without sudo.' >&2
  exit 1
fi
for tool in curl tar sha256sum; do
  command -v "$tool" >/dev/null || { echo "Missing $tool; install the prerequisites in PI-SETUP.md." >&2; exit 1; }
done
version=v24.23.0
archive="node-${version}-linux-arm64"
# https://nodejs.org/dist/v24.23.0/SHASUMS256.txt
checksum=2887a787e600588c0bac69748f8544b5627aff1e6957634225e6f59940297d7b
base="$HOME/.local/share/wooden-robot"
install="$base/$archive"
mkdir -p "$base"
if [[ ! -e "$install" ]]; then
  stage=$(mktemp -d "$base/.node-install.XXXXXX")
  trap 'rm -rf -- "$stage"' EXIT
  curl --fail --location --proto '=https' --tlsv1.2 --connect-timeout 15 --max-time 180 --retry 2 \
    "https://nodejs.org/dist/$version/$archive.tar.xz" -o "$stage/$archive.tar.xz"
  (cd "$stage" && printf '%s  %s\n' "$checksum" "$archive.tar.xz" | sha256sum --check --strict -)
  tar -xJf "$stage/$archive.tar.xz" -C "$stage"
  mv "$stage/$archive" "$install"
fi
[[ $("$install/bin/node" --version) == "$version" ]] || { echo "Unexpected Node installation at $install; inspect it before retrying." >&2; exit 1; }
printf 'export PATH=%q:"$PATH"\n' "$install/bin" > "$base/node-env.sh"
printf 'Node %s installed. Activate it in each terminal with:\nsource "$HOME/.local/share/wooden-robot/node-env.sh"\n' "$version"
