@echo off
setlocal EnableExtensions
title Volumetric Water Benefit Accounting - Uninstall
:: ============================================================
:: DESINSTALADOR ("Aplicaciones instaladas" o doble clic).
:: Borra el codigo, Python (mamba) y los accesos directos. Los ajustes,
:: el log y la cache se borran solo si el usuario lo pide. No toca las
:: carpetas de proyecto ni Ollama.
:: ============================================================
set "APP_HOME=%LOCALAPPDATA%\MetaVWBA"
set "UNINSTALL_KEY=HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall\MetaVWBA"

:: corre desde TEMP: este archivo esta dentro de la carpeta que se borra
if /i not "%~1"=="--from-temp" (
    copy /y "%~f0" "%TEMP%\MetaVWBA_uninstall.bat" >nul
    "%TEMP%\MetaVWBA_uninstall.bat" --from-temp
)
cd /d "%TEMP%"

echo ============================================
echo   Volumetric Water Benefit Accounting - Uninstall
echo ============================================
echo.
choice /c YN /m "Uninstall Volumetric Water Benefit Accounting"
if errorlevel 2 goto :END

set "WIPE_DATA=0"
echo.
echo Your settings, log and cache are kept, so a reinstall picks up where you left off.
choice /c YN /m "Delete them too"
if not errorlevel 2 set "WIPE_DATA=1"

echo.
echo Removing shortcuts...
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "foreach ($d in @([Environment]::GetFolderPath('Desktop'), [Environment]::GetFolderPath('Programs'))) {" ^
  "  Remove-Item -LiteralPath (Join-Path $d 'Volumetric Water Benefit Accounting.lnk') -Force -ErrorAction SilentlyContinue }"

echo Removing the application and its Python environment...
rmdir /s /q "%APP_HOME%\app" 2>nul
if exist "%APP_HOME%\app" (
    echo.
    echo ERROR: Volumetric Water Benefit Accounting is open. Close it and run the uninstall again.
    echo.
    pause
    goto :END
)
rmdir /s /q "%APP_HOME%\mamba" 2>nul
del /f /q "%APP_HOME%\micromamba.exe" 2>nul

if "%WIPE_DATA%"=="1" (
    echo Removing settings, log and cache...
    rmdir /s /q "%APP_HOME%" 2>nul
)
reg delete "%UNINSTALL_KEY%" /f >nul 2>&1

echo.
echo Volumetric Water Benefit Accounting was uninstalled.
echo Your project folders were not touched.
echo Ollama is a separate program: remove it from "Installed apps" if you no longer need it.
echo.
pause

:END
endlocal
(goto) 2>nul & del "%~f0"
