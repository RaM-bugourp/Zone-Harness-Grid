param(
    [Parameter(Mandatory = $true, Position = 0)]
    [string]$Target,
    [ValidateSet("native", "adapter", "minimal")]
    [string]$Mode = "native"
)

$ErrorActionPreference = "Stop"
$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) { $python = Get-Command py -ErrorAction SilentlyContinue }
if (-not $python) { throw "Python 3 is required." }

$arguments = @("-I", (Join-Path $PSScriptRoot "workspace.py"), "init", $Target, "--mode", $Mode)
& $python.Source @arguments
exit $LASTEXITCODE
