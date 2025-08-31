from datetime import datetime, time
from typing import Tuple, Optional
import pytz

def parse_time_string(time_str: str) -> time:
    try:
        hours, minutes = map(int, time_str.split(':'))
        return time(hours, minutes)
    except (ValueError, TypeError):
        raise ValueError(f"Invalid time format: {time_str}")

def is_valid_time_range(start_time: str, end_time: str) -> bool:
    try:
        start = parse_time_string(start_time)
        end = parse_time_string(end_time)
        return start < end
    except ValueError:
        return False

def convert_utc_to_local(utc_time: datetime, timezone_str: str) -> datetime:
    try:
        tz = pytz.timezone(timezone_str)
        return utc_time.astimezone(tz)
    except pytz.exceptions.UnknownTimeZoneError:
        tz = pytz.timezone('America/Chicago')
        return utc_time.astimezone(tz)

def get_day_of_week(utc_time: datetime, timezone_str: str) -> int:
    local_time = convert_utc_to_local(utc_time, timezone_str)
    return local_time.weekday()

def calculate_minutes_between(start_time: datetime, end_time: datetime) -> float:
    return (end_time - start_time).total_seconds() / 60
