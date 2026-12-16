param(
    [int]$GatewayPort = 9100,
    [int]$MaxWaitSeconds = 120,
    [switch]$NoBrowser
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$gatewayHealthUrl = "http://127.0.0.1:$GatewayPort/_gateway/health"
$gatewayRootUrl = "http://127.0.0.1:$GatewayPort/"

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

Write-Host "Checking gateway health on port $GatewayPort..." -ForegroundColor Cyan

if (-not (Test-GatewayHealthy -Url $gatewayHealthUrl)) {
    Write-Host "Gateway is not healthy. Starting all services..." -ForegroundColor Yellow
    & "$root\run-all-phases.ps1" -GatewayPort $GatewayPort

    $deadline = (Get-Date).AddSeconds($MaxWaitSeconds)
    while ((Get-Date) -lt $deadline) {
        if (Test-GatewayHealthy -Url $gatewayHealthUrl) {
            break
        }
        [System.Threading.Thread]::Sleep(2000)
    }
}

if (Test-GatewayHealthy -Url $gatewayHealthUrl) {
    Write-Host "Gateway is healthy." -ForegroundColor Green
    if (-not $NoBrowser) {
        Start-Process $gatewayRootUrl
    }
    exit 0
}

Write-Host "Gateway did not become healthy within $MaxWaitSeconds seconds." -ForegroundColor Red
exit 1
