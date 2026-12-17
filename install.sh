#!/usr/bin/env sh
# Installs the agent-config-auditor subagent + scanner into ~/.claude (user scope).
set -eu
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$HOME/.claude/agents" "$HOME/.claude/tools/agent-config-audit"
cp "$here/agents/agent-config-auditor.md" "$HOME/.claude/agents/"
cp "$here/scanner/scan.py" "$HOME/.claude/tools/agent-config-audit/"
echo "Installed. In Claude Code: 'use agent-config-auditor on ~/code'"
