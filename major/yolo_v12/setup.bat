@echo off
REM Setup script for RoadVision on Windows

echo.
echo ====================================================================
echo ROADVISION SETUP - Windows Installation
echo ====================================================================
echo.

REM Check Python installation
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8+ from https://www.python.org
    pause
    exit /b 1
)

echo [1/4] Checking Python version...
python --version
echo OK: Python found

echo.
echo [2/4] Installing dependencies...
echo This may take a few minutes...
pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)
echo OK: All dependencies installed

echo.
echo [3/4] Verifying project structure...
if not exist "src\metric_conversion" (
    echo ERROR: Project structure not found
    pause
    exit /b 1
)
echo OK: Project structure verified

echo.
echo [4/4] Verifying configuration...
if not exist "config\camera_params.json" (
    echo ERROR: Configuration files missing
    pause
    exit /b 1
)
echo OK: Configuration files verified

echo.
echo ====================================================================
echo SETUP COMPLETE!
echo ====================================================================
echo.
echo Next steps:
echo.
echo 1. Run Phase 1 (Metric Conversion):
echo    python phase1_metric_conversion.py
echo.
echo 2. Run Phase 2 (Cost Estimation):
echo    python phase2_cost_estimation.py
echo.
echo 3. (Coming soon) Run Phase 3 (RQI Calculation):
echo    python phase3_rqi_calculation.py
echo.
echo 4. (Coming soon) Launch Dashboard:
echo    streamlit run dashboard/app.py
echo.
echo For more information, see README.md
echo.
pause
