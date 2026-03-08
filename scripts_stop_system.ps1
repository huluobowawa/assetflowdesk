$ErrorActionPreference = 'SilentlyContinue'

$ProjectRoot = Split-Path -Parent $PSScriptRoot
if (-not (Test-Path (Join-Path $ProjectRoot 'logs'))) {
    $ProjectRoot = $PSScriptRoot
}

$LogsDir = Join-Path $ProjectRoot 'logs'
$PidFiles = @(
    @{ Name = 'backend'; Path = (Join-Path $LogsDir 'backend.pid') },
    @{ Name = 'frontend'; Path = (Join-Path $LogsDir 'frontend.pid') }
)

foreach ($item in $PidFiles) {
    if (-not (Test-Path $item.Path)) {
        Write-Output "$($item.Name) is not running."
        continue
    }

    $pidValue = (Get-Content $item.Path | Select-Object -First 1).Trim()
    if ($pidValue) {
        Stop-Process -Id ([int]$pidValue) -Force -ErrorAction SilentlyContinue
    }
    Remove-Item $item.Path -Force -ErrorAction SilentlyContinue
    Write-Output "Stopped $($item.Name)."
}
