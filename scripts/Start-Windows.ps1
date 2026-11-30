[CmdletBinding()]
param([int]$BackendPort=8000,[int]$FrontendPort=3000,[switch]$Stop,[switch]$BackendOnly)
$ErrorActionPreference='Stop'
$projectRoot=Split-Path -Parent $PSScriptRoot
$runtimeRoot=Join-Path $projectRoot 'storage\launcher'
$recordPath=Join-Path $runtimeRoot 'processes.private.json'
if($Stop){
  $ownedPython=Join-Path $projectRoot 'backend\.venv\Scripts\python.exe'
  $arguments=@((Join-Path $PSScriptRoot 'owned_services.py'),'--root',$projectRoot,'--backend-port',"$BackendPort",'--frontend-port',"$FrontendPort",'--stop')
  if($BackendOnly){$arguments+='--backend-only'}
  & $ownedPython @arguments
  if($LASTEXITCODE -ne 0){throw 'Owned-service cleanup refused or incomplete. No unverified process was stopped.'}
  Write-Output 'Verified requested project services stopped; requested ports are free.';return
}
$requestedPorts=if($BackendOnly){@($BackendPort)}else{@($BackendPort,$FrontendPort)}
foreach($port in $requestedPorts){
  if(Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue){throw "Port $port is occupied. No process was stopped. Use the owning terminal or this script's -Stop option first."}
}
$python=Join-Path $projectRoot 'backend\.venv\Scripts\python.exe'
if(-not (Test-Path -LiteralPath $python)){throw 'Run scripts\Setup-Windows.ps1 first.'}
New-Item -ItemType Directory -Path $runtimeRoot -Force | Out-Null
$parents=@()
$backend=Start-Process -FilePath $python -ArgumentList @('-B','-m','uvicorn','app.main:app','--host','127.0.0.1','--port',"$BackendPort") -WorkingDirectory (Join-Path $projectRoot 'backend') -WindowStyle Hidden -RedirectStandardOutput (Join-Path $runtimeRoot 'backend.stdout.log') -RedirectStandardError (Join-Path $runtimeRoot 'backend.stderr.log') -PassThru
$p=Get-CimInstance Win32_Process -Filter "ProcessId=$($backend.Id)"
$parents+=@{pid=$p.ProcessId;created=$p.CreationDate.ToString('o');command=$p.CommandLine}
@{root=$projectRoot;parents=$parents;backend_port=$BackendPort;frontend_port=$FrontendPort} | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $recordPath
$ready=$false
for($i=0;$i -lt 45;$i++){
  try{$health=Invoke-RestMethod -Uri "http://127.0.0.1:$BackendPort/health" -TimeoutSec 2;if($health.status -eq 'ok'){$ready=$true;break}}catch{}
  if($backend.HasExited){break};Start-Sleep -Seconds 1
}
if(-not $ready){throw "Backend not ready; inspect $runtimeRoot\backend.stderr.log. Use -Stop for owned cleanup."}
if($BackendOnly){
  & $python (Join-Path $PSScriptRoot 'owned_services.py') --root $projectRoot --backend-port $BackendPort --frontend-port $FrontendPort --register
  if($LASTEXITCODE -ne 0){throw 'Backend ready, but ownership registration failed. Inspect the verified listener before cleanup.'}
  Write-Output 'Backend ready and registered. Existing frontend preserved.';return
}
$env:SMART_WARDROBE_BACKEND_URL="http://127.0.0.1:$BackendPort"
$next=Join-Path $projectRoot 'frontend\node_modules\next\dist\bin\next'
$frontend=Start-Process -FilePath (Get-Command node.exe).Source -ArgumentList @(('"'+$next+'"'),'dev','--webpack','--hostname','127.0.0.1','--port',"$FrontendPort") -WorkingDirectory (Join-Path $projectRoot 'frontend') -WindowStyle Hidden -RedirectStandardOutput (Join-Path $runtimeRoot 'frontend.stdout.log') -RedirectStandardError (Join-Path $runtimeRoot 'frontend.stderr.log') -PassThru
$p=Get-CimInstance Win32_Process -Filter "ProcessId=$($frontend.Id)"
$parents+=@{pid=$p.ProcessId;created=$p.CreationDate.ToString('o');command=$p.CommandLine}
@{root=$projectRoot;parents=$parents;backend_port=$BackendPort;frontend_port=$FrontendPort} | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $recordPath
$frontReady=$false
for($i=0;$i -lt 12;$i++){
  if($frontend.HasExited){break}
  try{$page=Invoke-WebRequest -UseBasicParsing -Uri "http://127.0.0.1:$FrontendPort/auth" -TimeoutSec 15;if($page.StatusCode -eq 200){$frontReady=$true;break}}catch{}
  Start-Sleep -Seconds 1
}
if(-not $frontReady){throw "Frontend not ready; inspect $runtimeRoot\frontend.stderr.log. Use -Stop for owned cleanup."}
& $python (Join-Path $PSScriptRoot 'owned_services.py') --root $projectRoot --backend-port $BackendPort --frontend-port $FrontendPort --register
if($LASTEXITCODE -ne 0){throw 'Services ready, but ownership registration failed.'}
Write-Output "Both services ready. Open http://localhost:$FrontendPort (backend 127.0.0.1:$BackendPort). Logs: $runtimeRoot. Stop with .\scripts\Start-Windows.ps1 -Stop."
