# DirectDine Local PostgreSQL Migration & Seed Helper (Windows PowerShell)
$ErrorActionPreference = "Stop"

Write-Host "Running Alembic migrations against PostgreSQL..." -ForegroundColor Cyan
Push-Location backend
try {
    .\.venv\Scripts\alembic.exe upgrade head
} finally {
    Pop-Location
}

Write-Host "Seeding PostgreSQL database..." -ForegroundColor Cyan
.\backend\.venv\Scripts\python.exe -m database.seed.seed

Write-Host "Done! Start backend with: cd backend; .\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000" -ForegroundColor Green
