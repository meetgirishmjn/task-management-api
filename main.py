from fastapi import FastAPI
from fastapi.responses import JSONResponse
from database import engine, Base
from models import Task
from tasks import router as tasks_router

# Create all database tables
Base.metadata.create_all(bind=engine)

# Initialize FastAPI app
app = FastAPI(
    title="Task Management API",
    description="A task management API built with FastAPI and SQL Server",
    version="2.0.0"
)

# Include task routes
app.include_router(tasks_router)

# Error handler for 404
@app.exception_handler(404)
async def not_found_handler(request, exc):
    return JSONResponse(
        status_code=404,
        content={"detail": "Resource not found", "path": request.url.path}
    )

# Run the app
if __name__ == "__main__":
    import uvicorn
    # Use import string when enabling reload/workers to allow the reloader
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
