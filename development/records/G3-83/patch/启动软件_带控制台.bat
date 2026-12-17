@echo off
rem Natural Stone Studio - Windows trial launcher with console and log.
setlocal DisableDelayedExpansion
chcp 65001 >nul
pushd "%~dp0" || exit /b 1
"python\python.exe" -m nss_app %* >> "运行日志.txt" 2>&1
set "result=%errorlevel%"
type "运行日志.txt"
popd
if not "%result%"=="0" pause
exit /b %result%
