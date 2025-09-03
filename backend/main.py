import logging
import os
import traceback
from datetime import timedelta, date
from typing import Optional, List, Dict, Any

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, Depends, HTTPException, status, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app import crud, models, schemas,  database
from app.database import engine, get_db

# Import routers
from app.routers import auth, cases, clients, calendar, team_members, documents, case_diary, tasks, invoices, dashboard, chat, notifications, settings

# Load environment variables
load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
DATABASE_URL = os.getenv("DATABASE_URL")

# Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize DB
try:
    models.Base.metadata.create_all(bind=engine)
    logger.info("Database tables created successfully")
except Exception as e:
    logger.error(f"Error creating database tables: {e}")
    logger.error(traceback.format_exc())
    raise

# FastAPI app
app = FastAPI(
    title="Legal Mentor API",
    description="A comprehensive legal practice management system",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router)
app.include_router(chat.router)
app.include_router(dashboard.router)
app.include_router(cases.router)
app.include_router(clients.router)
app.include_router(case_diary.router)
app.include_router(calendar.router)
app.include_router(team_members.router)
app.include_router(documents.router)
app.include_router(notifications.router)
app.include_router(tasks.router)
app.include_router(invoices.router)
app.include_router(settings.router)
# ====================
# PYDANTIC MODELS (Moved to schemas.py where appropriate)
# ====================

class UserRegistration(BaseModel):
    name: str
    email: str
    password: str
    accountType: models.AccountType # Use the Enum
    barNumber: Optional[str] = None
    specialization: Optional[str] = None
    yearsOfExperience: Optional[int] = None
    phoneNumber: Optional[str] = None
    address: Optional[str] = None # Added for client registration

# ====================
# ROOT & HEALTH CHECK ROUTES
# ====================

@app.get("/")
def read_root():
    return {"message": "LegalMentor API is running", "version": "1.0.0"}

@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "LegalMentor API"}

@app.get("/test-db")
def test_db(db: Session = Depends(get_db)):
    try:
        db.execute("SELECT 1")
        return {"message": "Database connection successful"}
    except Exception as e:
        logger.error(f"Database connection failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Database connection failed: {str(e)}")

# ====================
# AI LEGAL MENTOR ENDPOINT (Moved to chat router)
# ====================

# The /ask endpoint is now handled within the chat_router.py file
# @app.post("/ask")
# async def ask_question(request: QuestionRequest):
#     """Ask a legal question to the AI mentor"""
#     try:
#         answer = await query_groq(request.question)
#         return {"answer": answer}
#     except Exception as e:
#         logger.error(f"Error in ask_question: {e}")
#         raise HTTPException(status_code=500, detail="Failed to process question")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
