
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from sqlalchemy import text

from app.database import engine, Base
from app import models

from app.routes import incidents, media
from app.routes import detection
from app.routes import ai

from app.routes.complaints import router as complaints_router
from app.routes.social_media import router as social_media_router
from app.routes.verification import router as verification_router
from app.routes.notifications import router as notifications_router


# ========================================
# APPLICATION CONFIGURATION
# ========================================

app = FastAPI(
    title="RoadGuard AI",
    description=(
        "AI-Powered Road Hazard Detection, "
        "Reporting and Public Accountability System"
    ),
    version="1.0.0"
)


# ========================================
# CORS CONFIGURATION
# ========================================


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://ai-integrated-roadguard.onrender.com"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)



# ========================================
# UPLOADED MEDIA CONFIGURATION
# ========================================

BACKEND_DIR = Path(__file__).resolve().parents[1]

UPLOAD_DIR = BACKEND_DIR / "uploads"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

app.mount(
    "/uploads",
    StaticFiles(directory=str(UPLOAD_DIR)),
    name="uploads"
)


# ========================================
# REGISTER API ROUTERS
# ========================================

app.include_router(incidents.router)

app.include_router(media.router)

app.include_router(detection.router)

app.include_router(ai.router)

app.include_router(complaints_router)

app.include_router(social_media_router)

app.include_router(verification_router)

app.include_router(notifications_router)


# ========================================
# DATABASE INITIALIZATION
# ========================================

@app.on_event("startup")
def startup_event():

    Base.metadata.create_all(bind=engine)

    print("RoadGuard AI database initialized successfully!")


# ========================================
# ROOT ENDPOINT
# ========================================

@app.get("/")
def home():

    return {
        "project": "RoadGuard AI",
        "status": "Backend is running successfully",
        "version": "1.0.0"
    }


# ========================================
# HEALTH CHECK
# ========================================

@app.get("/health")
def health_check():

    return {
        "status": "healthy",
        "project": "RoadGuard AI"
    }


# ========================================
# DATABASE CONNECTION TEST
# ========================================

@app.get("/database-test")
def database_test():

    try:

        with engine.connect() as connection:

            connection.execute(text("SELECT 1"))

        return {
            "status": "success",
            "message": "MySQL connected successfully"
        }

    except Exception as error:

        raise HTTPException(
            status_code=503,
            detail=f"Database connection failed: {str(error)}"
        )
