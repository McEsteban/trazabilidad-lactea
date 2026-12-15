# Trazabilidad Láctea · Vuelve a crear la base de PRUEBA y le carga los datos de demostración (pruebas/datos_demo.py).
#
#   $env:PGPASSWORD = "clave de postgres"
#   .\pruebas\recargar_demo.ps1                 20 jornadas hábiles que terminan ayer
#   .\pruebas\recargar_demo.ps1 -Jornadas 30
#
# BORRA y reinstala la base trazabilidad_prueba (o la de $env:TRAZA_DB_NAME). Nunca acepta la base "trazabilidad".
# Levanta un backend temporal apuntando a esa base (puerto 8001), carga los datos con las fechas ya corregidas y lo apaga.
param([int]$Jornadas = 20, [int]$Puerto = 8001)
$ErrorActionPreference = "Stop"
$Raiz = Split-Path $PSScriptRoot -Parent
$Psql = "C:\Program Files\PostgreSQL\18\bin\psql.exe"
$Python = Join-Path $Raiz "backend\venv\Scripts\python.exe"
$Base = if ($env:TRAZA_DB_NAME) { $env:TRAZA_DB_NAME } else { "trazabilidad_prueba" }
if ($Base -eq "trazabilidad") { throw "Este script borra la base: no se puede usar con 'trazabilidad'." }
if (-not $env:PGPASSWORD) { throw "Defina primero la clave de postgres:  `$env:PGPASSWORD = '...'" }
if (Get-NetTCPConnection -LocalPort $Puerto -State Listen -ErrorAction SilentlyContinue) {
    throw "Ya hay un programa escuchando en el puerto $Puerto (¿un backend de prueba anterior?). Ciérrelo antes de recargar."
}
$antes = @{ PGUSER = $env:PGUSER; TRAZA_DB_NAME = $env:TRAZA_DB_NAME; TRAZA_URL = $env:TRAZA_URL; TRAZA_MAX_POR_MINUTO = $env:TRAZA_MAX_POR_MINUTO }
if (-not $env:PGUSER) { $env:PGUSER = "postgres" }
$env:TRAZA_DB_NAME = $Base
$env:TRAZA_URL = "http://127.0.0.1:$Puerto"
$env:TRAZA_MAX_POR_MINUTO = "100000"      # la carga manda miles de solicitudes seguidas
$backend = $null
Push-Location $Raiz
try {
    Write-Host "Borrando la base '$Base'..."
    & $Psql -v ON_ERROR_STOP=1 -q -X -d postgres -c "DROP DATABASE IF EXISTS `"$Base`" WITH (FORCE);"
    if ($LASTEXITCODE -ne 0) { throw "No se pudo borrar la base '$Base'" }
    & (Join-Path $Raiz "database\instalar.ps1") nueva

    Write-Host "Levantando el backend de prueba en el puerto $Puerto..."
    $backend = Start-Process -FilePath $Python -ArgumentList "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", "$Puerto" `
        -WorkingDirectory (Join-Path $Raiz "backend") -WindowStyle Hidden -PassThru
    $listo = $false
    foreach ($i in 1..30) {
        try { Invoke-WebRequest -UseBasicParsing -TimeoutSec 2 "$($env:TRAZA_URL)/" | Out-Null; $listo = $true; break } catch { Start-Sleep 1 }
    }
    if (-not $listo) { throw "El backend de prueba no arrancó" }

    & $Python (Join-Path $Raiz "pruebas\datos_demo.py") $Jornadas
    if ($LASTEXITCODE -ne 0) { throw "La carga de datos terminó con error" }
}
finally {
    if ($backend) { Stop-Process -Id $backend.Id -Force -ErrorAction SilentlyContinue }
    Pop-Location
    foreach ($k in $antes.Keys) { Set-Item "env:$k" -Value $antes[$k] -ErrorAction SilentlyContinue; if (-not $antes[$k]) { Remove-Item "env:$k" -ErrorAction SilentlyContinue } }
}
