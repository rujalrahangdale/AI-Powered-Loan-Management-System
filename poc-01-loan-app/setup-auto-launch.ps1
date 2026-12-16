param(
    [string]$TaskName = "POC01-LoanApp-KeepAlive",
    [int]$GatewayPort = 9100
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$keepaliveScript = Join-Path $root "keepalive-loan-app.ps1"
$openCmd = Join-Path $root "open-loan-app.cmd"
$desktopPath = [Environment]::GetFolderPath("Desktop")
$desktopShortcut = Join-Path $desktopPath "Open Loan App.cmd"
$taskRunnerCmd = Join-Path $env:USERPROFILE "loanapp-keepalive.cmd"

if (-not (Test-Path $keepaliveScript)) {
    throw "Missing keepalive script: $keepaliveScript"
}

if (-not (Test-Path $openCmd)) {
    throw "Missing launcher command file: $openCmd"
}

$taskCommand = "powershell -NoProfile -ExecutionPolicy Bypass -File `"$keepaliveScript`" -GatewayPort $GatewayPort"

@(
    "@echo off",
    $taskCommand
) | Set-Content -Path $taskRunnerCmd -Encoding ASCII

$taskArgs = @(
    "/Create",
    "/SC", "MINUTE",
    "/MO", "1",
    "/TN", $TaskName,
    "/TR", $taskRunnerCmd,
    "/F"
)

& schtasks @taskArgs | Out-Null
if ($LASTEXITCODE -ne 0) {
    throw "Failed to create scheduled task '$TaskName'."
}

Copy-Item -Path $openCmd -Destination $desktopShortcut -Force

Write-Host "Setup complete." -ForegroundColor Green
Write-Host "Task Scheduler entry: $TaskName (runs every 1 minute)"
Write-Host "Desktop launcher created: $desktopShortcut"
Write-Host "Use the desktop file to open the app with one click."
