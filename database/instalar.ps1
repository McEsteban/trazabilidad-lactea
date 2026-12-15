# Trazabilidad Láctea · Instalador de la base de datos (Windows / PowerShell). El equivalente para Linux/macOS es instalar.sh.
#
#   .\instalar.ps1 nueva                      Base nueva: crea la base "trazabilidad" y corre TODOS los scripts en el orden correcto.
#   .\instalar.ps1 actualizar 20     Base que ya existe: corre solo los scripts indicados (por su número) y luego el 12.
#
# Antes de correrlo, ajuste $Psql si PostgreSQL no está en esa ruta, y defina la clave de postgres:  $env:PGPASSWORD = "su_clave"
# Opcionales:  $env:TRAZA_APP_CLAVE (clave nueva de traza_app)  ·  $env:TRAZA_BI_CLAVE (clave nueva de traza_bi)
param([Parameter(Position = 0)][string]$Modo = "", [Parameter(Position = 1, ValueFromRemainingArguments = $true)][string[]]$Numeros)
$ErrorActionPreference = "Stop"
$Psql = "C:\Program Files\PostgreSQL\18\bin\psql.exe"
$Base = if ($env:TRAZA_DB_NAME) { $env:TRAZA_DB_NAME } else { "trazabilidad" }
if (-not $env:PGUSER) { $env:PGUSER = "postgres" }
Set-Location $PSScriptRoot
$env:PGCLIENTENCODING = "UTF8"
$env:PGOPTIONS = "-c client_min_messages=warning"   # sin avisos de "no existe, se omite"

function Sql([string]$Db, [string[]]$Args2) {
    & $Psql -v ON_ERROR_STOP=1 -q -X -d $Db @Args2
    if ($LASTEXITCODE -ne 0) { throw "psql terminó con error ($LASTEXITCODE)" }
}
function Correr([string]$Numero) {
    $f = Get-ChildItem -Filter ("{0}_*.sql" -f $Numero) | Select-Object -First 1
    if (-not $f) { throw "No se encontró el script $Numero" }
    Write-Host "  -> $($f.Name)"
    Sql $Base @("-f", $f.Name) | Out-Null
}

switch ($Modo) {
    "nueva" {
        $existe = & $Psql -X -d postgres -Atc "SELECT 1 FROM pg_database WHERE datname='$Base'"
        if ($existe) { throw "La base '$Base' ya existe. Para no perder datos use: .\instalar.ps1 actualizar <números>" }
        Sql "postgres" @("-c", "CREATE DATABASE `"$Base`" ENCODING 'UTF8' TEMPLATE template0;")
        Write-Host "Base '$Base' creada. Corriendo scripts:"
        foreach ($n in "01","02","03","04","05","06","07","08","09","10","11","14","15","16","17","19","20") { Correr $n }
    }
    "actualizar" {
        if (-not $Numeros) { throw "Indique los números de script a correr, por ejemplo: .\instalar.ps1 actualizar 20" }
        foreach ($n in $Numeros) { if ([int]$n -ne 12) { Correr ("{0:D2}" -f [int]$n) } }
    }
    default { Get-Content $PSCommandPath -TotalCount 12; exit 1 }
}
Correr "12"   # seguridad: siempre al final
if ($env:TRAZA_APP_CLAVE) { Sql $Base @("-c", "ALTER ROLE traza_app PASSWORD '$($env:TRAZA_APP_CLAVE -replace "'", "''")'") }
if ($env:TRAZA_BI_CLAVE)  { Sql $Base @("-c", "ALTER ROLE traza_bi PASSWORD '$($env:TRAZA_BI_CLAVE -replace "'", "''")'") }
Write-Host "Listo. Base '$Base' al día."
