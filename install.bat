@echo off
setlocal EnableExtensions EnableDelayedExpansion
title Volumetric Water Benefit Accounting - Install
:: ============================================================
:: INSTALADOR: copia la app a %LOCALAPPDATA%\MetaVWBA\app, crea los
:: accesos directos (Escritorio + Menu Inicio), la registra en
:: "Aplicaciones instaladas" y la abre. La primera apertura descarga
:: micromamba, crea el entorno de Python, instala Ollama y el modelo.
:: Sin permisos de administrador. Sin actualizaciones automaticas.
:: ============================================================
set "SRC=%~dp0."
set "APP_HOME=%LOCALAPPDATA%\MetaVWBA"
set "APP_DIR=%APP_HOME%\app"
set "LAUNCHER=%APP_DIR%\MetaVWBA.bat"
set "ICON=%APP_DIR%\icon.ico"
set "UNINSTALL_KEY=HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall\MetaVWBA"

echo ============================================
echo   Volumetric Water Benefit Accounting - Install
echo ============================================
echo.

if not exist "%SRC%\main.py" goto :NOT_EXTRACTED
if not exist "%SRC%\installer\MetaVWBA.bat" goto :NOT_EXTRACTED

echo [1/4] Copying the application...
if not exist "%APP_HOME%" mkdir "%APP_HOME%"
:: Solo lo necesario para ejecutar: sin pruebas, documentacion ni git
robocopy "%SRC%" "%APP_DIR%" /MIR /NFL /NDL /NJH /NJS /NP ^
  /XD .git .claude build dist tests docs installer __pycache__ ^
  /XF *.pyc install.bat probar_app.bat meta.spec requirements.txt CLAUDE.md .gitignore .gitattributes >nul
if errorlevel 8 goto :COPY_FAILED
robocopy "%SRC%\installer" "%APP_DIR%" MetaVWBA.bat uninstall.bat icon.ico /NFL /NDL /NJH /NJS /NP >nul
if errorlevel 8 goto :COPY_FAILED
echo      Installed in %APP_DIR%

echo [2/4] Creating shortcuts...
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$s = New-Object -ComObject WScript.Shell;" ^
  "$dirs = @([Environment]::GetFolderPath('Desktop'), [Environment]::GetFolderPath('Programs'));" ^
  "foreach ($d in $dirs) { $l = $s.CreateShortcut((Join-Path $d 'Volumetric Water Benefit Accounting.lnk'));" ^
  "  $l.TargetPath = $env:LAUNCHER; $l.WorkingDirectory = $env:APP_HOME; $l.IconLocation = $env:ICON;" ^
  "  $l.Description = 'Volumetric Water Benefit Accounting and TNC freshwater metrics'; $l.Save() }"
if errorlevel 1 (
    echo      WARNING: could not create the shortcuts. You can open the app with %LAUNCHER%
) else (
    echo      Desktop and Start menu: "Volumetric Water Benefit Accounting"
)

echo [3/4] Registering in "Installed apps"...
reg add "%UNINSTALL_KEY%" /v DisplayName /d "Volumetric Water Benefit Accounting" /f >nul
reg add "%UNINSTALL_KEY%" /v Publisher /d "N4W Facility - The Nature Conservancy" /f >nul
reg add "%UNINSTALL_KEY%" /v DisplayIcon /d "%ICON%" /f >nul
reg add "%UNINSTALL_KEY%" /v InstallLocation /d "%APP_HOME%" /f >nul
reg add "%UNINSTALL_KEY%" /v UninstallString /d "\"%APP_DIR%\uninstall.bat\"" /f >nul
reg add "%UNINSTALL_KEY%" /v NoModify /t REG_DWORD /d 1 /f >nul
reg add "%UNINSTALL_KEY%" /v NoRepair /t REG_DWORD /d 1 /f >nul
echo      Done.

echo [4/4] Opening the application...
echo      The first time it downloads Python, Ollama and the assistant model (about 4 GB).
echo.
echo Installation complete. You can delete the downloaded folder.
echo From now on open the app from the Desktop or the Start menu: "Volumetric Water Benefit Accounting".
echo.
call "%LAUNCHER%"
endlocal
exit /b 0

:NOT_EXTRACTED
echo ERROR: the application files were not found next to install.bat.
echo Extract the whole ZIP first ^(right click ^> Extract All^), then run install.bat from the extracted folder.
echo.
pause
exit /b 1

:COPY_FAILED
echo ERROR: could not copy the files. If the application is open, close it and run install.bat again.
echo.
pause
exit /b 1
