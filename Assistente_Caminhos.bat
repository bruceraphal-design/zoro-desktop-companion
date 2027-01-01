@echo off
setlocal
cd /d "%~dp0"

if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" organizador.py diagnosticar-caminhos %*
) else (
    py -3.12 -c "import sys" >nul 2>nul
    if not errorlevel 1 (
        py -3.12 organizador.py diagnosticar-caminhos %*
    ) else (
        python organizador.py diagnosticar-caminhos %*
    )
)

echo.
echo Diagnostico encerrado. Nenhum arquivo foi alterado.
pause
