param([string]$Package,[string]$Case)
$ErrorActionPreference="Stop"
$env:PYTHONPATH=""
$env:PATH="$env:SystemRoot\system32;$env:SystemRoot"
$env:QT_QPA_PLATFORM="windows"
$script=Join-Path $PSScriptRoot "$Case.py"
$log=Join-Path $PSScriptRoot "$Case.log"
$exe=Join-Path $Package "python/pythonw.exe"
& runas.exe /trustlevel:0x20000 ('"'+$exe+'" -B "'+$script+'" "'+$log+'"')
if ($LASTEXITCODE) {throw "runas failed"}
