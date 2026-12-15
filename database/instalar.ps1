﻿# Dairy Traceability · Database installer (Windows / PowerShell). The Linux/macOS equivalent is instalar.sh.
#
#   .\instalar.ps1 nueva                      New database: creates the "trazabilidad" database and runs EVERY script in the right order.
#   .\instalar.ps1 actualizar 20     Existing database: runs only the given scripts (by number) and then 12.
#   ("new" and "update" also work in place of "nueva" and "actualizar".)
#
# Before running it, adjust $Psql if PostgreSQL is not at that path, and set the postgres password:  $env:PGPASSWORD = "your_password"
# Optional:  $env:TRAZA_APP_CLAVE (new traza_app password)  ·  $env:TRAZA_BI_CLAVE (new traza_bi password)
param([Parameter(Position = 0)][string]$Modo = "", [Parameter(Position = 1, ValueFromRemainingArguments = $true)][string[]]$Numeros)
$ErrorActionPreference = "Stop"
$Psql = "C:\Program Files\PostgreSQL\18\bin\psql.exe"
$Base = if ($env:TRAZA_DB_NAME) { $env:TRAZA_DB_NAME } else { "trazabilidad" }
if (-not $env:PGUSER) { $env:PGUSER = "postgres" }
Set-Location $PSScriptRoot
$env:PGCLIENTENCODING = "UTF8"
$env:PGOPTIONS = "-c client_min_messages=warning"   # no "does not exist, skipping" notices

function Sql([string]$Db, [string[]]$Args2) {
    & $Psql -v ON_ERROR_STOP=1 -q -X -d $Db @Args2
    if ($LASTEXITCODE -ne 0) { throw "psql ended with an error ($LASTEXITCODE)" }
}
function Correr([string]$Numero) {
    $f = Get-ChildItem -Filter ("{0}_*.sql" -f $Numero) | Select-Object -First 1
    if (-not $f) { throw "Script $Numero was not found" }
    Write-Host "  -> $($f.Name)"
    Sql $Base @("-f", $f.Name) | Out-Null
}

switch -Regex ($Modo) {
    "^(nueva|new)$" {
        $existe = & $Psql -X -d postgres -Atc "SELECT 1 FROM pg_database WHERE datname='$Base'"
        if ($existe) { throw "The database '$Base' already exists. To avoid losing data use: .\instalar.ps1 actualizar <numbers>" }
        Sql "postgres" @("-c", "CREATE DATABASE `"$Base`" ENCODING 'UTF8' TEMPLATE template0;")
        Write-Host "Database '$Base' created. Running scripts:"
        foreach ($n in "01","02","03","04","05","06","07","08","09","10","11","14","15","16","17","19","20") { Correr $n }
    }
    "^(actualizar|update)$" {
        if (-not $Numeros) { throw "Give the script numbers to run, for example: .\instalar.ps1 actualizar 20" }
        foreach ($n in $Numeros) { if ([int]$n -ne 12) { Correr ("{0:D2}" -f [int]$n) } }
    }
    default { Get-Content $PSCommandPath -TotalCount 13; exit 1 }
}
Correr "12"   # security: always last
if ($env:TRAZA_APP_CLAVE) { Sql $Base @("-c", "ALTER ROLE traza_app PASSWORD '$($env:TRAZA_APP_CLAVE -replace "'", "''")'") }
if ($env:TRAZA_BI_CLAVE)  { Sql $Base @("-c", "ALTER ROLE traza_bi PASSWORD '$($env:TRAZA_BI_CLAVE -replace "'", "''")'") }
Write-Host "Done. Database '$Base' is up to date."
