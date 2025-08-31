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
        calculator = UptimeCalculator(db)
        current_time = datetime.utcnow().replace(tzinfo=timezone.utc)

        csv_data = calculator.generate_uptime_report(current_time)

        report = db.query(Report).filter(Report.report_id == report_id).first()
        if report:
            report.status = "Complete"
            report.completed_at = datetime.utcnow().replace(tzinfo=timezone.utc)


            report.csv_data = csv_data if csv_data else ""   # ensure not null
            db.commit()
    except Exception as e:
        db.rollback() 
        print(f"Error generating report {report_id}: {e}")  # <-- add logging
        report = db.query(Report).filter(Report.report_id == report_id).first()
        if report:
            report.status = "Failed"
            db.commit()
    finally:
        db.close()


@app.post("/trigger_report", response_model=ReportResponse)
async def trigger_report(background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    report_id = str(uuid.uuid4())

    report = Report(
        report_id=report_id,
        status="Running",
        created_at=datetime.utcnow().replace(tzinfo=timezone.utc),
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
