# DirectDine Local Backend Migration & Seed Helper (Windows PowerShell)
$ErrorActionPreference = "Stop"

Write-Host "Running Alembic migrations..." -ForegroundColor Cyan
Push-Location backend
..\backend\.venv\Scripts\alembic.exe upgrade head
Pop-Location

Write-Host "Seeding database..." -ForegroundColor Cyan
.\backend\.venv\Scripts\python.exe -m database.seed.seed

Write-Host "Done! Start backend with: cd backend; .\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000" -ForegroundColor Green
