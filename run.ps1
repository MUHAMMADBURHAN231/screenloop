# ScreenLoop — one-command launcher (Windows)
Write-Host "ScreenLoop — starting backend and frontend..."
Write-Host ""

$root = Split-Path -Parent $MyInvocation.MyCommand.Path

# Backend
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root'; pip install -r backend/requirements.txt -q; python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload"

Start-Sleep -Seconds 3

# Frontend
if (-not (Test-Path "$root/frontend/node_modules")) {
    Write-Host "Installing frontend dependencies..."
    Set-Location "$root/frontend"
    npm install
    Set-Location $root
}

Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root/frontend'; npm run dev"

Write-Host ""
Write-Host "Backend:  http://localhost:8000"
Write-Host "Frontend: http://localhost:3000"
Write-Host ""
Write-Host "Load sample JD + click 'Load 15 sample resumes & screen' to demo."
