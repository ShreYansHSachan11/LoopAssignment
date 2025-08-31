import pandas as pd
import pytz
from datetime import datetime, timedelta, time, timezone
from typing import List, Dict, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import func
from .models import Store, BusinessHours, StoreStatus
import io

class UptimeCalculator:
    def __init__(self, db: Session):
        self.db = db
        
    def _parse_time(self, time_str: str) -> int:
        hours, minutes = map(int, time_str.split(':'))
        return hours * 60 + minutes
    
    def _is_within_business_hours(self, utc_time: datetime, store: Store, business_hours: List[BusinessHours]) -> bool:
        if not business_hours:
            return True
            
        store_tz = pytz.timezone(store.timezone_str or "America/Chicago")
        local_time = utc_time.astimezone(store_tz)
        day_of_week = local_time.weekday()
        
        for hours in business_hours:
            if hours.day_of_week == day_of_week:
                start_minutes = self._parse_time(hours.start_time_local)
                end_minutes = self._parse_time(hours.end_time_local)
                current_minutes = local_time.hour * 60 + local_time.minute
                
                # Handle overnight business hours (e.g., 22:00 to 06:00)
                if end_minutes < start_minutes:
                    if current_minutes >= start_minutes or current_minutes <= end_minutes:
                        return True
                else:
                    if start_minutes <= current_minutes <= end_minutes:
                        return True
        return False
    
    def _calculate_uptime_for_interval(self, store: Store, start_time: datetime, end_time: datetime):
        # 1) Business hours for this store
        business_hours = (
            self.db.query(BusinessHours)
            .filter(BusinessHours.store_id == store.store_id)
            .all()
        )

        store_tz = pytz.timezone(store.timezone_str or "America/Chicago")

        # Build business-hour intervals in UTC between [start_time, end_time)
        if not business_hours:
            # 24x7
            bh_intervals = [(start_time, end_time)]
        else:
            bh_intervals = []
            # walk day by day in the store's local time
            local_start_date = start_time.astimezone(store_tz).date()
            local_end_date = end_time.astimezone(store_tz).date()
            day = local_start_date
            while day <= local_end_date:
                weekday = day.weekday()  # 0=Mon
                for bh in business_hours:
                    if bh.day_of_week != weekday:
                        continue
                    # parse local start/end
                    # support "HH:MM" or "HH:MM:SS"
                    def _parse_local(tstr: str) -> time:
                        parts = [int(p) for p in tstr.split(":")]
                        return time(*parts) if len(parts) == 3 else time(parts[0], parts[1], 0)

                    local_s = store_tz.localize(datetime.combine(day, _parse_local(bh.start_time_local)))
                    local_e = store_tz.localize(datetime.combine(day, _parse_local(bh.end_time_local)))

                    # handle overnight window
                    if local_e <= local_s:
                        local_e = local_e + timedelta(days=1)

                    # convert to UTC and clip to [start_time, end_time)
                    s_utc = max(local_s.astimezone(pytz.UTC), start_time)
                    e_utc = min(local_e.astimezone(pytz.UTC), end_time)
                    if s_utc < e_utc:
                        bh_intervals.append((s_utc, e_utc))
                day += timedelta(days=1)

        if not bh_intervals:
            return 0.0, 0.0

        # 2) Get all records <= end_time and the last record before start_time (for seeding)
        records = (
            self.db.query(StoreStatus)
            .filter(
                StoreStatus.store_id == store.store_id,
                StoreStatus.timestamp_utc <= end_time
            )
            .order_by(StoreStatus.timestamp_utc)
            .all()
        )

        # Seed with last known status BEFORE the earliest BH start
        earliest_bh_start = min(s for s, _ in bh_intervals)
        seed = (
            self.db.query(StoreStatus)
            .filter(
                StoreStatus.store_id == store.store_id,
                StoreStatus.timestamp_utc < earliest_bh_start
            )
            .order_by(StoreStatus.timestamp_utc.desc())
            .first()
        )

        uptime_min = 0.0
        downtime_min = 0.0

        # Helper to accumulate minutes by overlapping a segment with [a,b)
        def add_overlap(seg_start, seg_end, status, a, b):
            nonlocal uptime_min, downtime_min
            s = max(seg_start, a)
            e = min(seg_end, b)
            if s >= e:
                return
            minutes = (e - s).total_seconds() / 60.0
            if status == "active":
                uptime_min += minutes
            else:
                downtime_min += minutes

        # 3) For each business-hour interval, walk the step function
        for bh_start, bh_end in bh_intervals:
            # Build step segments within [bh_start, bh_end) using records
            # Start with the seed status if available, else default "inactive"
            current_status = seed.status if seed else "inactive"
            current_t = bh_start

            # Iterate status changes that occur inside this BH interval
            for rec in records:
                ts = rec.timestamp_utc
                if ts <= bh_start:
                    # before this BH: keep updating current_status so we carry the latest into the BH
                    current_status = rec.status
                    continue
                if ts >= bh_end:
                    break  # changes after this BH don't matter here

                # we have a status change inside BH: close previous segment at ts
                add_overlap(current_t, ts, current_status, bh_start, bh_end)

                # start new segment
                current_status = rec.status
                current_t = ts

            # close tail until bh_end
            add_overlap(current_t, bh_end, current_status, bh_start, bh_end)

        return round(uptime_min, 2), round(downtime_min, 2)
    
    def calculate_store_uptime(self, store: Store, current_time: datetime) -> Dict[str, float]:
        last_hour_start = current_time - timedelta(hours=1)
        last_day_start = current_time - timedelta(days=1)
        last_week_start = current_time - timedelta(weeks=1)
        
        uptime_last_hour, downtime_last_hour = self._calculate_uptime_for_interval(store, last_hour_start, current_time)
        uptime_last_day, downtime_last_day = self._calculate_uptime_for_interval(store, last_day_start, current_time)
        uptime_last_week, downtime_last_week = self._calculate_uptime_for_interval(store, last_week_start, current_time)
        
        return {
            'uptime_last_hour': round(uptime_last_hour, 2),
            'uptime_last_day': round(uptime_last_day / 60, 2),
            'uptime_last_week': round(uptime_last_week / 60, 2),
            'downtime_last_hour': round(downtime_last_hour, 2),
            'downtime_last_day': round(downtime_last_day / 60, 2),
            'downtime_last_week': round(downtime_last_week / 60, 2)
        }
    
    def generate_uptime_report(self, current_time: datetime) -> str:
        try:
            if current_time is None:
                max_ts = self.db.query(func.max(StoreStatus.timestamp_utc)).scalar()
                if isinstance(max_ts, tuple):
                    max_ts = max_ts[0]

                current_time = max_ts or datetime.utcnow().replace(tzinfo=timezone.utc)

            # Ensure timezone-aware
            if current_time.tzinfo is None:
                current_time = current_time.replace(tzinfo=timezone.utc)

            stores = self.db.query(Store).all()
            report_data = []

            for store in stores:
                uptime_data = self.calculate_store_uptime(store, current_time)
                report_data.append({
                    'store_id': store.store_id,
                    **uptime_data
                })

            df = pd.DataFrame(report_data)
            csv_buffer = io.StringIO()
            df.to_csv(csv_buffer, index=False)
            return csv_buffer.getvalue()
        
        except Exception as e:
            # Optional: log the exception
            print(f"Error in generate_uptime_report: {e}")
            raise



class DataIngestionService:
    def __init__(self, db: Session):
        self.db = db
    
    def ingest_store_data(self, csv_content: str):
        df = pd.read_csv(io.StringIO(csv_content))
        
        for _, row in df.iterrows():
            store_id = row['store_id']
            timezone_str = row.get('timezone_str', 'America/Chicago')
            
            store = self.db.query(Store).filter(Store.store_id == store_id).first()
            if not store:
                store = Store(store_id=store_id, timezone_str=timezone_str)
                self.db.add(store)
                self.db.flush()
            
            if 'dayOfWeek' in df.columns:
                day_of_week = row['dayOfWeek']
                start_time = row['start_time_local']
                end_time = row['end_time_local']
                
                business_hours = BusinessHours(
                    store_id=store.store_id,
                    day_of_week=day_of_week,
                    start_time_local=start_time,
                    end_time_local=end_time
                )
                self.db.add(business_hours)
            
            if 'timestamp_utc' in df.columns:
                timestamp = pd.to_datetime(row['timestamp_utc'])
                status = row['status']
                
                store_status = StoreStatus(
                    store_id=store.store_id,
                    timestamp_utc=timestamp,
                    status=status
                )
                self.db.add(store_status)
        
        self.db.commit()
