@echo off
echo 🚀 Starting Store Monitoring System on Windows...
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python is not installed or not in PATH!
    echo Please install Python 3.8+ from https://python.org
    pause
    exit /b 1
)

REM Check if data folder exists
if not exist "data" (
    echo ❌ Data folder not found!
    echo Please create a 'data' folder with your CSV files
    pause
    exit /b 1
)

REM Check for CSV files
set csv_count=0
for %%f in (data\*.csv) do set /a csv_count+=1
if %csv_count%==0 (
    echo ❌ No CSV files found in data folder!
    pause
    exit /b 1
)

echo 📁 Found %csv_count% CSV files in data folder
echo.

REM Try to install dependencies
echo 🔧 Installing dependencies...
pip install --upgrade pip
pip install -r requirements.txt --only-binary=all

if errorlevel 1 (
    echo ⚠️  Some packages failed to install, trying individual installation...
    pip install fastapi==0.115.6
    pip install uvicorn==0.32.1
    pip install sqlalchemy==2.0.36
    pip install pandas==2.2.3
    pip install pytz==2024.2
    pip install python-multipart==0.0.20
    pip install psycopg2-binary==2.9.9
    pip install alembic==1.13.1
    pip install python-dotenv==1.0.1
)

echo.
echo 📊 Loading data into database...
python scripts/load_data.py data

if errorlevel 1 (
    echo ❌ Failed to load data!
    pause
    exit /b 1
)

echo.
echo 🎉 Data loaded successfully! Starting the server...
echo 📱 The API will be available at: http://localhost:8000
echo 📊 You can now trigger reports using the API endpoints
echo.
echo Press Ctrl+C to stop the server
echo.

REM Start the server
python main.py

pause
