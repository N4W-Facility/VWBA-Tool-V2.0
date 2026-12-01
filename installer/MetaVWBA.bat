@echo off
setlocal EnableExtensions EnableDelayedExpansion
title Volumetric Water Benefit Accounting
:: ============================================================
:: LANZADOR (lo copia install.bat a %LOCALAPPDATA%\MetaVWBA\app).
:: Cada paso solo actua si hace falta:
::   1. micromamba (se descarga)      3. Ollama y el modelo del asistente
::   2. entorno de Python             4. abre la app sin consola
:: El entorno se recrea solo si cambia environment.yml. Si Ollama falla,
:: la app se abre igual: los calculos no lo necesitan.
:: ============================================================
set "APP_HOME=%LOCALAPPDATA%\MetaVWBA"
set "APP_DIR=%~dp0"
cd /d "%APP_HOME%" 2>nul || cd /d "%APP_DIR%"

set "MAMBA_EXE=%APP_HOME%\micromamba.exe"
set "MAMBA_ROOT_PREFIX=%APP_HOME%\mamba"
set "ENV_NAME=meta"
set "ENV_DIR=%MAMBA_ROOT_PREFIX%\envs\%ENV_NAME%"
set "ENV_FILE=%APP_DIR%environment.yml"
set "ENV_STAMP=%ENV_DIR%\.environment.sha256"
set "MAMBA_URL=https://github.com/mamba-org/micromamba-releases/releases/latest/download/micromamba-win-64"
set "OLLAMA_URL=https://ollama.com/download/OllamaSetup.exe"
set "OLLAMA_INSTALLER=%TEMP%\OllamaSetup.exe"
set "OLLAMA_DIR=%LOCALAPPDATA%\Programs\Ollama"
set "OLLAMA_EXE="
set "OLLAMA_API=http://127.0.0.1:11434/api/version"
set "MODEL=qwen3:4b"
if defined VWBA_OLLAMA_MODEL set "MODEL=%VWBA_OLLAMA_MODEL%"

echo ============================================
echo   Volumetric Water Benefit Accounting
echo ============================================
echo.
if not exist "%APP_HOME%" mkdir "%APP_HOME%"

:: ============================================
:: PASO 1: micromamba (exe suelto, sin instalar)
:: ============================================
echo [1/4] Checking micromamba...
if exist "%MAMBA_EXE%" (
    echo      Found: %MAMBA_EXE%
    goto :ENV
)
echo      Downloading micromamba...
curl.exe -L --fail -o "%MAMBA_EXE%" "%MAMBA_URL%"
if not exist "%MAMBA_EXE%" (
    powershell -NoProfile -ExecutionPolicy Bypass -Command "$ProgressPreference='SilentlyContinue'; Invoke-WebRequest -Uri '%MAMBA_URL%' -OutFile '%MAMBA_EXE%'"
)
if not exist "%MAMBA_EXE%" (
    set "ERR=Could not download micromamba. Check your internet connection."
    goto :FAIL
)
echo      micromamba ready.

:: ============================================
:: PASO 2: entorno de Python (se recrea si environment.yml cambia)
:: ============================================
:ENV
echo.
echo [2/4] Checking the Python environment...
set "ENV_HASH="
for /f "usebackq delims=" %%H in (`powershell -NoProfile -Command "(Get-FileHash -Algorithm SHA256 -LiteralPath '%ENV_FILE%').Hash"`) do set "ENV_HASH=%%H"
set "OLD_HASH="
if exist "%ENV_STAMP%" set /p OLD_HASH=<"%ENV_STAMP%"

if exist "%ENV_DIR%\python.exe" (
    if "!ENV_HASH!"=="!OLD_HASH!" (
        echo      Environment up to date.
        goto :OLLAMA
    )
    echo      environment.yml changed - rebuilding the environment...
    "%MAMBA_EXE%" env remove -y -r "%MAMBA_ROOT_PREFIX%" -n %ENV_NAME%
) else (
    echo      Creating the environment - first time only, this can take several minutes...
)
"%MAMBA_EXE%" create -y -r "%MAMBA_ROOT_PREFIX%" -n %ENV_NAME% -f "%ENV_FILE%"
if errorlevel 1 (
    set "ERR=Could not create the Python environment."
    goto :FAIL
)
if not exist "%ENV_DIR%\pythonw.exe" (
    set "ERR=The Python environment was not created correctly."
    goto :FAIL
)
>"%ENV_STAMP%" echo !ENV_HASH!
:: la cache de paquetes ya no hace falta (cerca de 1 GB)
"%MAMBA_EXE%" clean -a -y -r "%MAMBA_ROOT_PREFIX%" >nul 2>&1
echo      Environment ready.

