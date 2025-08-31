import uvicorn
from app.api import app
from app.database import create_tables
from app.config import settings

if __name__ == "__main__":
    create_tables()
    uvicorn.run(
        app,
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG  # Use reload for development mode
    )

