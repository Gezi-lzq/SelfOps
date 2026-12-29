#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
[[ $(id -un) == debian ]] || { echo 'Run as debian without sudo.' >&2; exit 1; }
home=$HOME/.gradle
mkdir -p "$home/init.d"
for file in gradle.properties init.d/selfops.gradle; do
  target=$home/$file
  source_file=$PWD/gradle/${file##*/}
  if [[ -L $target && $(readlink "$target") == "$source_file" ]]; then
    continue
  fi
  if [[ -e $target || -L $target ]]; then
    echo "Refusing to replace $target" >&2
    exit 1
  fi
done
for file in gradle.properties init.d/selfops.gradle; do
  [[ -L $home/$file ]] || ln -sT "$PWD/gradle/${file##*/}" "$home/$file"
done
