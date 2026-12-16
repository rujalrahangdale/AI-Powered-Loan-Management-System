param(
  [int]$GatewayPort = 8080
)

$root = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "[1/5] Starting backend API on 8001..."
Start-Process powershell -WindowStyle Hidden -ArgumentList "-NoExit", "-Command", "cd '$root\\backend'; .\\venv\\Scripts\\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001"

Write-Host "[2/5] Starting frontend on 3000..."
Start-Process powershell -WindowStyle Hidden -ArgumentList "-NoExit", "-Command", "cd '$root\\frontend'; node .\\node_modules\\vite\\bin\\vite.js --host 127.0.0.1 --port 3000"

Write-Host "[3/5] Starting Phase 2 Streamlit on 8502..."
Start-Process powershell -WindowStyle Hidden -ArgumentList "-NoExit", "-Command", "cd '$root\\rag'; ..\\backend\\venv\\Scripts\\streamlit.exe run chatbot.py --server.address 127.0.0.1 --server.port 8502"

Write-Host "[4/5] Starting Phase 4 Streamlit on 8501..."
Start-Process powershell -WindowStyle Hidden -ArgumentList "-NoExit", "-Command", "cd '$root\\backend'; `$env:PYTHONPATH=(Get-Location).Path; ..\\backend\\venv\\Scripts\\python.exe -m streamlit run mcp_server/streamlit_app.py --server.address 127.0.0.1 --server.port 8501"

Write-Host "[5/5] Starting gateway on $GatewayPort..."
Start-Process powershell -WindowStyle Hidden -ArgumentList "-NoExit", "-Command", "cd '$root\\gateway'; `$env:GATEWAY_PORT='$GatewayPort'; node server.js"

Write-Host ""
Write-Host "All phase services are launching." -ForegroundColor Green
Write-Host "Single URL entry: http://127.0.0.1:$GatewayPort" -ForegroundColor Green
Write-Host "Paths:" -ForegroundColor Cyan
Write-Host "  /       -> Phase 1 frontend"
Write-Host "  /api    -> Backend API"
Write-Host "  /phase2 -> Phase 2 RAG chatbot"
Write-Host "  /phase4 -> Phase 4 MCP chat"
Write-Host "  /phase5 -> Phase 5 underwriting page"
