# Setup script for POC-01 Loan Application Management System
# Run from the poc-01-loan-app\ folder

Write-Host "=== POC-01 Loan Application Management System Setup ===" -ForegroundColor Cyan

# Backend setup
Write-Host "`n1. Setting up Python backend..." -ForegroundColor Yellow
Set-Location backend

if (-not (Test-Path "venv")) {
    python -m venv venv
    Write-Host "  Virtual environment created" -ForegroundColor Green
}

Write-Host "  Activating venv and installing dependencies..."
& "venv\Scripts\python.exe" -m pip install -r requirements.txt --quiet

Write-Host "  Backend dependencies installed!" -ForegroundColor Green
Set-Location ..

# Frontend setup
Write-Host "`n2. Setting up React frontend..." -ForegroundColor Yellow
Set-Location frontend

if (-not (Test-Path "node_modules")) {
    npm install --silent
    Write-Host "  Frontend dependencies installed!" -ForegroundColor Green
} else {
    Write-Host "  node_modules already exists, skipping..." -ForegroundColor Gray
}
Set-Location ..

Write-Host "`n=== Setup Complete! ===" -ForegroundColor Green
Write-Host "`nTo START the application:" -ForegroundColor Cyan
Write-Host "  Terminal 1 (Backend): cd backend ; venv\Scripts\python -m app.main"
Write-Host "  Terminal 2 (Frontend): cd frontend ; npm run dev"
Write-Host "  Terminal 3 (RAG - Phase 2): cd rag ; python ingest.py ; streamlit run chatbot.py"
Write-Host "`nTo RUN Phase 1 tests: cd backend ; venv\Scripts\python -m pytest tests/phase1/ -v"
Write-Host "To RUN Phase 2 tests: cd backend ; venv\Scripts\python -m pytest tests/phase2/ -v"
Write-Host "`nAPI docs: http://localhost:7000/docs"
Write-Host "Frontend: http://localhost:3000"
Write-Host "Chatbot: http://localhost:8501"
