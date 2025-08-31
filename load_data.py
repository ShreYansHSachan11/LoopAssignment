#!/usr/bin/env python3
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal, create_tables
from app.data_loader import load_csv_data_from_folder

def main():
    print("Creating database tables...")
    create_tables()
    
    data_folder = "data"
    if not os.path.exists(data_folder):
        print(f"Error: Data folder '{data_folder}' not found!")
        print("Please ensure the 'data' folder exists with the CSV files:")
        print("- menu_hours.csv")
        print("- store_status.csv") 
        print("- timezones.csv")
        return
    
    print(f"Loading data from folder: {data_folder}")
    db = SessionLocal()
    
    try:
        load_csv_data_from_folder(db, data_folder)
        print("Data loaded successfully!")
        print("You can now run the application with: python main.py")
    except Exception as e:
        print(f"Error loading data: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    main()