:: ============================================
:: PASO 3: Ollama y el modelo del asistente
:: ============================================
:OLLAMA
echo.
echo [3/4] Checking Ollama...
where ollama >nul 2>&1
if not errorlevel 1 (
    for /f "delims=" %%O in ('where ollama') do if not defined OLLAMA_EXE set "OLLAMA_EXE=%%O"
)
if not defined OLLAMA_EXE if exist "%OLLAMA_DIR%\ollama.exe" set "OLLAMA_EXE=%OLLAMA_DIR%\ollama.exe"
if defined OLLAMA_EXE (
    echo      Found: !OLLAMA_EXE!
    goto :OLLAMA_START
)
echo      Ollama not found. Downloading the installer...
curl.exe -L --fail -o "%OLLAMA_INSTALLER%" "%OLLAMA_URL%"
if not exist "%OLLAMA_INSTALLER%" (
    set "WARN=Could not download Ollama."
    goto :NO_ASSISTANT
)
echo      Installing Ollama silently...
start /wait "" "%OLLAMA_INSTALLER%" /VERYSILENT /NORESTART /SUPPRESSMSGBOXES
del "%OLLAMA_INSTALLER%" 2>nul
if not exist "%OLLAMA_DIR%\ollama.exe" (
    set "WARN=Ollama installation failed."
    goto :NO_ASSISTANT
)
set "OLLAMA_EXE=%OLLAMA_DIR%\ollama.exe"
echo      Ollama installed.

:OLLAMA_START
curl.exe -s -f -o nul "%OLLAMA_API%" >nul 2>&1
if not errorlevel 1 goto :MODEL
echo      Starting the Ollama service...
for %%D in ("!OLLAMA_EXE!") do set "OLLAMA_BIN_DIR=%%~dpD"
if exist "!OLLAMA_BIN_DIR!ollama app.exe" (
    start "" "!OLLAMA_BIN_DIR!ollama app.exe"
) else (
    powershell -NoProfile -Command "Start-Process -FilePath '!OLLAMA_EXE!' -ArgumentList 'serve' -WindowStyle Hidden"
)
set /a TRIES=0
:WAIT_OLLAMA
curl.exe -s -f -o nul "%OLLAMA_API%" >nul 2>&1
if not errorlevel 1 goto :MODEL
set /a TRIES+=1
if !TRIES! geq 60 (
    set "WARN=The Ollama service did not start."
    goto :NO_ASSISTANT
)
timeout /t 1 /nobreak >nul
goto :WAIT_OLLAMA

:MODEL
echo      Ollama service running.
"!OLLAMA_EXE!" list | findstr /i /c:"%MODEL%" >nul
if not errorlevel 1 (
    echo      Model %MODEL% ready.
    goto :RUN_APP
)
echo      Downloading the model %MODEL% - first time only, about 2.5 GB...
"!OLLAMA_EXE!" pull %MODEL%
if errorlevel 1 (
    set "WARN=Could not download the model %MODEL%."
    goto :NO_ASSISTANT
)
echo      Model %MODEL% ready.
goto :RUN_APP

:NO_ASSISTANT
echo.
echo      WARNING: !WARN!
echo      The application opens anyway; only the assistant will be unavailable.
echo      Close the application and open it again to retry.
timeout /t 10 >nul

:: ============================================
:: PASO 4: abrir la app (sin consola)
:: ============================================
:RUN_APP
echo.
echo [4/4] Opening Volumetric Water Benefit Accounting...
start "" /d "%APP_DIR%" "%ENV_DIR%\pythonw.exe" -X utf8 "%APP_DIR%main.py"
endlocal
exit /b 0

:FAIL
echo.
echo ERROR: !ERR!
echo.
pause
endlocal
exit /b 1
