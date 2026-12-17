#!/usr/bin/env sh
# Installs agent-config-audit for every AI coding tool on this machine (macOS, Linux, WSL, Git Bash).
# All arguments are passed to install.py (e.g. --tools all, --register-mcp, --list, --uninstall).
set -eu
here=$(cd "$(dirname "$0")" && pwd)
for c in python3 python; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(sys.version_info < (3, 9))' 2>/dev/null; then
    command -v git >/dev/null 2>&1 || echo "warning: git not found - history checks will be skipped"
    exec "$c" -I "$here/install.py" "$@"
  fi
done
echo "Python 3.9+ not found. Install it (macOS: brew install python, Debian/Ubuntu: sudo apt install python3)." >&2
exit 1
