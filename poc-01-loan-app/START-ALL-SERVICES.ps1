# Comprehensive startup script for Loan Application POC
# This script starts: Backend, Frontend, and Gateway
# Services will run on:
#   - Frontend: http://localhost:5173 (dev mode) or :3000 (prod)
#   - Backend: http://localhost:8001
#   - Gateway: http://localhost:8080 (routes everything together)

Write-Host "Loan Application POC - Full Stack Startup" -ForegroundColor Cyan
Write-Host ""

$loanAppPath = $PSScriptRoot

# Define terminal colors for each service
$backendColor = "Green"
$frontendColor = "Yellow"
$gatewayColor = "Blue"

Write-Host "Starting services..." -ForegroundColor White
Write-Host ""

# 1. Start Backend (FastAPI)
Write-Host "1. Starting Backend (FastAPI) on port 8001..." -ForegroundColor $backendColor
$backendPath = "$loanAppPath\backend"
$backendStartCode = {
    param($path)
    Set-Location $path
    Write-Host "Backend service starting..." -ForegroundColor Green
    & "$path\venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8001
}
$backendJob = Start-Job -ScriptBlock $backendStartCode -ArgumentList $backendPath -Name "Backend"
Start-Sleep -Seconds 3

# 2. Start Frontend (Vite)
Write-Host "2. Starting Frontend (Vite) on port 3000..." -ForegroundColor $frontendColor
$frontendPath = "$loanAppPath\frontend"
$frontendStartCode = {
    param($path)
    Set-Location $path
    Write-Host "Frontend dev server starting..." -ForegroundColor Yellow
    & node .\node_modules\vite\bin\vite.js --host 127.0.0.1 --port 3000
}
$frontendJob = Start-Job -ScriptBlock $frontendStartCode -ArgumentList $frontendPath -Name "Frontend"
Start-Sleep -Seconds 3

# 3. Start Gateway (Express)
Write-Host "3. Starting Gateway (Express) on port 8080..." -ForegroundColor $gatewayColor
$gatewayPath = "$loanAppPath\gateway"
$gatewayStartCode = {
    param($path)
    Set-Location $path
    Write-Host "Gateway service starting..." -ForegroundColor Blue
    $env:GATEWAY_PORT = '8080'
    & node server.js
}
$gatewayJob = Start-Job -ScriptBlock $gatewayStartCode -ArgumentList $gatewayPath -Name "Gateway"

Write-Host ""
Write-Host "All services are starting. Please wait 10-15 seconds..." -ForegroundColor Cyan
Write-Host "FRONTEND: http://localhost:3000" -ForegroundColor Cyan
Write-Host "GATEWAY:  http://localhost:8080/_gateway/health" -ForegroundColor Cyan
Write-Host "BACKEND:  http://localhost:8001/docs" -ForegroundColor Cyan
Write-Host ""

# Wait for jobs and display their output
Write-Host "Service output below:" -ForegroundColor White

# Monitor jobs
while ($backendJob.State -eq "Running" -or $frontendJob.State -eq "Running" -or $gatewayJob.State -eq "Running") {
    Start-Sleep -Milliseconds 500
}

# Cleanup
Write-Host ""
Write-Host "⚠️  A service has stopped. Cleaning up..." -ForegroundColor Yellow
Stop-Job -Job $backendJob -ErrorAction SilentlyContinue
Stop-Job -Job $frontendJob -ErrorAction SilentlyContinue
Stop-Job -Job $gatewayJob -ErrorAction SilentlyContinue
Remove-Job -Job $backendJob -ErrorAction SilentlyContinue
Remove-Job -Job $frontendJob -ErrorAction SilentlyContinue
Remove-Job -Job $gatewayJob -ErrorAction SilentlyContinue

Write-Host "Done. All services stopped." -ForegroundColor Gray
