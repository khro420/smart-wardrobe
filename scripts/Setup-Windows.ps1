[CmdletBinding()]
param(
  [ValidateSet('CPU','GPU')][string]$Mode='GPU',
  [string]$DataDir='', [string]$PythonExe='',
  [int]$BackendPort=8000,
  [switch]$WithTests,[switch]$DownloadModels,[switch]$PasswordFromStdin,[switch]$SkipSemanticModel,
  [string]$ModelBundle=''
)
$ErrorActionPreference='Stop'
function Assert-FrontendNativeModulesAvailable([string]$FrontendDir) {
  $modules=Join-Path $FrontendDir 'node_modules'
  if(-not (Test-Path -LiteralPath $modules)){return}
  foreach($native in Get-ChildItem -LiteralPath $modules -Filter '*.node' -Recurse -File){
    $held=$null
    # A loaded Windows DLL may still allow an exclusive read handle while
    # refusing replacement. Probe write access without writing any bytes.
    try {$held=[IO.File]::Open($native.FullName,[IO.FileMode]::Open,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)}
    catch {throw "Frontend native dependency is in use or inaccessible: $($native.Name). Stop this checkout's frontend before setup. No dependency, configuration or database installation has started."}
    finally {if($held){$held.Dispose()}}
  }
}
$projectRoot=Split-Path -Parent $PSScriptRoot
# Existing data/configuration is resolved by configure_finalized.py; no source-machine paths.
# Inspect runtimes before creating data or changing configuration.
$node=Get-Command node.exe -ErrorAction Stop
$nodeVersion=(& $node.Source -p 'process.versions.node') | Select-Object -Last 1
if([version]$nodeVersion -lt [version]'20.9.0'){throw 'Install Node.js 24 LTS (tested 24.19.0), or Node >=20.9.0 first.'}
if(-not $PythonExe){$PythonExe=(Get-Command py.exe -ErrorAction Stop).Source;$pythonPrefix=@('-3.12')}else{$pythonPrefix=@()}
& $PythonExe @pythonPrefix -c 'import sys; sys.exit(sys.version_info[:2] != (3,12))'
if($LASTEXITCODE -ne 0){throw 'Python 3.12 is required (tested 3.12.10).'}
Assert-FrontendNativeModulesAvailable (Join-Path $projectRoot 'frontend')
$python=Join-Path $projectRoot 'backend\.venv\Scripts\python.exe'
if(-not (Test-Path -LiteralPath $python)){
  & $PythonExe @pythonPrefix -m venv (Join-Path $projectRoot 'backend\.venv')
  if($LASTEXITCODE -ne 0){throw 'Python virtual environment creation failed.'}
}
$requirements=if($Mode -eq 'GPU'){'requirements-finalized-windows.lock.txt'}else{'requirements-finalized-cpu.lock.txt'}
& $python -m pip --disable-pip-version-check install --no-input -r (Join-Path $projectRoot "backend\$requirements")
if($LASTEXITCODE -ne 0){throw 'Pinned dependency installation failed; configuration and database have not been changed.'}
& $python -m pip check
if($LASTEXITCODE -ne 0){throw 'Dependency consistency failed.'}
if($Mode -eq 'GPU'){
  $resourceArgs=@((Join-Path $projectRoot 'backend\scripts\finalized_resources.py'),'--scope',$(if($DownloadModels){'full'}else{'core'}))
  if($ModelBundle){$resourceArgs+=@('--import-bundle',[IO.Path]::GetFullPath($ModelBundle))}
  elseif($DownloadModels){$resourceArgs+='--download'}
  & $python @resourceArgs
  if($LASTEXITCODE -ne 0){throw 'Required model assets failed verification; no database has been changed. Use -DownloadModels or -ModelBundle.'}
}
if(-not $SkipSemanticModel){
  & $python (Join-Path $projectRoot 'backend\scripts\setup_semantic_nlp.py') --metadata-only
  if($LASTEXITCODE -ne 0){throw 'Pinned NLP assets are unavailable; no database has been changed.'}
}
& npm.cmd --prefix (Join-Path $projectRoot 'frontend') ci --no-audit --no-fund
if($LASTEXITCODE -ne 0){throw 'npm ci failed; no database has been installed.'}
# Apply the exact finalized flags, preserving existing signing keys and unrelated settings.
$configArgs=@((Join-Path $projectRoot 'backend\scripts\configure_finalized.py'),'--mode',$Mode,'--backend-port',"$BackendPort")
if($DataDir){$configArgs+=@('--storage',[IO.Path]::GetFullPath($DataDir))}
& $python @configArgs
if($LASTEXITCODE -ne 0){throw 'Finalized configuration failed.'}
Push-Location (Join-Path $projectRoot 'backend')
try {
  & $python scripts/initialise_finalized.py
  if($LASTEXITCODE -ne 0){throw 'Schema initialization failed; existing records were not reset.'}
} finally {Pop-Location}
Write-Output 'Setup complete. Start with .\scripts\Start-Windows.ps1. New disposable account: demo@smartwardrobe.local / Wardrobe-Local-Demo-2026! Existing installations keep their own credentials.'
