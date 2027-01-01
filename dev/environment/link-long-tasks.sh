#!/usr/bin/env bash
set -euo pipefail
src="$(cd -- "$(dirname -- "$0")" && pwd -P)/long-tasks.md"
[[ -s "$src" ]] || exit 1
(($#)) || { echo "Usage: $0 codex|claude|pi|agy [...]" >&2; exit 2; }
targets=()
for agent in "$@"; do
  case "$agent" in
    codex) dst="${CODEX_HOME:-$HOME/.codex}/AGENTS.md" ;;
    claude) dst="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/CLAUDE.md" ;;
    pi) dst="${PI_CODING_AGENT_DIR:-$HOME/.pi/agent}/AGENTS.md" ;;
    agy) dst="$HOME/.gemini/config/AGENTS.md" ;;
    *) echo "Unknown agent: $agent" >&2; exit 2 ;;
  esac
  [[ -d "${dst%/*}" ]] || { echo "Missing agent directory: ${dst%/*}" >&2; exit 1; }
  if [[ -e "$dst" || -L "$dst" ]]; then
    if [[ -L "$dst" && "$dst" -ef "$src" ]]; then continue; fi
    echo "Refusing to overwrite: $dst" >&2
    exit 1
  fi
  targets+=("$dst")
done
for dst in "${targets[@]}"; do
  if [[ -L "$dst" && "$dst" -ef "$src" ]]; then continue; fi
  ln -sT -- "$src" "$dst"
done
