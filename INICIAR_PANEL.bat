@echo off
title MONOPOLIO CERO - Panel de Control
cd /d "%~dp0"
echo ===============================================================
echo     INICIANDO PANEL DE CONTROL — MONOPOLIO CERO
echo ===============================================================
echo.

:: Liberar puerto 7860 si habia una sesion anterior colgada
for /f "tokens=5" %%a in ('netstat -aon ^| findstr :7860 ^| findstr LISTENING') do (
    taskkill /F /PID %%a >nul 2>&1
)

echo  [+] Abriendo panel automaticamente en tu navegador web...
echo  [+] URL: http://127.0.0.1:7860
echo.
python -X utf8 app.py
pause
