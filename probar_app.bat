@echo off
setlocal EnableExtensions
title VWBA - prueba desde el codigo
:: ============================================================
:: PRUEBAS: abre la app directamente desde esta carpeta de codigo,
:: sin instalar nada. Usa el entorno "meta" de desarrollo; si no existe,
:: el de la app instalada. Deja la consola abierta para ver errores.
:: Uso: doble clic, o desde WSL:  cmd.exe /c probar_app.bat
:: ============================================================
set "PY=%USERPROFILE%\micromamba\envs\meta\python.exe"
if not exist "%PY%" set "PY=%LOCALAPPDATA%\MetaVWBA\mamba\envs\meta\python.exe"
if not exist "%PY%" (
    echo ERROR: no se encontro el entorno "meta".
    echo Crealo con micromamba ^(ver README, "Preparar un PC nuevo"^) o instala la app con install.bat.
    echo.
    pause
    exit /b 1
)

echo Python: %PY%
echo Codigo: %~dp0
echo.
cd /d "%~dp0"
"%PY%" -X utf8 main.py
if errorlevel 1 (
    echo.
    echo La app termino con error ^(codigo %errorlevel%^). Revisa los mensajes de arriba
    echo y %LOCALAPPDATA%\MetaVWBA\app.log
    pause
)
endlocal
