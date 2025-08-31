class StoreMonitoringException(Exception):
    base_message = "An error occurred in the store monitoring system"
    
    def __init__(self, message: str = None):
        self.message = message or self.base_message
        super().__init__(self.message)

class DataValidationError(StoreMonitoringException):
    base_message = "Data validation failed"

class ReportGenerationError(StoreMonitoringException):
    base_message = "Failed to generate report"

class StoreNotFoundError(StoreMonitoringException):
    base_message = "Store not found"

class InvalidTimeFormatError(StoreMonitoringException):
    base_message = "Invalid time format provided"
