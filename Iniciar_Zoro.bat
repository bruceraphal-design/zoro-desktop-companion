@echo off
setlocal
cd /d "%~dp0"

set "PYTHONW=%~dp0.venv\Scripts\pythonw.exe"
if exist "%PYTHONW%" (
    start "" "%PYTHONW%" "%~dp0robo.py"
    exit /b 0
)

where pythonw.exe >nul 2>nul
if not errorlevel 1 (
    start "" pythonw.exe "%~dp0robo.py"
    exit /b 0
)

echo Python com interface grafica nao foi encontrado.
echo Instale Python 3.10+ ou crie o ambiente .venv deste projeto.
pause
