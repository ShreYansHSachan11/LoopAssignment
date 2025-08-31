import pandas as pd
import zipfile
import io
import os
from sqlalchemy.orm import Session
from .models import Store, BusinessHours, StoreStatus
from datetime import datetime, timezone

def load_csv_data_from_folder(db: Session, data_folder: str):
    csv_files = [f for f in os.listdir(data_folder) if f.endswith('.csv')]
    
    if not csv_files:
        raise ValueError(f"No CSV files found in {data_folder}")
    
    print(f"Found {len(csv_files)} CSV files: {csv_files}")
    
    for csv_file in csv_files:
        file_path = os.path.join(data_folder, csv_file)
        print(f"Processing {csv_file}...")
        
        try:
            df = pd.read_csv(file_path)
            print(f"  - Columns: {list(df.columns)}")
            print(f"  - Rows: {len(df)}")
            
            if 'store_id' in df.columns and 'timestamp_utc' in df.columns:
                print(f"  - Loading store status data...")
                load_store_status_data(db, df)
            elif 'store_id' in df.columns and 'dayOfWeek' in df.columns:
                print(f"  - Loading business hours data...")
                load_business_hours_data(db, df)
            elif 'store_id' in df.columns and 'timezone_str' in df.columns:
                print(f"  - Loading timezone data...")
                load_timezone_data(db, df)
            else:
                print(f"  - Warning: Unknown CSV format, skipping...")
                
        except Exception as e:
            print(f"  - Error processing {csv_file}: {e}")
            continue

def load_csv_data(db: Session, zip_file_path: str):
    with zipfile.ZipFile(zip_file_path, 'r') as zip_ref:
        csv_files = [f for f in zip_ref.namelist() if f.endswith('.csv')]
        
        for csv_file in csv_files:
            with zip_ref.open(csv_file) as file:
                content = file.read().decode('utf-8')
                df = pd.read_csv(io.StringIO(content))
                
                if 'store_id' in df.columns and 'timestamp_utc' in df.columns:
                    load_store_status_data(db, df)
                elif 'store_id' in df.columns and 'dayOfWeek' in df.columns:
                    load_business_hours_data(db, df)
                elif 'store_id' in df.columns and 'timezone_str' in df.columns:
                    load_timezone_data(db, df)

def load_store_status_data(db: Session, df: pd.DataFrame):
    for _, row in df.iterrows():
        store_id = row['store_id']
        timestamp = pd.to_datetime(row['timestamp_utc']).replace(tzinfo=timezone.utc)
        status = row['status']
        
        store = db.query(Store).filter(Store.store_id == store_id).first()
        if not store:
            store = Store(store_id=store_id, timezone_str='America/Chicago')
            db.add(store)
            db.flush()
        
        store_status = StoreStatus(
            store_id=store.store_id,
            timestamp_utc=timestamp,
            status=status
        )
        db.add(store_status)
    
    db.commit()

def load_business_hours_data(db: Session, df: pd.DataFrame):
    for _, row in df.iterrows():
        store_id = row['store_id']
        day_of_week = row['dayOfWeek']
        start_time = row['start_time_local']
        end_time = row['end_time_local']
        
        store = db.query(Store).filter(Store.store_id == store_id).first()
        if not store:
            store = Store(store_id=store_id, timezone_str='America/Chicago')
            db.add(store)
            db.flush()
        
        business_hours = BusinessHours(
            store_id=store.store_id,
            day_of_week=day_of_week,
            start_time_local=start_time,
            end_time_local=end_time
        )
        db.add(business_hours)
    
    db.commit()

def load_timezone_data(db: Session, df: pd.DataFrame):
    for _, row in df.iterrows():
        store_id = row['store_id']
        timezone_str = row['timezone_str']
        
        store = db.query(Store).filter(Store.store_id == store_id).first()
        if store:
            store.timezone_str = timezone_str
        else:
            store = Store(store_id=store_id, timezone_str=timezone_str)
            db.add(store)
    
    db.commit()
