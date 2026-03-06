@echo off
REM ================================================================
REM DisasterResponse AI  –  Windows Setup Script
REM Run this once to get the project ready from scratch
REM ================================================================

setlocal EnableDelayedExpansion

echo.
echo =====================================================
echo  DisasterResponse AI  ^|  Setup Script
echo =====================================================
echo.

REM ---- Step 1: Check Python ----
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Install Python 3.10+ from https://python.org
    pause
    exit /b 1
)
echo [OK] Python found.

REM ---- Step 2: Create and activate virtual environment ----
if not exist "backend\venv" (
    echo [INFO] Creating virtual environment...
    python -m venv backend\venv
)
echo [OK] Virtual environment ready.

REM ---- Step 3: Install Python dependencies ----
echo [INFO] Installing Python packages (this may take a minute)...
backend\venv\Scripts\pip.exe install -r backend\requirements.txt --quiet
if errorlevel 1 (
    echo [ERROR] pip install failed. Check backend\requirements.txt
    pause
    exit /b 1
)
echo [OK] Python packages installed.

REM ---- Step 4: MySQL setup instructions ----
echo.
echo =====================================================
echo  MySQL Setup (manual step required)
echo =====================================================
echo.
echo Please do the following if you haven't already:
echo.
echo  1. Install MySQL Server from https://dev.mysql.com/downloads/
echo  2. Start MySQL service
echo  3. Open MySQL command line and run:
echo.
echo     ALTER USER 'root'@'localhost' IDENTIFIED BY 'root';
echo     FLUSH PRIVILEGES;
echo.
echo  4. Then run the schema script:
echo.
echo     mysql -u root -proot ^< database\schema.sql
echo.
echo =====================================================
echo.

REM ---- Step 5: Copy .env ----
if not exist "backend\.env" (
    copy "backend\.env.example" "backend\.env" >nul 2>&1
    echo [OK] .env created from example. Edit backend\.env if needed.
) else (
    echo [OK] .env already exists.
)

echo.
echo =====================================================
echo  Setup complete! Start the backend with:
echo.
echo    cd backend
echo    venv\Scripts\activate
echo    uvicorn app.main:app --reload --port 8000
echo.
echo  Then open frontend\index.html in a browser
echo  or use Live Server in VS Code.
echo =====================================================
echo.
pause
