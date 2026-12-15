# Dairy Traceability · Recreates the TEST database and loads the demo data into it (pruebas/datos_demo.py).
#
#   $env:PGPASSWORD = "postgres password"
#   .\pruebas\recargar_demo.ps1                 20 working days ending yesterday
#   .\pruebas\recargar_demo.ps1 -Jornadas 30
#
# DELETES and reinstalls the trazabilidad_prueba database (or the one in $env:TRAZA_DB_NAME). It never accepts the "trazabilidad" database.
# Starts a temporary backend pointing to that database (port 8001), loads the data with the dates already corrected and shuts it down.
param([int]$Jornadas = 20, [int]$Puerto = 8001)
$ErrorActionPreference = "Stop"
$Raiz = Split-Path $PSScriptRoot -Parent
$Psql = "C:\Program Files\PostgreSQL\18\bin\psql.exe"
$Python = Join-Path $Raiz "backend\venv\Scripts\python.exe"
$Base = if ($env:TRAZA_DB_NAME) { $env:TRAZA_DB_NAME } else { "trazabilidad_prueba" }
if ($Base -eq "trazabilidad") { throw "This script deletes the database: it cannot be used with 'trazabilidad'." }
if (-not $env:PGPASSWORD) { throw "Set the postgres password first:  `$env:PGPASSWORD = '...'" }
if (Get-NetTCPConnection -LocalPort $Puerto -State Listen -ErrorAction SilentlyContinue) {
    throw "A program is already listening on port $Puerto (an earlier test backend?). Close it before reloading."
}
$antes = @{ PGUSER = $env:PGUSER; TRAZA_DB_NAME = $env:TRAZA_DB_NAME; TRAZA_URL = $env:TRAZA_URL; TRAZA_MAX_POR_MINUTO = $env:TRAZA_MAX_POR_MINUTO }
if (-not $env:PGUSER) { $env:PGUSER = "postgres" }
$env:TRAZA_DB_NAME = $Base
$env:TRAZA_URL = "http://127.0.0.1:$Puerto"
$env:TRAZA_MAX_POR_MINUTO = "100000"      # the load sends thousands of requests in a row
$backend = $null
Push-Location $Raiz
try {
    Write-Host "Deleting the '$Base' database..."
    & $Psql -v ON_ERROR_STOP=1 -q -X -d postgres -c "DROP DATABASE IF EXISTS `"$Base`" WITH (FORCE);"
    if ($LASTEXITCODE -ne 0) { throw "The '$Base' database could not be deleted" }
    & (Join-Path $Raiz "database\instalar.ps1") nueva

    Write-Host "Starting the test backend on port $Puerto..."
    $backend = Start-Process -FilePath $Python -ArgumentList "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", "$Puerto" `
        -WorkingDirectory (Join-Path $Raiz "backend") -WindowStyle Hidden -PassThru
    $listo = $false
    foreach ($i in 1..30) {
        try { Invoke-WebRequest -UseBasicParsing -TimeoutSec 2 "$($env:TRAZA_URL)/" | Out-Null; $listo = $true; break } catch { Start-Sleep 1 }
    }
    if (-not $listo) { throw "The test backend did not start" }

    & $Python (Join-Path $Raiz "pruebas\datos_demo.py") $Jornadas
    if ($LASTEXITCODE -ne 0) { throw "The data load ended with an error" }
}
finally {
    if ($backend) { Stop-Process -Id $backend.Id -Force -ErrorAction SilentlyContinue }
    Pop-Location
    foreach ($k in $antes.Keys) { Set-Item "env:$k" -Value $antes[$k] -ErrorAction SilentlyContinue; if (-not $antes[$k]) { Remove-Item "env:$k" -ErrorAction SilentlyContinue } }
}
