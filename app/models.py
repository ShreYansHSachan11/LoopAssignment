from sqlalchemy import Column, Integer, String, DateTime, Float, ForeignKey, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()

class Store(Base):
    __tablename__ = 'stores'
    
    id = Column(Integer, primary_key=True)
    store_id = Column(String(50), unique=True, nullable=False, index=True)
    timezone_str = Column(String(50), default='America/Chicago')
    
    business_hours = relationship("BusinessHours", back_populates="store")
    store_status = relationship("StoreStatus", back_populates="store")

class BusinessHours(Base):
    __tablename__ = 'business_hours'
    
    id = Column(Integer, primary_key=True)
    store_id = Column(String(50), ForeignKey('stores.store_id'), nullable=False)
    day_of_week = Column(Integer, nullable=False)
    start_time_local = Column(String(10), nullable=False)
    end_time_local = Column(String(10), nullable=False)
    
    store = relationship("Store", back_populates="business_hours")
    
    __table_args__ = (
        Index('idx_store_day', 'store_id', 'day_of_week'),
    )

class StoreStatus(Base):
    __tablename__ = 'store_status'
    
    id = Column(Integer, primary_key=True)
    store_id = Column(String(50), ForeignKey('stores.store_id'), nullable=False)
    timestamp_utc = Column(DateTime, nullable=False)
    status = Column(String(20), nullable=False)
    
    store = relationship("Store", back_populates="store_status")
    
    __table_args__ = (
        Index('idx_store_timestamp', 'store_id', 'timestamp_utc'),
    )

class Report(Base):
    __tablename__ = 'reports'
    
    id = Column(Integer, primary_key=True)
    report_id = Column(String(100), unique=True, nullable=False, index=True)
    status = Column(String(20), default='Running')
    created_at = Column(DateTime, nullable=False)
    completed_at = Column(DateTime, nullable=True)
    csv_data = Column(String, nullable=True)
