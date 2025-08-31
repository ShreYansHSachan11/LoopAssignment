import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, MagicMock
from app.services import UptimeCalculator
from app.models import Store, BusinessHours, StoreStatus

@pytest.fixture
def mock_db():
    return Mock()

@pytest.fixture
def sample_store():
    store = Store()
    store.id = 1
    store.store_id = "store_001"
    store.timezone_str = "America/New_York"
    return store

@pytest.fixture
def sample_business_hours():
    return [
        BusinessHours(
            store_id=1,
            day_of_week=0,
            start_time_local="09:00",
            end_time_local="17:00"
        )
    ]

@pytest.fixture
def sample_status_records():
    base_time = datetime(2024, 1, 1, 10, 0)
    return [
        StoreStatus(
            store_id=1,
            timestamp_utc=base_time,
            status="active"
        ),
        StoreStatus(
            store_id=1,
            timestamp_utc=base_time + timedelta(hours=1),
            status="inactive"
        )
    ]

def test_parse_time():
    calculator = UptimeCalculator(Mock())
    assert calculator._parse_time("09:30") == 570
    assert calculator._parse_time("17:00") == 1020

def test_is_within_business_hours():
    calculator = UptimeCalculator(Mock())
    store = sample_store()
    business_hours = sample_business_hours()
    
    monday_10am = datetime(2024, 1, 1, 10, 0)
    monday_8am = datetime(2024, 1, 1, 8, 0)
    
    assert calculator._is_within_business_hours(monday_10am, store, business_hours) == True
    assert calculator._is_within_business_hours(monday_8am, store, business_hours) == False

def test_calculate_uptime_for_interval():
    mock_db = Mock()
    calculator = UptimeCalculator(mock_db)
    
    store = sample_store()
    start_time = datetime(2024, 1, 1, 9, 0)
    end_time = datetime(2024, 1, 1, 18, 0)
    
    mock_db.query.return_value.filter.return_value.all.return_value = sample_business_hours()
    mock_db.query.return_value.filter.return_value.order_by.return_value.all.return_value = sample_status_records()
    
    uptime, downtime = calculator._calculate_uptime_for_interval(store, start_time, end_time)
    
    assert uptime > 0
    assert downtime > 0
