param([ValidateSet('field','owner43')]$Scene='field',[switch]$Minimize)
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$mutex=New-Object System.Threading.Mutex($false,'Local\Rail71')
if(!$mutex.WaitOne(0)){throw 'Control session already open'}
try {
$py=(Resolve-Path '../.venv/Scripts/python.exe').Path
try { $null=Invoke-RestMethod http://127.0.0.1:5072/state -TimeoutSec 2 } catch {
 $dash=Start-Process -WindowStyle Hidden -FilePath $py -ArgumentList 'server.py' -PassThru
 $dash.Id | Set-Content server.pid
 Start-Sleep -Seconds 2
 $null=Invoke-RestMethod http://127.0.0.1:5072/state
}
$version=& $py -c "import server;print(server.version)"
$service=Invoke-RestMethod http://127.0.0.1:5072/state
if (!$version -or $service.version -ne $version){throw 'Dashboard configuration mismatch. Close the old 7.2.1 server and relaunch.'}
if ($service.online){throw 'Another simulation is already publishing telemetry'}
$env:Path="$(Resolve-Path '../.venv-cuda/Scripts');$env:Path"
$env:PYTHONHOME=$null
$env:PYTHONPATH=$null
$env:RAIL_SIZE=$null
$env:RAIL_ROI='1'
$env:YOLO_AUTOINSTALL='false'
$env:RAIL_RUN="$Scene-$(Get-Date -Format yyyyMMdd-HHmmss)"
Set-Location sim
New-Item -ItemType Directory -Force -Path '.config/Ultralytics'|Out-Null
New-Item -ItemType Directory -Path "experiments/$env:RAIL_RUN"|Out-Null
$flags=@('--stdout','--stderr','--batch','--mode=fast')
if ($Minimize){$flags+='--minimize'}
Write-Output 'http://127.0.0.1:5072/'
& "$env:WEBOTS_HOME\msys64\mingw64\bin\webots.exe" @flags "worlds/$Scene.wbt" | Tee-Object "experiments/$env:RAIL_RUN/console.log"
} finally {$mutex.ReleaseMutex();$mutex.Dispose()}
