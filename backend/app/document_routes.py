import os
from typing import List
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.orm import Session
from datetime import datetime
from app import crud, models, schemas, auth
from app.database import get_db

router = APIRouter(prefix="/api/documents", tags=["documents"])

# Configure upload directory
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Helper function to parse date strings
def parse_date(date_str: str):
    if not date_str:
        return None
    try:
        return datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        return None

@router.post("/upload", response_model=schemas.Document)
async def upload_document(
    files: List[UploadFile] = File(...),
    type: str = Form("others"),
    term: str = Form(""),
    description: str = Form(...),
    judgementDate: str = Form(""),
    expiryDate: str = Form(""),
    purpose: str = Form(""),
    firstParty: str = Form(""),
    secondParty: str = Form(""),
    headedBy: str = Form(""),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    if not files or len(files) == 0:
        raise HTTPException(status_code=400, detail="No files provided")
    
    # Process the first file (we can extend this to handle multiple files)
    file = files[0]
    
    # Validate file size (10MB limit)
    if file.size > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large (max 10MB)")
    
    # Create document schema
    document_data = schemas.DocumentCreate(
        doc_type=type,
        term=term,
        description=description,
        judgement_date=parse_date(judgementDate),
        expiry_date=parse_date(expiryDate),
        purpose=purpose,
        first_party=firstParty,
        second_party=secondParty,
        headed_by=headedBy
    )
    
    # Save document
    try:
        document = crud.create_document(
            db=db,
            user_id=current_user.user_id,
            file=file,
            document=document_data,
            upload_dir=UPLOAD_DIR
        )
        return document
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to upload document: {str(e)}")

@router.get("/", response_model=List[schemas.Document])
def get_documents(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    documents = crud.get_documents(db, current_user.user_id, skip, limit)
    return documents

@router.get("/{document_id}", response_model=schemas.Document)
def get_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    document = crud.get_document(db, document_id, current_user.user_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    return document

@router.put("/{document_id}", response_model=schemas.Document)
def update_document(
    document_id: int,
    document_update: schemas.DocumentCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    document = crud.update_document(db, document_id, current_user.user_id, document_update)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    return document

@router.delete("/{document_id}")
def delete_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    success = crud.delete_document(db, document_id, current_user.user_id)
    if not success:
        raise HTTPException(status_code=404, detail="Document not found")
    return {"message": "Document deleted successfully"}

# Document Reminder endpoints

@router.post("/{document_id}/reminders", response_model=schemas.DocumentReminder)
def create_reminder(
    document_id: int,
    reminder: schemas.DocumentReminderCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    reminder = crud.create_document_reminder(db, document_id, current_user.user_id, reminder)
    if not reminder:
        raise HTTPException(status_code=404, detail="Document not found")
    return reminder

@router.get("/{document_id}/reminders", response_model=List[schemas.DocumentReminder])
def get_reminders(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    reminders = crud.get_document_reminders(db, document_id, current_user.user_id)
    return reminders
