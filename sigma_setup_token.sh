#!/usr/bin/env bash
# Sigma token setup - 🧠 Mahmoud Emad
# Reads the token hidden, sends it only to gh, and never stores or echoes it.
set -euo pipefail

if ! command -v gh >/dev/null 2>&1; then
  echo "gh is not installed" >&2
  exit 1
fi

printf 'Paste GitHub token (hidden): ' >&2
IFS= read -rsp '' TOK
printf '\n' >&2

if [ -z "${TOK}" ]; then
  echo "Empty token" >&2
  exit 1
fi

printf '%s' "${TOK}" | gh auth login --hostname github.com --git-protocol https --with-token
unset TOK
gh auth status
