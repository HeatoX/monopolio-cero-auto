@echo off
chcp 65001 >nul
title MONOPOLIO CERO - Motor de Tropicalizacion Forense y Ecosistema 1-a-5
cd /d "%~dp0"

echo ==============================================================================
echo   MONOPOLIO CERO - MOTOR DE TROPICALIZACION FORENSE Y ECOSISTEMA 1-A-5
echo   (Con Escudo Anti-Delirio Wikipedia + Bucle Infinito en Shorts)
echo ==============================================================================
echo.
python -m modules.viral_adapter --list
echo.
set /p OPCION="Ingresa el numero de caso S-Tier (1-12) o pega un link de YouTube extranjero: "
if "%OPCION%"=="" goto :EOF

echo.
set /p PRODUCIR="¿Deseas producir inmediatamente el primer Short viral de este caso? (S/N): "

echo "%OPCION%" | findstr /i "http" >nul
if %errorlevel%==0 (
    if /i "%PRODUCIR%"=="S" (
        python -m modules.viral_adapter --url "%OPCION%" --produce-short
    ) else (
        python -m modules.viral_adapter --url "%OPCION%"
    )
) else (
    if /i "%PRODUCIR%"=="S" (
        python -m modules.viral_adapter --case %OPCION% --produce-short
    ) else (
        python -m modules.viral_adapter --case %OPCION%
    )
)

echo.
pause
