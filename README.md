# Store Monitoring System

A backend system for monitoring restaurant store uptime and generating reports based on business hours and store status data.

## Features

- Store status monitoring with timezone-aware business hours
- Uptime/downtime calculation for different time intervals
- Asynchronous report generation
- RESTful API endpoints
- SQLite/PostgreSQL database support

## Quick Start

### Option 1: Automated Setup (Recommended)
```bash
# Just run this script - it handles everything automatically
python run_project.py
```

### Option 2: Manual Setup

1. **Prepare your data folder:**
   ```
   LoopAssignment/
   ├── data/
   │   ├── store_status.csv      # store_id, timestamp_utc, status
   │   ├── business_hours.csv    # store_id, dayOfWeek, start_time_local, end_time_local
   │   └── timezones.csv         # store_id, timezone_str
   ├── app/
   ├── scripts/
   └── ...
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Load data into database:**
   ```bash
   python scripts/load_data.py data/
   ```

4. **Run the application:**
   ```bash
   python main.py
   ```

## Data Requirements

Place your CSV files in the `data/` folder:

1. **store_status.csv**: Contains store activity data
   - `store_id`: Unique store identifier
   - `timestamp_utc`: UTC timestamp of status check
   - `status`: "active" or "inactive"

2. **business_hours.csv**: Contains store operating hours
   - `store_id`: Unique store identifier  
   - `dayOfWeek`: 0=Monday, 6=Sunday
   - `start_time_local`: Local start time (HH:MM)
   - `end_time_local`: Local end time (HH:MM)

3. **timezones.csv**: Contains store timezone information
   - `store_id`: Unique store identifier
   - `timezone_str`: IANA timezone string (e.g., "America/New_York")

## API Endpoints

### POST /trigger_report
Triggers report generation and returns a report ID.

**Response:**
```json
{
    "report_id": "uuid-string"
}
```

### GET /get_report/{report_id}
Retrieves report status and CSV data when complete.

**Response:**
```json
{
    "status": "Running|Complete|Failed",
    "csv_data": "csv-content-if-complete"
}
```

### GET /health
Health check endpoint.

## Uptime/Downtime Calculation Logic

### Core Algorithm Overview

The system calculates store uptime and downtime by analyzing the overlap between:
1. **Business Hours Intervals** - When stores are supposed to be open
2. **Status Change Segments** - Actual store activity/inactivity periods

### Detailed Algorithm Implementation

#### 1. Business Hours Processing
- **Timezone Conversion**: Convert local business hours to UTC for consistent comparison
- **Day-by-Day Processing**: Handle each day of the week separately
- **Multiple Shifts**: Support stores with multiple operating periods per day (e.g., morning shift + evening shift)
- **Overnight Hours**: Handle cases where business hours span midnight (e.g., 22:00 to 06:00)

**Implementation Details**:
```python
# For each day in the time range:
for day in date_range:
    # Get all business hours for this specific day
    day_business_hours = [bh for bh in business_hours if bh.day_of_week == day.weekday()]
    
    # Process all business hours for this day together
    for business_hour in day_business_hours:
        # Convert local time to UTC
        local_start = store_tz.localize(datetime.combine(day, business_hour.start_time))
        local_end = store_tz.localize(datetime.combine(day, business_hour.end_time))
        
        # Handle overnight shifts
        if local_end <= local_start:
            local_end += timedelta(days=1)
        
        # Convert to UTC and clip to analysis interval
        utc_start = max(local_start.astimezone(timezone.utc), start_time)
        utc_end = min(local_end.astimezone(timezone.utc), end_time)
```

#### 2. Status Change Analysis
- **Status Interpolation**: Fill gaps between status observations using the last known status
- **Time Segmentation**: Break down the time period into segments where status remains constant
- **Business Hours Clipping**: Only consider time periods that overlap with business hours

**Implementation Details**:
```python
# Get all status records within the time interval
records = db.query(StoreStatus).filter(
    StoreStatus.store_id == store.store_id,
    StoreStatus.timestamp_utc <= end_time
).order_by(StoreStatus.timestamp_utc).all()

# Find the last known status before the interval (for seeding)
seed = db.query(StoreStatus).filter(
    StoreStatus.store_id == store.store_id,
    StoreStatus.timestamp_utc < earliest_bh_start
).order_by(StoreStatus.timestamp_utc.desc()).first()

