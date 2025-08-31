#!/usr/bin/env python3
import os
import subprocess
import sys
import time
import platform

def run_command(command, description):
    print(f"\n{'='*50}")
    print(f"Running: {description}")
    print(f"Command: {command}")
    print('='*50)
    
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print("✅ Success!")
        if result.stdout:
            print("Output:", result.stdout)
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Error: {e}")
        if e.stderr:
            print("Error output:", e.stderr)
        return False

def install_dependencies():
    print("🔧 Installing dependencies...")
    
    # Try different installation methods for Windows
    if platform.system() == "Windows":
        print("🪟 Windows detected - trying alternative installation methods...")
        
        # Method 1: Try with --only-binary
        if run_command("pip install -r requirements.txt --only-binary=all", "Installing with pre-compiled packages"):
            return True
        
        # Method 2: Try upgrading pip first
        print("📦 Upgrading pip...")
        run_command("python -m pip install --upgrade pip", "Upgrading pip")
        
        # Method 3: Try installing packages individually
        print("📦 Installing packages individually...")
        packages = [
            "fastapi==0.115.6",
            "uvicorn==0.32.1", 
            "sqlalchemy==2.0.36",
            "pandas==2.2.3",
            "pytz==2024.2",
            "python-multipart==0.0.20",
            "psycopg2-binary==2.9.9",
            "alembic==1.13.1",
            "python-dotenv==1.0.1"
        ]
        
        for package in packages:
            if not run_command(f"pip install {package}", f"Installing {package}"):
                print(f"⚠️  Failed to install {package}, continuing...")
        
        return True
    else:
        # For non-Windows systems, use standard installation
        return run_command("pip install -r requirements.txt", "Installing dependencies")

def main():
    print("🚀 Starting Store Monitoring System")
    
    # Check if data folder exists
    data_folder = "data"
    if not os.path.exists(data_folder):
        print(f"❌ Data folder '{data_folder}' not found!")
        print("Please create a 'data' folder and place your CSV files there.")
        print("Expected files:")
        print("  - store_status.csv (store_id, timestamp_utc, status)")
        print("  - business_hours.csv (store_id, dayOfWeek, start_time_local, end_time_local)")
        print("  - timezones.csv (store_id, timezone_str)")
        return False
    
    # Check for CSV files
    csv_files = [f for f in os.listdir(data_folder) if f.endswith('.csv')]
    if not csv_files:
        print(f"❌ No CSV files found in '{data_folder}' folder!")
        return False
    
    print(f"📁 Found {len(csv_files)} CSV files in data folder:")
    for file in csv_files:
        print(f"  - {file}")
    
    # Install dependencies
    if not install_dependencies():
        print("❌ Failed to install dependencies!")
        print("\n💡 Troubleshooting tips:")
        print("1. Try: pip install --upgrade pip")
        print("2. Try: pip install pandas==2.2.3 --only-binary=all")
        print("3. Install Visual Studio Build Tools if needed")
        return False
    
    # Load data into database
    if not run_command(f"python scripts/load_data.py {data_folder}", "Loading data into database"):
        return False
    
    print("\n🎉 Data loaded successfully! Starting the server...")
    print("📱 The API will be available at: http://localhost:8000")
    print("📊 You can now trigger reports using the API endpoints")
    print("\nPress Ctrl+C to stop the server")
    
    # Start the server
    try:
        subprocess.run("python main.py", shell=True, check=True)
    except KeyboardInterrupt:
        print("\n👋 Server stopped by user")
    except Exception as e:
        print(f"\n❌ Error starting server: {e}")
        return False
    
    return True

if __name__ == "__main__":
    success = main()
    if not success:
        sys.exit(1)
