@echo off
setlocal
set "APP_DIR=%~dp0"
set "VENV_PY=%APP_DIR%..\.venv-nss-app\Scripts\python.exe"
if exist "%VENV_PY%" (
  set "PY=%VENV_PY%"
) else (
  set "PY=python"
)
pushd "%APP_DIR%"
"%PY%" -m nss_app %*
set "EXIT_CODE=%ERRORLEVEL%"
popd
exit /b %EXIT_CODE%
