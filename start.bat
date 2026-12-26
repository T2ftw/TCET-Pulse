@echo off
setlocal enabledelayedexpansion
title TCET Pulse - Interactive Launcher
cd /d "%~dp0"

REM ---------------------------------------------------------------------------
REM Auto-detect a working Python 3 interpreter (avoids broken Store alias)
REM ---------------------------------------------------------------------------
set "PY_CMD="
set "PY_ARGS="

where py >nul 2>&1
if not errorlevel 1 (
    py -3 -c "import sys; sys.exit(0)" >nul 2>&1
    if not errorlevel 1 (
        set "PY_CMD=py"
        set "PY_ARGS=-3"
    )
)

if not defined PY_CMD (
    if exist "%LOCALAPPDATA%\Python\bin\python.exe" (
        "%LOCALAPPDATA%\Python\bin\python.exe" -c "import sys; sys.exit(0)" >nul 2>&1
        if not errorlevel 1 set "PY_CMD=%LOCALAPPDATA%\Python\bin\python.exe"
    )
)

if not defined PY_CMD (
    where python >nul 2>&1
    if not errorlevel 1 (
        python -c "import sys; sys.exit(0)" >nul 2>&1
        if not errorlevel 1 set "PY_CMD=python"
    )
)

if not defined PY_CMD (
    echo.
    echo [ERROR] Could not find a working Python 3 installation.
    echo Please install Python 3 from https://www.python.org/downloads/
    echo and check "Add Python to PATH" during installation.
    echo.
    pause
    exit /b 1
)

REM Default URL configuration
set "HOST=127.0.0.1"
set "PORT=5000"
set "BASE_URL=http://%HOST%:%PORT%"

:MENU
cls
echo ============================================================
echo        TCET PULSE - INTELLIGENT CAMPUS BRAIN
echo              Interactive One-Click Launcher
echo ============================================================
echo   Python : %PY_CMD% %PY_ARGS%
echo   Folder : %CD%
echo   URL    : %BASE_URL%
echo ------------------------------------------------------------
echo   [1] Launch full app (opens Dashboard in browser)
echo   [2] Launch ^& jump straight to a specific module
echo   [3] Install / update dependencies (requirements.txt)
echo   [4] Reset SQLite database to fresh demo data
echo   [5] Run quick setup ^& Python environment check
echo   [0] Exit
echo ============================================================
echo.
set "CHOICE="
set /p "CHOICE=Select an option [1-5 or 0]: "

if "%CHOICE%"=="1" (
    set "TARGET_PATH=/"
    goto START_SERVER
)
if "%CHOICE%"=="2" goto MODULE_MENU
if "%CHOICE%"=="3" goto INSTALL_DEPS
if "%CHOICE%"=="4" goto RESET_DB
if "%CHOICE%"=="5" goto CHECK_ENV
if "%CHOICE%"=="0" exit /b 0

echo.
echo Invalid choice. Please enter a number from 0 to 5.
timeout /t 2 >nul
goto MENU

:MODULE_MENU
cls
echo ============================================================
echo   Choose a module to open automatically:
echo ------------------------------------------------------------
echo   [1] Unified Dashboard      (/)
echo   [2] Campus Connect         (/connect)
echo   [3] Campus Navigator       (/navigator)
echo   [4] Smart Grievance        (/grievance)
echo   [5] Campus Intelligence    (/intelligence)
echo   [6] TCET AI Assistant      (/assistant)
echo   [0] Back to main menu
echo ============================================================
echo.
set "MOD_CHOICE="
set /p "MOD_CHOICE=Select module [1-6 or 0]: "

