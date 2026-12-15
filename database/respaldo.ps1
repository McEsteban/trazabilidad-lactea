# ============================================================
# Trazabilidad Láctea · Respaldo automático de la base de datos (Windows / PowerShell)
# Guarda una copia completa con la fecha y hora, y conserva las últimas 30 (borra las más viejas).
# Se programa UNA vez con el Programador de tareas (ver README.md, sección "Respaldos").
# ============================================================
$PgBin   = "C:\Program Files\PostgreSQL\16\bin"        # ajuste si su versión es otra
$Destino = "C:\Trazabilidad\respaldos"                      # ideal: una carpeta que se copie a otra computadora o a la nube
$Base    = "trazabilidad"
$Usuario = "postgres"
$Guardar = 30
$Clave    = ""                                          # clave del usuario postgres (para que corra sin preguntar). Déjela vacía si usa pgpass.conf
if ($Clave) { $env:PGPASSWORD = $Clave }

New-Item -ItemType Directory -Force -Path $Destino | Out-Null
$archivo = Join-Path $Destino ("trazabilidad_{0:yyyy-MM-dd_HH-mm}.backup" -f (Get-Date))
& "$PgBin\pg_dump.exe" -U $Usuario -h localhost -F c -f $archivo $Base
if ($LASTEXITCODE -ne 0 -or -not (Test-Path $archivo) -or (Get-Item $archivo).Length -lt 10000) {
    Write-Error "El respaldo FALLÓ. Avise al administrador."; exit 1
}
Get-ChildItem $Destino -Filter "trazabilidad_*.backup" | Sort-Object LastWriteTime -Descending | Select-Object -Skip $Guardar | Remove-Item -Force
Write-Output "Respaldo listo: $archivo"
