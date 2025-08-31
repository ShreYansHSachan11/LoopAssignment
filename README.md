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

## Business Logic

- Uptime/downtime calculations only consider business hours
- Missing business hours data defaults to 24/7 operation
- Missing timezone data defaults to America/Chicago
- Interpolation logic fills gaps between status observations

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
