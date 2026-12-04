param(
    [string]$PythonExe = "",
    [switch]$RecreateVenv
)

$ErrorActionPreference = "Stop"
$RepositoryRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepositoryRoot

if ($RecreateVenv -and (Test-Path ".venv")) {
    Remove-Item -Recurse -Force ".venv"
}

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    if ($PythonExe) {
        & $PythonExe -m venv .venv
    }
    elseif (Get-Command py -ErrorAction SilentlyContinue) {
        & py -3.12 -m venv .venv
    }
    elseif (Get-Command python -ErrorAction SilentlyContinue) {
        & python -m venv .venv
    }
    else {
        throw "Python 3.12 x64 was not found. Install it before building the standalone app."
    }
}

$VenvPython = (Resolve-Path ".venv\Scripts\python.exe").Path
& $VenvPython -c "import platform, sys; assert sys.version_info[:2] == (3, 12), 'Python 3.12.x is required'; assert platform.architecture()[0] == '64bit', '64-bit Python is required'; print(sys.version); print(platform.architecture()[0])"
& $VenvPython -m pip install --upgrade pip
& $VenvPython -m pip install -r requirements-build.txt
& $VenvPython -m pip install -e .
& .\.venv\Scripts\ruff.exe check src tests run_cdisc.py scripts
& .\.venv\Scripts\ruff.exe format --check src tests run_cdisc.py scripts
& $VenvPython -m compileall -q src tests run_cdisc.py scripts

$PreviousPythonPath = $env:PYTHONPATH
$PreviousQtPlatform = $env:QT_QPA_PLATFORM
$env:PYTHONPATH = (Resolve-Path "src").Path
$env:QT_QPA_PLATFORM = "offscreen"
try {
    & $VenvPython -m unittest discover -s tests -v
}
finally {
    $env:PYTHONPATH = $PreviousPythonPath
    $env:QT_QPA_PLATFORM = $PreviousQtPlatform
}

& .\.venv\Scripts\pyinstaller.exe --noconfirm --clean CdiscRulesChecker.spec
$BundleDirectory = (Resolve-Path "dist\CDISC-Rules-Checker").Path
$Executable = (Resolve-Path "dist\CDISC-Rules-Checker\CDISC-Rules-Checker.exe").Path
$CoreTarget = Join-Path $BundleDirectory "_internal\core"
$CatalogTarget = Join-Path $BundleDirectory "_internal\resources\core-rule-catalog.json"
if (Test-Path $CoreTarget) {
    Remove-Item -Recurse -Force $CoreTarget
}
New-Item -ItemType Directory -Path (Split-Path $CoreTarget) -Force | Out-Null
Copy-Item -Path "vendor\core" -Destination $CoreTarget -Recurse
New-Item -ItemType Directory -Path (Split-Path $CatalogTarget) -Force | Out-Null
Copy-Item -Path "resources\core-rule-catalog.json" -Destination $CatalogTarget -Force

$RulesRevision = (Get-Content "vendor\RULES_REVISION.txt" -Raw).Trim()
& $VenvPython scripts\release_bundle.py write --bundle $BundleDirectory --rules-revision $RulesRevision
& $VenvPython scripts\release_bundle.py verify --manifest (Join-Path $BundleDirectory "release-manifest.json")
$Smoke = Start-Process -FilePath $Executable -ArgumentList "--smoke-test" -Wait -PassThru
if ($Smoke.ExitCode -ne 0) {
    throw "Packaged CDISC-Rules-Checker smoke test failed with exit code $($Smoke.ExitCode)."
}
$Probe = & $Executable --probe-json
if ($LASTEXITCODE -ne 0) {
    throw "Packaged release probe failed with exit code $LASTEXITCODE."
}

$ArchivePath = Join-Path (Resolve-Path "dist").Path "CDISC-Rules-Checker-Windows-x64.zip"
if (Test-Path $ArchivePath) {
    Remove-Item -Force $ArchivePath
}
Compress-Archive -Path $BundleDirectory -DestinationPath $ArchivePath -CompressionLevel Optimal
$ArchiveInfo = Get-Item $ArchivePath
$ArchiveHash = Get-FileHash $ArchivePath -Algorithm SHA256
$ExecutableHash = Get-FileHash $Executable -Algorithm SHA256
$ChecksumPath = Join-Path (Resolve-Path "dist").Path "SHA256SUMS.txt"
Set-Content -Path $ChecksumPath -Value (
    "$($ArchiveHash.Hash.ToLowerInvariant())  $($ArchiveInfo.Name)"
) -Encoding ascii

Write-Host "CDISC-Rules-Checker build complete"
Write-Host "Bundle:     $BundleDirectory"
Write-Host "EXE:        $Executable"
Write-Host "EXE SHA256: $($ExecutableHash.Hash)"
Write-Host "ZIP:        $($ArchiveInfo.FullName)"
Write-Host "ZIP size:   $([math]::Round($ArchiveInfo.Length / 1MB, 2)) MB"
Write-Host "ZIP SHA256: $($ArchiveHash.Hash)"
Write-Host "Checksums:  $ChecksumPath"
