#!/usr/bin/env sh
# Installs the agent-config-auditor subagent + scanner into ~/.claude (user scope).
# Works on macOS, Linux, WSL and Git Bash.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
dest_agents="$HOME/.claude/agents"
dest_tools="$HOME/.claude/tools/agent-config-audit"
mkdir -p "$dest_agents" "$dest_tools"
cp "$here/agents/agent-config-auditor.md" "$dest_agents/"
cp "$here/scanner/scan.py" "$dest_tools/"
chmod +x "$dest_tools/scan.py" 2>/dev/null || true

py=""
for c in python3 python; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(sys.version_info < (3, 9))' 2>/dev/null; then py=$c; break; fi
done
command -v git >/dev/null 2>&1 || echo "warning: git not found - history checks will be skipped"
if [ -z "$py" ]; then
  echo "warning: Python 3.9+ not found. Install it (macOS: brew install python, Debian/Ubuntu: apt install python3)."
else
  echo "Scanner: $py -I $dest_tools/scan.py --help"
fi
echo "Installed. Restart Claude Code (or run /agents), then: 'use agent-config-auditor on ~/code'"
