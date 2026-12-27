#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
[[ $(uname -sm) == "Linux x86_64" ]]
root="$HOME/.local/share/ovis"
version=0.5.19
mkdir -p "$root" "$HOME/.local/bin" "$HOME/.config/systemd/user"
tmp=$(mktemp -d "$root/.install.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
if [[ ! -x "$HOME/.local/bin/hc" ]]; then
  curl -fsSL https://releases.herdr.dev/core/install.sh -o "$tmp/install"
  HC_VERSION=0.1.23 TMPDIR="$tmp" sh "$tmp/install"
fi
for bin in ovis-server ovis-pty-sidecar ovis-dist.tar.gz; do
  asset=$bin-linux-x64
  case $bin in
    ovis-dist.tar.gz) asset=$bin; digest=499a1f2a248dc8af65a122db0595c7f1dc1909b591020da31bf99abe32fdb0e6 ;;
    ovis-server) digest=132af4ef371b89f882fe0612f3454a8994631e335c32a2f680b318af5acd763f ;;
    ovis-pty-sidecar) digest=0da025484b78d421a4353dfa2207c73ce8556f48935b082cb6b505a6e7edbe31 ;;
  esac
  if [[ -n ${OVIS_ASSETS:-} ]]; then
    cp "$OVIS_ASSETS/$bin" "$tmp/$bin"
  else
    curl -fsSL "https://github.com/ovis-sh/ovis/releases/download/v$version/$asset" -o "$tmp/$bin"
  fi
  echo "$digest  $tmp/$bin" | sha256sum -c -
  if [[ $bin == ovis-dist.tar.gz ]]; then
    mkdir -p "$root/$version/dist"
    tar xzf "$tmp/$bin" --no-same-owner -C "$root/$version/dist"
    test -s "$root/$version/dist/index.html"
  else
    install -Dm755 "$tmp/$bin" "$root/$version/$bin"
  fi
done
umask 077
mkdir -p "$HOME/.config/selfops"
key="$HOME/.config/selfops/ovis.env"
if [[ ! -e $key ]]; then
  openssl rand -hex 32 | sed 's/^/OVIS_TOKEN=/' > "$tmp/key"
  install -m600 "$tmp/key" "$key"
fi
[[ $(stat -c %a "$key") == 600 ]]
grep -Eq '^OVIS_TOKEN=[a-f0-9]{64}$' "$key"
install -m644 herdr-core.service ovis.service "$HOME/.config/systemd/user/"
systemctl --user daemon-reload
systemctl --user enable --now herdr-core.service
if [[ ${OVIS_STAGE_ONLY:-0} != 1 ]]; then
  systemctl --user enable --now ovis.service
fi
