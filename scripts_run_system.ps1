$ErrorActionPreference = 'Stop'

$ProjectRoot = Split-Path -Parent $PSScriptRoot
if (-not (Test-Path (Join-Path $ProjectRoot '.venv\Scripts\python.exe'))) {
    $ProjectRoot = $PSScriptRoot
}

$PythonExe = Join-Path $ProjectRoot '.venv\Scripts\python.exe'
$ConfigPath = Join-Path $ProjectRoot 'system_config.json'
$LogsDir = Join-Path $ProjectRoot 'logs'
$BackendPidFile = Join-Path $LogsDir 'backend.pid'
$FrontendPidFile = Join-Path $LogsDir 'frontend.pid'
$BackendOutLog = Join-Path $LogsDir 'backend.out.log'
$BackendErrLog = Join-Path $LogsDir 'backend.err.log'
$FrontendOutLog = Join-Path $LogsDir 'frontend.out.log'
$FrontendErrLog = Join-Path $LogsDir 'frontend.err.log'

New-Item -ItemType Directory -Force -Path $LogsDir | Out-Null

$Config = $null
if (Test-Path $ConfigPath) {
    $Config = Get-Content $ConfigPath -Raw | ConvertFrom-Json
}

function Get-ConfigNodeValue {
    param(
        $ConfigObject,
        [string[]]$Keys
    )

    if ($null -eq $Keys -or $Keys.Count -eq 0) {
        return $null
    }

    $value = $ConfigObject
    foreach ($key in $Keys) {
        if ($null -eq $value) {
            return $null
        }
        $property = $value.PSObject.Properties[$key]
        if ($null -eq $property) {
            return $null
        }
        $value = $property.Value
    }
    return $value
}

function Get-SettingValue {
    param(
        [string]$EnvName,
        [string[]]$ConfigKeys,
        $DefaultValue
    )

    $envValue = [System.Environment]::GetEnvironmentVariable($EnvName)
    if (-not [string]::IsNullOrWhiteSpace($envValue)) {
        return $envValue
    }

    $configValue = Get-ConfigNodeValue -ConfigObject $Config -Keys $ConfigKeys
    if ($null -ne $configValue -and "$configValue" -ne '') {
        return $configValue
    }

    return $DefaultValue
}

function Get-RunningProcessId {
    param([string]$PidFile)

    if (-not (Test-Path $PidFile)) {
        return $null
    }

    $pidValue = (Get-Content $PidFile -ErrorAction SilentlyContinue | Select-Object -First 1).Trim()
    if (-not $pidValue) {
        Remove-Item $PidFile -ErrorAction SilentlyContinue
        return $null
    }

    $process = Get-Process -Id ([int]$pidValue) -ErrorAction SilentlyContinue
    if ($null -eq $process) {
        Remove-Item $PidFile -ErrorAction SilentlyContinue
        return $null
    }

    return [int]$pidValue
}

function Start-ManagedProcess {
    param(
        [string]$Name,
        [string]$PidFile,
        [string]$OutLog,
        [string]$ErrLog,
        [string[]]$ArgumentList,
        [hashtable]$Environment = @{}
    )

    $runningPid = Get-RunningProcessId -PidFile $PidFile
    if ($runningPid) {
        Write-Output "$Name is already running (PID: $runningPid)."
        return
    }

    foreach ($entry in $Environment.GetEnumerator()) {
        [System.Environment]::SetEnvironmentVariable($entry.Key, $entry.Value, 'Process')
    }

    $process = Start-Process -FilePath $PythonExe -ArgumentList $ArgumentList -WorkingDirectory $ProjectRoot -RedirectStandardOutput $OutLog -RedirectStandardError $ErrLog -WindowStyle Hidden -PassThru
    Set-Content -Path $PidFile -Value $process.Id -Encoding ascii
    Write-Output "Started $Name (PID: $($process.Id))."
}

