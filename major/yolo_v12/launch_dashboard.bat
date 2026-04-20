@echo off
REM Dashboard launcher for RoadVision

echo.
echo ====================================================================
echo ROADVISION DASHBOARD LAUNCHER
echo ====================================================================
echo.

echo Checking for Streamlit...
streamlit --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Streamlit is not installed
    echo Installing Streamlit...
    pip install streamlit
)

echo.
echo Launching RoadVision Dashboard...
echo Opening in browser: http://localhost:8501
echo.
echo Press Ctrl+C to stop the dashboard
echo.

streamlit run src/dashboard/app.py