# Start with seed status or default to "inactive"
current_status = seed.status if seed else "inactive"
```

#### 3. Uptime/Downtime Calculation
- **Interval Overlap**: Calculate the overlap between status segments and business hours
- **Minute Accumulation**: Sum up active/inactive minutes within business hours
- **Time Periods**: Calculate for last hour, last day, and last week

**Implementation Details**:
```python
# For each business hour interval, walk through status changes
for bh_start, bh_end in business_hour_intervals:
    current_t = bh_start
    
    # Iterate through status changes that occur inside this BH interval
    for record in status_records:
        if record.timestamp <= bh_start:
            # Before BH: update current_status to carry latest into BH
            current_status = record.status
            continue
        if record.timestamp >= bh_end:
            break  # Changes after BH don't matter here
        
        # Status change inside BH: close previous segment and start new one
        add_overlap(current_t, record.timestamp, current_status, bh_start, bh_end)
        current_status = record.status
        current_t = record.timestamp
    
    # Close the final segment until bh_end
    add_overlap(current_t, bh_end, current_status, bh_start, bh_end)

# Helper function to calculate overlap
def add_overlap(seg_start, seg_end, status, bh_start, bh_end):
    overlap_start = max(seg_start, bh_start)
    overlap_end = min(seg_end, bh_end)
    
    if overlap_start < overlap_end:
        minutes = (overlap_end - overlap_start).total_seconds() / 60.0
        if status == "active":
            uptime_minutes += minutes
        else:
            downtime_minutes += minutes
```

### Mathematical Approach

The core algorithm follows this mathematical pattern:

```
For each business hour interval [bh_start, bh_end):
    For each status segment [seg_start, seg_end):
        overlap_start = max(bh_start, seg_start)
        overlap_end = min(bh_end, seg_end)
        
        if overlap_start < overlap_end:
            minutes = (overlap_end - overlap_start).total_seconds() / 60.0
            if status == "active":
                uptime_minutes += minutes
            else:
                downtime_minutes += minutes
```

### Example Calculation Walkthrough

**Store Business Hours**: Monday 09:00-17:00 (8 hours = 480 minutes)
**Status Data**: 
- 09:00 - 12:00: active (3 hours = 180 minutes)
- 12:00 - 13:00: inactive (1 hour = 60 minutes)  
- 13:00 - 17:00: active (4 hours = 240 minutes)

**Step-by-Step Calculation**:
1. **Business Hour Interval**: [09:00, 17:00)
2. **Status Segments**:
   - Segment 1: [09:00, 12:00) with status "active"
   - Segment 2: [12:00, 13:00) with status "inactive"
   - Segment 3: [13:00, 17:00) with status "active"
3. **Overlap Calculations**:
   - Segment 1: overlap [09:00, 12:00) = 180 minutes → uptime += 180
   - Segment 2: overlap [12:00, 13:00) = 60 minutes → downtime += 60
   - Segment 3: overlap [13:00, 17:00) = 240 minutes → uptime += 240

**Final Result**:
- Uptime: 180 + 240 = 420 minutes (7 hours)
- Downtime: 60 minutes (1 hour)
- Total Business Hours: 480 minutes (8 hours)

### Edge Cases Handled

1. **Missing Business Hours**: Default to 24/7 operation
2. **Invalid Timezones**: Fallback to America/Chicago
3. **Overnight Shifts**: Properly handle shifts spanning midnight
4. **Multiple Shifts**: Aggregate all business hours for a given day
5. **Status Gaps**: Use last known status for periods without observations
6. **Timezone Boundaries**: Handle daylight saving time transitions

### Performance Optimizations

- **Batch Processing**: Process all business hours for a day together
- **Efficient Queries**: Use database indexes on store_id and timestamps
- **Memory Management**: Process stores sequentially to avoid memory issues
- **Error Handling**: Skip problematic records and continue processing

### Algorithm Complexity

**Time Complexity**: O(BH × S) where:
- BH = number of business hour intervals
- S = number of status change segments

**Space Complexity**: O(BH + S) for storing intervals and records

**Real-World Performance**:
- For a store with 2 shifts per day over 7 days: 14 business hour intervals
- Typical status changes: 100-1000 segments per week
- Total complexity: manageable for real-time processing (~5.9 minutes for 4,560 stores)

## Architecture

- FastAPI for REST API
- SQLAlchemy for database ORM
- Background tasks for report generation
- Modular service architecture
- Comprehensive error handling

## Testing the System

1. **Start the server** (using either method above)
2. **Trigger a report:**
   ```bash
   curl -X POST http://localhost:8000/trigger_report
   ```
3. **Check report status:**
   ```bash
   curl http://localhost:8000/get_report/{report_id}
   ```
4. **View the generated CSV** when status is "Complete"
