#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
[[ $(uname -sm) == "Linux x86_64" ]]
root="$HOME/.local/share/alma-server"
version=0.4.3127
mkdir -p "$root" "$HOME/.local/bin" "$HOME/.config/systemd/user"
tmp=$(mktemp -d "$root/.install.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
if [[ ! -x "$HOME/.local/bin/hc" ]]; then
  curl -fsSL https://releases.herdr.dev/core/install.sh -o "$tmp/install"
  HC_VERSION=0.1.23 TMPDIR="$tmp" sh "$tmp/install"
fi
if [[ ! -d "$root/$version" ]]; then
  if [[ -n ${ALMA_ARCHIVE:-} ]]; then
    cp "$ALMA_ARCHIVE" "$tmp/package"
  else
    curl -fsSL "https://github.com/yetone/alma-releases/releases/download/v$version/alma-server-$version-linux-x64.tar.gz" -o "$tmp/package"
  fi
  echo "625feb2542b51a2722c74f619a0c4a18e9adf2abee297337d895abae965b6ac7  $tmp/package" | sha256sum -c -
  mkdir "$tmp/unpack"
  tar xzf "$tmp/package" --strip-components=1 -C "$tmp/unpack"
  mv "$tmp/unpack" "$root/$version"
fi
ln -sfnT "$root/$version/bin/alma-server" "$HOME/.local/bin/alma-server"
install -m644 herdr-core.service alma-server.service "$HOME/.config/systemd/user/"
systemctl --user daemon-reload
systemctl --user enable --now herdr-core.service alma-server.service
