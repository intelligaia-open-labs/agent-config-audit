# Installs the agent-config-auditor subagent + scanner into ~/.claude (user scope).
$ErrorActionPreference = 'Stop'
$agents = Join-Path $HOME '.claude\agents'
$tools  = Join-Path $HOME '.claude\tools\agent-config-audit'
New-Item -ItemType Directory -Force $agents, $tools | Out-Null
Copy-Item (Join-Path $PSScriptRoot 'agents\agent-config-auditor.md') $agents -Force
Copy-Item (Join-Path $PSScriptRoot 'scanner\scan.py') $tools -Force
Write-Host "Installed. In Claude Code: 'use agent-config-auditor on ~/code'"
