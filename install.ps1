# Installs the agent-config-auditor subagent + scanner into ~/.claude (user scope).
# Works with Windows PowerShell 5.1 and PowerShell 7+ on Windows, macOS and Linux.
$ErrorActionPreference = 'Stop'
$home_ = if ($env:HOME) { $env:HOME } else { $env:USERPROFILE }
$agents = Join-Path (Join-Path $home_ '.claude') 'agents'
$tools  = Join-Path (Join-Path (Join-Path $home_ '.claude') 'tools') 'agent-config-audit'
New-Item -ItemType Directory -Force -Path $agents, $tools | Out-Null
Copy-Item (Join-Path (Join-Path $PSScriptRoot 'agents') 'agent-config-auditor.md') $agents -Force
Copy-Item (Join-Path (Join-Path $PSScriptRoot 'scanner') 'scan.py') $tools -Force

$py = $null
$ErrorActionPreference = 'Continue'   # probing may hit the Microsoft Store python3 stub, which writes to stderr
foreach ($c in @('python3', 'python', 'py')) {
  $cmd = Get-Command $c -ErrorAction SilentlyContinue | Select-Object -First 1
  if (-not $cmd -or $cmd.Source -like '*\WindowsApps\*') { continue }   # skip Store alias stubs
  $code = 'import sys; sys.exit(sys.version_info < (3, 9))'
  try {
    if ($c -eq 'py') { & $cmd.Source -3 -c $code 2>$null | Out-Null } else { & $cmd.Source -c $code 2>$null | Out-Null }
  } catch { continue }
  if ($LASTEXITCODE -eq 0) { $py = $c; break }
}
$ErrorActionPreference = 'Stop'
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { Write-Warning 'git not found - history checks will be skipped' }
if ($py) { Write-Host "Scanner: $py -I $(Join-Path $tools 'scan.py') --help" }
else { Write-Warning 'Python 3.9+ not found. Install it from python.org or: winget install Python.Python.3.13' }
Write-Host "Installed. Restart Claude Code (or run /agents), then: 'use agent-config-auditor on ~/code'"
