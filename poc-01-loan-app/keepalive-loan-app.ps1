param(
    [int]$GatewayPort = 9100,
    [int]$MinRestartIntervalSeconds = 120,
    [switch]$VerboseLog
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$stateFile = Join-Path $root ".keepalive-laststart.txt"
$backendExecutable = Join-Path $root "backend\venv\Scripts\uvicorn.exe"
$gatewayHealthUrl = "http://127.0.0.1:$GatewayPort/_gateway/health"

$requiredPorts = @(3000, 7001, $GatewayPort)

function Write-Log {
    param([string]$Message)
    if ($VerboseLog) {
        Write-Host "[keepalive] $Message"
    }
}

function Test-PortListening {
    param([int]$Port)
    $conn = Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    return ($null -ne $conn)
}

function Test-GatewayHealthy {
    param([string]$Url)
    try {
        $resp = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 5
        if ($resp.StatusCode -ne 200) {
            return $false
        }
        $json = $resp.Content | ConvertFrom-Json
        return ($json.status -eq "ok")
    }
    catch {
        return $false
    }
}

function Can-RestartNow {
    param([string]$Path, [int]$Cooldown)

    if (-not (Test-Path $Path)) {
        return $true
    }

    try {
        $last = Get-Content -Path $Path -ErrorAction Stop | Select-Object -First 1
        $lastTime = [DateTime]::Parse($last)
        $elapsed = (New-TimeSpan -Start $lastTime -End (Get-Date)).TotalSeconds
        return ($elapsed -ge $Cooldown)
    }
    catch {
        return $true
    }
}

function Mark-RestartNow {
    param([string]$Path)
    (Get-Date).ToString("o") | Set-Content -Path $Path -Encoding ASCII
}

$missingPorts = @()
foreach ($port in $requiredPorts) {
    if (-not (Test-PortListening -Port $port)) {
        $missingPorts += $port
    }
}

$gatewayHealthy = Test-GatewayHealthy -Url $gatewayHealthUrl

if ($missingPorts.Count -eq 0 -and $gatewayHealthy) {
    Write-Log "All required services are healthy."
    exit 0
}

Write-Log "Detected unhealthy state. Missing ports: $($missingPorts -join ', '). Gateway healthy: $gatewayHealthy"

$mutexName = "Global\POC01LoanAppKeepAlive"
$createdNew = $false
$mutex = New-Object System.Threading.Mutex($false, $mutexName, [ref]$createdNew)
$acquired = $mutex.WaitOne(0)

if (-not $acquired) {
    Write-Log "Another keepalive process is already restarting services."
    exit 0
}

try {
    if (-not (Can-RestartNow -Path $stateFile -Cooldown $MinRestartIntervalSeconds)) {
        Write-Log "Restart cooldown active. Skipping restart."
        exit 0
    }

    Write-Log "Starting the authentication backend on port 7001."
    Mark-RestartNow -Path $stateFile
    Start-Process -FilePath $backendExecutable `
        -ArgumentList "app.main:app --host 127.0.0.1 --port 7001" `
        -WorkingDirectory (Join-Path $root "backend") `
        -WindowStyle Hidden
}
finally {
    $mutex.ReleaseMutex() | Out-Null
    $mutex.Dispose()
}

exit 0
