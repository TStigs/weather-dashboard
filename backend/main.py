import os
import sys
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Ensure parent directory is in python path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.routers.weather import router as weather_router, load_data_store

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup logic: pre-load weather datasets into memory
    print("FastAPI starting up... Loading weather datasets into memory.")
    load_data_store(data_dir="data")
    print("Datasets loaded successfully.")
    yield
    print("FastAPI shutting down.")

app = FastAPI(
    title="Weather Analytics API",
    description="REST API serving historical weather analysis, climatology, anomalies, and extremes.",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS
origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:3001",
    "http://127.0.0.1:3001"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(weather_router)

@app.get("/api/health", tags=["system"])
def health_check():
    return {
        "status": "healthy",
        "service": "weather-analytics-api",
        "version": "1.0.0"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
