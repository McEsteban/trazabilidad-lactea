# ============================================================
# Dairy Traceability · Automatic database backup (Windows / PowerShell)
# Saves a full copy with the date and time, and keeps the last 30 (deletes the oldest).
# Schedule it ONCE with Task Scheduler (see README.md, "Backups" section).
# ============================================================
$PgBin   = "C:\Program Files\PostgreSQL\16\bin"        # adjust if your version is different
$Destino = "C:\Trazabilidad\respaldos"                      # ideally a folder that gets copied to another computer or the cloud
$Base    = "trazabilidad"
$Usuario = "postgres"
$Guardar = 30
$Clave    = ""                                          # postgres user password (so it runs without prompting). Leave it empty if you use pgpass.conf
if ($Clave) { $env:PGPASSWORD = $Clave }

New-Item -ItemType Directory -Force -Path $Destino | Out-Null
$archivo = Join-Path $Destino ("trazabilidad_{0:yyyy-MM-dd_HH-mm}.backup" -f (Get-Date))
& "$PgBin\pg_dump.exe" -U $Usuario -h localhost -F c -f $archivo $Base
if ($LASTEXITCODE -ne 0 -or -not (Test-Path $archivo) -or (Get-Item $archivo).Length -lt 10000) {
    Write-Error "The backup FAILED. Tell the administrator."; exit 1
}
Get-ChildItem $Destino -Filter "trazabilidad_*.backup" | Sort-Object LastWriteTime -Descending | Select-Object -Skip $Guardar | Remove-Item -Force
Write-Output "Backup done: $archivo"
