from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from .database import get_db, create_tables, SessionLocal 
from .models import Report
from .schemas import ReportResponse, ReportStatusResponse
from .services import UptimeCalculator
from .config import settings
from datetime import datetime, timezone
import uuid

app = FastAPI(title="Store Monitoring API", version="1.0.0")

@app.on_event("startup")
async def startup_event():
    create_tables()

def generate_report_background(report_id: str):
    db = SessionLocal()
    try:
        print(f"Starting report generation for {report_id}")
        calculator = UptimeCalculator(db)
        current_time = datetime.now(timezone.utc)
        print(f"Using current time: {current_time}")

        csv_data = calculator.generate_uptime_report(current_time)
        print(f"Report generated successfully, CSV length: {len(csv_data) if csv_data else 0}")

        report = db.query(Report).filter(Report.report_id == report_id).first()
        if report:
            report.status = "Complete"
            report.completed_at = datetime.now(timezone.utc)
            report.csv_data = csv_data if csv_data else ""   # ensure not null
            db.commit()
            print(f"Report {report_id} marked as complete")
        else:
            print(f"Report {report_id} not found in database")
    except Exception as e:
        db.rollback() 
        print(f"Error generating report {report_id}: {e}")
        import traceback
        traceback.print_exc()
        report = db.query(Report).filter(Report.report_id == report_id).first()
        if report:
            report.status = "Failed"
            db.commit()
            print(f"Report {report_id} marked as failed")
    finally:
        db.close()
        print(f"Database session closed for report {report_id}")


@app.post("/trigger_report", response_model=ReportResponse)
async def trigger_report(background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    report_id = str(uuid.uuid4())

    report = Report(
        report_id=report_id,
        status="Running",
        created_at=datetime.now(timezone.utc),
    )
    db.add(report)
    db.commit()

   
    background_tasks.add_task(generate_report_background, report_id)

    return ReportResponse(report_id=report_id)

@app.get("/get_report/{report_id}", response_model=ReportStatusResponse)
async def get_report(report_id: str, db: Session = Depends(get_db)):
    report = db.query(Report).filter(Report.report_id == report_id).first()
    
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    
    if report.status == "Complete":
        return ReportStatusResponse(status="Complete", csv_data=report.csv_data)
    elif report.status == "Failed":
        return ReportStatusResponse(status="Failed")
    else:
        return ReportStatusResponse(status="Running")

@app.get("/health")
async def health_check():
    return {"status": "healthy", "database_url": settings.DATABASE_URL}

@app.get("/")
async def root():
    return {"message": "Welcome to Store Monitoring API. Use /health to check system status."}
