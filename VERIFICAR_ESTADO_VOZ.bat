@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================================
echo   MONOPOLIO CERO - DIAGNOSTICO DEL MOTOR DE VOZ
echo ============================================================
echo.
python modules\voice.py
echo.
echo Presione [R] para reiniciar el estado y forzar prueba de ElevenLabs,
echo o cualquier otra tecla para salir.
set /p opt="Opcion: "
if /i "%opt%"=="R" (
    python modules\voice.py --reset
    echo.
    echo Probando sintesis con ElevenLabs...
    python modules\voice.py --test
)
echo.
pause
