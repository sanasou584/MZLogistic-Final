$ErrorActionPreference = "Stop"

$BackendDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $BackendDir

# Un environnement court evite l'erreur Windows Long Path avec psycopg2.
$VenvPath = Join-Path $env:USERPROFILE ".venvs\mzlogistic"
$PythonExe = Join-Path $VenvPath "Scripts\python.exe"

if (-not (Test-Path $PythonExe)) {
    Write-Host "Creation du venv dans $VenvPath"
    py -3.13 -m venv $VenvPath
}

& $PythonExe -m pip install --upgrade pip setuptools wheel
& $PythonExe -m pip install --no-cache-dir -r requirements.txt

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Le fichier backend\.env a ete cree. Configurez DATABASE_URL et les emails, puis relancez ce script."
    exit 1
}

Write-Host "Verification du pilote PostgreSQL..."
& $PythonExe -c "import psycopg2; print('psycopg2 OK:', psycopg2.__version__)"

Write-Host "Verification de OR-Tools..."
& $PythonExe -c "import ortools; print('OR-Tools OK:', ortools.__version__)"

Write-Host "Demarrage de FastAPI sur http://127.0.0.1:8000"
& $PythonExe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
