# Installs agent-config-audit for every AI coding tool on this machine.
# Windows PowerShell 5.1 and PowerShell 7+ (Windows, macOS, Linux). Arguments go to install.py.
$ErrorActionPreference = 'Continue'   # probing may hit the Microsoft Store python3 stub, which writes to stderr
$code = 'import sys; sys.exit(sys.version_info < (3, 9))'
foreach ($c in @('python3', 'python', 'py')) {
  $cmd = Get-Command $c -ErrorAction SilentlyContinue | Select-Object -First 1
  if (-not $cmd -or $cmd.Source -like '*\WindowsApps\*') { continue }   # skip Store alias stubs
  try {
    if ($c -eq 'py') { & $cmd.Source -3 -c $code 2>$null | Out-Null } else { & $cmd.Source -c $code 2>$null | Out-Null }
  } catch { continue }
  if ($LASTEXITCODE -eq 0) {
    if (-not (Get-Command git -ErrorAction SilentlyContinue)) { Write-Warning 'git not found - history checks will be skipped' }
    $installer = Join-Path $PSScriptRoot 'install.py'
    if ($c -eq 'py') { & $cmd.Source -3 -I $installer @args } else { & $cmd.Source -I $installer @args }
    exit $LASTEXITCODE
  }
}
Write-Error 'Python 3.9+ not found. Install it from python.org or: winget install Python.Python.3.13'
exit 1