$BackendHost = Get-SettingValue -EnvName 'IT_ASSET_BACKEND_HOST' -ConfigKeys @('backend', 'host') -DefaultValue '127.0.0.1'
$BackendPort = [int](Get-SettingValue -EnvName 'IT_ASSET_BACKEND_PORT' -ConfigKeys @('backend', 'port') -DefaultValue 8000)
$FrontendHost = Get-SettingValue -EnvName 'IT_ASSET_FRONTEND_HOST' -ConfigKeys @('frontend', 'host') -DefaultValue '127.0.0.1'
$FrontendPort = [int](Get-SettingValue -EnvName 'IT_ASSET_FRONTEND_PORT' -ConfigKeys @('frontend', 'port') -DefaultValue 8501)
$FrontendHeadless = Get-SettingValue -EnvName 'STREAMLIT_SERVER_HEADLESS' -ConfigKeys @('frontend', 'headless') -DefaultValue 'true'
$FrontendUsageStats = Get-SettingValue -EnvName 'STREAMLIT_BROWSER_GATHER_USAGE_STATS' -ConfigKeys @('frontend', 'gather_usage_stats') -DefaultValue 'false'
$DatabaseUrl = Get-SettingValue -EnvName 'DATABASE_URL' -ConfigKeys @('database', 'url') -DefaultValue 'sqlite:///./data/it_assets.db'
$DefaultAdminUsername = Get-SettingValue -EnvName 'IT_ASSET_ADMIN_USERNAME' -ConfigKeys @('auth', 'default_admin_username') -DefaultValue 'admin'
$DefaultAdminPassword = Get-SettingValue -EnvName 'IT_ASSET_ADMIN_PASSWORD' -ConfigKeys @('auth', 'default_admin_password') -DefaultValue 'admin'
$DefaultAdminDisplayName = Get-SettingValue -EnvName 'IT_ASSET_ADMIN_DISPLAY_NAME' -ConfigKeys @('auth', 'default_admin_display_name') -DefaultValue '系统管理员'
$SessionHours = Get-SettingValue -EnvName 'IT_ASSET_SESSION_HOURS' -ConfigKeys @('auth', 'session_hours') -DefaultValue '168'
$SecretKey = Get-SettingValue -EnvName 'IT_ASSET_SECRET_KEY' -ConfigKeys @('auth', 'secret_key') -DefaultValue 'CHANGE_ME_IN_LOCAL_CONFIG'
$DefaultOperator = Get-SettingValue -EnvName 'IT_ASSET_OPERATOR' -ConfigKeys @('app', 'default_operator') -DefaultValue '管理员'
$SessionFile = Get-SettingValue -EnvName 'IT_ASSET_SESSION_FILE' -ConfigKeys @('app', 'session_file') -DefaultValue 'data/streamlit_session.json'
$ApiBaseUrl = Get-SettingValue -EnvName 'IT_ASSET_API_URL' -ConfigKeys $null -DefaultValue ("http://{0}:{1}/api" -f $BackendHost, $BackendPort)

$sharedEnv = @{
    'DATABASE_URL' = "$DatabaseUrl"
    'IT_ASSET_ADMIN_USERNAME' = "$DefaultAdminUsername"
    'IT_ASSET_ADMIN_PASSWORD' = "$DefaultAdminPassword"
    'IT_ASSET_ADMIN_DISPLAY_NAME' = "$DefaultAdminDisplayName"
    'IT_ASSET_SESSION_HOURS' = "$SessionHours"
    'IT_ASSET_SECRET_KEY' = "$SecretKey"
    'IT_ASSET_OPERATOR' = "$DefaultOperator"
    'IT_ASSET_SESSION_FILE' = "$SessionFile"
    'IT_ASSET_API_URL' = "$ApiBaseUrl"
}

$frontendProcessEnv = @{}
foreach ($entry in $sharedEnv.GetEnumerator()) {
    $frontendProcessEnv[$entry.Key] = $entry.Value
}
$frontendProcessEnv['STREAMLIT_BROWSER_GATHER_USAGE_STATS'] = "$FrontendUsageStats"
$frontendProcessEnv['STREAMLIT_SERVER_HEADLESS'] = "$FrontendHeadless"

Start-ManagedProcess -Name 'backend' -PidFile $BackendPidFile -OutLog $BackendOutLog -ErrLog $BackendErrLog -ArgumentList @('-m', 'uvicorn', 'backend.app.main:app', '--host', $BackendHost, '--port', "$BackendPort") -Environment $sharedEnv
Start-ManagedProcess -Name 'frontend' -PidFile $FrontendPidFile -OutLog $FrontendOutLog -ErrLog $FrontendErrLog -ArgumentList @('-m', 'streamlit', 'run', 'frontend/streamlit_app.py', '--server.address', $FrontendHost, '--server.port', "$FrontendPort") -Environment $frontendProcessEnv

Write-Output ("Backend:  http://{0}:{1}/docs" -f $BackendHost, $BackendPort)
Write-Output ("Frontend: http://{0}:{1}" -f $FrontendHost, $FrontendPort)
