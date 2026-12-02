$ErrorActionPreference = 'Stop'
$Root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
& (Join-Path $PSScriptRoot 'prepare-quartz.ps1')
Push-Location (Join-Path $Root '.quartz-runtime')
try { node quartz/bootstrap-cli.mjs build --serve @args; if ($LASTEXITCODE -ne 0) { throw "Quartz exited with code $LASTEXITCODE" } } finally { Pop-Location }
