@echo off
setlocal
chcp 65001 >nul
set "PYTHONUTF8=1"
pushd "%~dp0"
if defined CABIN_PYTHON goto run
py -3 -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>nul
if not errorlevel 1 goto launcher
python -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>nul
if not errorlevel 1 (
    set "CABIN_PYTHON=python"
    goto run
)
for /d %%D in ("%ProgramFiles%\WindowsApps\OpenAI.CodexPrimaryRuntime*") do if exist "%%~fD\dependencies\python\python.exe" set "CABIN_PYTHON=%%~fD\dependencies\python\python.exe"
if exist "%CABIN_PYTHON%" goto run
echo Can Python 3.11+ tren may. Dat CABIN_PYTHON tro den python.exe neu can.
set "code=2"
goto finish
:launcher
py -3 -m cabin_eval.record_cabin %*
goto result
:run
"%CABIN_PYTHON%" -m cabin_eval.record_cabin %*
:result
set "code=%errorlevel%"
:finish
popd
if "%~1"=="" pause
exit /b %code%
