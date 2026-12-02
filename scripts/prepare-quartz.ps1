$ErrorActionPreference = 'Stop'
$Root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$Runtime = Join-Path $Root '.quartz-runtime'

$Node = Get-Command node -ErrorAction SilentlyContinue
$NodeVersion = if ($Node) { node --version }
if ($NodeVersion -notlike 'v24.*') {
    $TestedNode = (Get-Content (Join-Path $Root '.node-version') -Raw).Trim()
    throw "Node.js 24 LTS is required (tested with $TestedNode, found $NodeVersion)."
}
$PinFile = Join-Path $Root 'QUARTZ_VERSION'
if (-not (Test-Path $PinFile)) { throw 'Missing QUARTZ_VERSION file' }
$PinnedQuartzVersion = (Get-Content $PinFile -Raw).Trim()
$QuartzVersion = if ($env:QUARTZ_VERSION) { $env:QUARTZ_VERSION } else { $PinnedQuartzVersion }
if ($QuartzVersion -notmatch '^v5\.[0-9]+\.[0-9]+$') {
    throw "Expected an exact Quartz 5 release tag; got $QuartzVersion"
}
$SiteConfigScript = Join-Path $Root 'scripts/site-config.mjs'
node $SiteConfigScript
if ($LASTEXITCODE -ne 0) { throw 'Site configuration validation failed' }
$VersionFile = Join-Path $Runtime '.template-quartz-version'

$NeedsClone = -not (Test-Path (Join-Path $Runtime '.git'))
if (-not $NeedsClone) {
    if (-not (Test-Path $VersionFile)) { $NeedsClone = $true }
    elseif ((Get-Content $VersionFile -Raw).Trim() -ne $QuartzVersion) { $NeedsClone = $true }
}

if ($NeedsClone) {
    if (Test-Path $Runtime) { Remove-Item $Runtime -Recurse -Force }
    git clone --depth 1 --branch $QuartzVersion https://github.com/jackyzha0/quartz.git $Runtime
    if ($LASTEXITCODE -ne 0) { throw 'Quartz clone failed' }
    Set-Content -Path $VersionFile -Value $QuartzVersion -Encoding utf8
}

Copy-Item (Join-Path $Root 'quartz-overrides\*') $Runtime -Recurse -Force

python (Join-Path $Root 'scripts\stage-quartz-content.py')
if ($LASTEXITCODE -ne 0) { throw 'Quartz content staging failed' }

if (-not (Test-Path (Join-Path $Runtime 'node_modules'))) {
    Push-Location $Runtime
    try {
        npm ci
        if ($LASTEXITCODE -ne 0) { throw 'npm ci failed' }
    } finally { Pop-Location }
}

node $SiteConfigScript $Runtime
if ($LASTEXITCODE -ne 0) { throw 'Site configuration preparation failed' }

Push-Location $Runtime
try {
    node quartz/bootstrap-cli.mjs plugin install
    if ($LASTEXITCODE -ne 0) { throw 'Quartz plugin install failed' }
} finally { Pop-Location }

Write-Host "Quartz runtime ready: $Runtime ($QuartzVersion)"