if "%MOD_CHOICE%"=="1" (
    set "TARGET_PATH=/"
    goto START_SERVER
)
if "%MOD_CHOICE%"=="2" (
    set "TARGET_PATH=/connect"
    goto START_SERVER
)
if "%MOD_CHOICE%"=="3" (
    set "TARGET_PATH=/navigator"
    goto START_SERVER
)
if "%MOD_CHOICE%"=="4" (
    set "TARGET_PATH=/grievance"
    goto START_SERVER
)
if "%MOD_CHOICE%"=="5" (
    set "TARGET_PATH=/intelligence"
    goto START_SERVER
)
if "%MOD_CHOICE%"=="6" (
    set "TARGET_PATH=/assistant"
    goto START_SERVER
)
if "%MOD_CHOICE%"=="0" goto MENU

echo Invalid choice.
timeout /t 2 >nul
goto MODULE_MENU

:INSTALL_DEPS
echo.
echo Installing packages from requirements.txt...
echo.
"%PY_CMD%" %PY_ARGS% -m pip install -r requirements.txt
echo.
if errorlevel 1 (
    echo [ERROR] Package installation failed. Check your internet connection.
) else (
    echo [OK] Dependencies are up to date!
)
echo.
pause
goto MENU

:RESET_DB
echo.
if not exist "instance\campus.db" (
    echo No existing database found yet. It will be created automatically when you launch.
    echo.
    pause
    goto MENU
)
echo [WARNING] This will delete instance\campus.db and restore fresh TCET demo data.
set "CONFIRM="
set /p "CONFIRM=Type YES to confirm reset: "
if /i not "%CONFIRM%"=="YES" (
    echo Reset cancelled.
    timeout /t 2 >nul
    goto MENU
)
del /f /q "instance\campus.db"
if errorlevel 1 (
    echo [ERROR] Could not delete instance\campus.db. Stop any running server first.
) else (
    echo [OK] Database deleted. Launching the app will re-seed fresh demo data.
)
echo.
pause
goto MENU

:CHECK_ENV
echo.
echo --- Environment Check ---
"%PY_CMD%" %PY_ARGS% --version
"%PY_CMD%" %PY_ARGS% -c "import flask, werkzeug; print('Flask:', flask.__version__, '| Werkzeug installed: OK')" 2>nul
if errorlevel 1 (
    echo [MISSING] Flask is not installed. Use option [3] from the menu to install it.
)
if exist "app.py" (
    echo [OK] app.py found.
) else (
    echo [ERROR] app.py is missing!
)
if exist "instance\campus.db" (
    echo [OK] Local database exists at instance\campus.db
) else (
    echo [INFO] instance\campus.db will be created automatically on first run.
)
echo.
echo Demo Accounts:
echo   Student : student@tcetpulse.edu / Student@2026
echo   Admin   : admin@tcetpulse.edu   / Admin@2026
echo.
pause
goto MENU

:START_SERVER
REM Ensure Flask is installed before starting
"%PY_CMD%" %PY_ARGS% -c "import flask" >nul 2>&1
if errorlevel 1 (
    echo.
    echo [INFO] Flask is not installed yet.
    set "DO_INSTALL="
    set /p "DO_INSTALL=Install requirements.txt now? (Y/N): "
    if /i "!DO_INSTALL!"=="Y" (
        "%PY_CMD%" %PY_ARGS% -m pip install -r requirements.txt
        if errorlevel 1 (
            echo [ERROR] Failed to install dependencies.
            pause
            goto MENU
        )
    ) else (
        echo Cannot launch without Flask.
        pause
        goto MENU
    )
)

set "OPEN_URL=%BASE_URL%%TARGET_PATH%"
echo.
echo Starting TCET Pulse server at %BASE_URL% ...
echo Browser will open automatically to: %OPEN_URL%
echo.
echo Keep this window open while using the website.
echo Press Ctrl+C anytime to stop the server and return to menu.
echo.

start "" /b cmd /c "timeout /t 2 /nobreak >nul & start %OPEN_URL%"
"%PY_CMD%" %PY_ARGS% app.py

echo.
echo Server stopped.
pause
goto MENU
