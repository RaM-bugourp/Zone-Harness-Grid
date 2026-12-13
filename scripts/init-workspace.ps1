param(
    [Parameter(Mandatory = $true, Position = 0)]
    [string]$Target,
    [switch]$Force
)

$ErrorActionPreference = "Stop"
$frameworkRoot = Split-Path -Parent $PSScriptRoot
$targetRoot = [System.IO.Path]::GetFullPath($Target)
$workbench = Join-Path $targetRoot ".workbench"

$copies = @(
    @{ Source = "START-HERE.md"; Destination = "START-HERE.md" },
    @{ Source = "POLICY.md"; Destination = "POLICY.md" },
    @{ Source = "WORKSPACE-LAYOUT.md"; Destination = "WORKSPACE-LAYOUT.md" },
    @{ Source = "MODEL-ROUTING.md"; Destination = "MODEL-ROUTING.md" },
    @{ Source = "MEMORY-PROTOCOL.md"; Destination = "MEMORY-PROTOCOL.md" },
    @{ Source = "SECURITY.md"; Destination = "SECURITY.md" },
    @{ Source = "templates/AGENTS.md"; Destination = "AGENTS.md" },
    @{ Source = "templates/PROJECT-PLAN.md"; Destination = "plans/PROJECT-PLAN.md" },
    @{ Source = "templates/TASK-CARD.md"; Destination = "tasks/TASK-CARD.md" },
    @{ Source = "templates/ACCEPTANCE.md"; Destination = "acceptance/ACCEPTANCE.md" },
    @{ Source = "templates/MEMORY.md"; Destination = "memory/MEMORY.md" },
    @{ Source = "templates/LOG.md"; Destination = "memory/LOG.md" },
    @{ Source = "templates/MEMORY-INDEX.md"; Destination = "memory/INDEX.md" },
    @{ Source = "templates/PROJECT-MEMORY.md"; Destination = "memory/projects/PROJECT.md" },
    @{ Source = "templates/RUNTIME-TRUTH.md"; Destination = "runtime/RUNTIME-TRUTH.md" },
    @{ Source = "templates/ENV.example"; Destination = "ENV.example" },
    @{ Source = "templates/GITIGNORE.snippet"; Destination = "GITIGNORE.snippet" }
)

$collisions = @()
$managedPaths = @($workbench)
$managedPaths += @("plans", "tasks", "acceptance", "memory", "memory/projects", "evidence", "runtime") |
    ForEach-Object { Join-Path $workbench $_ }
$managedPaths += $copies | ForEach-Object { Join-Path $workbench $_.Destination }
foreach ($path in $managedPaths) {
    if (Test-Path -LiteralPath $path) {
        $item = Get-Item -LiteralPath $path -Force
        if (($item.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0) {
            [Console]::Error.WriteLine("Refusing to write through a symlink or reparse point: $path")
            exit 1
        }
    }
}
foreach ($item in $copies) {
    $destination = Join-Path $workbench $item.Destination
    if (Test-Path -LiteralPath $destination) { $collisions += $destination }
}
if ($collisions.Count -gt 0 -and -not $Force) {
    [Console]::Error.WriteLine("Refusing to overwrite existing workspace files. Re-run with -Force only after review.")
    foreach ($collision in $collisions) { [Console]::Error.WriteLine("  $collision") }
    exit 1
}

New-Item -ItemType Directory -Force -Path $targetRoot | Out-Null
$directories = @("plans", "tasks", "acceptance", "memory", "memory/projects", "evidence", "runtime")
foreach ($directory in $directories) {
    New-Item -ItemType Directory -Force -Path (Join-Path $workbench $directory) | Out-Null
}
foreach ($item in $copies) {
    $source = Join-Path $frameworkRoot ($item.Source -replace '/', [System.IO.Path]::DirectorySeparatorChar)
    $destination = Join-Path $workbench ($item.Destination -replace '/', [System.IO.Path]::DirectorySeparatorChar)
    Copy-Item -LiteralPath $source -Destination $destination -Force:$Force
}

Write-Output "Initialized portable workspace layer at: $workbench"
exit 0
