#!/usr/bin/env python3
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import SessionLocal, create_tables
from app.data_loader import load_csv_data_from_folder
import argparse

def main():
    parser = argparse.ArgumentParser(description='Load CSV data into the database')
    parser.add_argument('data_folder', help='Path to the folder containing CSV data files')
    
    args = parser.parse_args()
    
    if not os.path.exists(args.data_folder):
        print(f"Error: Folder {args.data_folder} not found")
        sys.exit(1)
    
    if not os.path.isdir(args.data_folder):
        print(f"Error: {args.data_folder} is not a directory")
        sys.exit(1)
    
    print("Creating database tables...")
    create_tables()
    
    print(f"Loading data from folder: {args.data_folder}")
    db = SessionLocal()
    
    try:
        load_csv_data_from_folder(db, args.data_folder)
        print("Data loaded successfully!")
    except Exception as e:
        print(f"Error loading data: {e}")
        sys.exit(1)
    finally:
        db.close()

if __name__ == "__main__":
    main()
