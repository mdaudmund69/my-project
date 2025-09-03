from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Response
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
import os
from .. import models, schemas
from ..database import get_db
from ..crud import create_document, get_document, get_documents, update_document, delete_document
from .auth import get_current_user, get_current_lawyer

router = APIRouter(
    prefix="/api/documents",
    tags=["Documents"],
)

@router.post("/", response_model=schemas.DocumentResponse)
async def upload_document(
    file: UploadFile = File(...),
    title: str = Form(...),
    description: Optional[str] = Form(None),
    case_id: Optional[int] = Form(None),
    appointment_id: Optional[int] = Form(None),
    client_id: Optional[int] = Form(None),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Upload a new document with optional case, appointment, and client association"""
    try:
        # Validate file
        if not file.filename:
            raise HTTPException(status_code=400, detail="No file provided")
        
        # Read file content
        file_data = await file.read()
        
        # Validate file size (10MB limit)
        if len(file_data) > 10 * 1024 * 1024:
            raise HTTPException(status_code=400, detail="File too large. Maximum size is 10MB")
        
        # Validate case_id if provided
        if case_id:
            case = db.query(models.Case).filter(models.Case.case_id == case_id).first()
            if not case:
                raise HTTPException(status_code=404, detail="Case not found")
        
        # Validate appointment_id if provided
        if appointment_id:
            appointment = db.query(models.Appointment).filter(models.Appointment.appointment_id == appointment_id).first()
            if not appointment:
                raise HTTPException(status_code=404, detail="Appointment not found")
        
        # Validate client_id if provided
        if client_id:
            client = db.query(models.Client).filter(models.Client.client_id == client_id).first()
            if not client:
                raise HTTPException(status_code=404, detail="Client not found")
        
        # Create document record
        document_data = schemas.DocumentCreate(
            title=title,
            description=description,
            file_data=file_data,
            file_name=file.filename,
            file_type=file.content_type or "application/octet-stream",
            file_size=len(file_data),
            uploaded_by=current_user.user_id,
            case_id=case_id,
            appointment_id=appointment_id,
            client_id=client_id
        )
        
        document = create_document(db=db, document_data=document_data)
        
        # Return in response format
        return schemas.DocumentResponse(
            document_id=document.document_id,
            title=document.title,
            description=document.description,
            file_type=document.file_type,
            file_size=document.file_size,
            created_at=document.created_at,
            case_id=document.case_id,
            case_title=document.case.title if document.case else None,
            client_id=document.client_id,
            client_name=document.client.user.full_name if document.client and document.client.user else None,
            file_path=document.file_path
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/", response_model=List[schemas.DocumentResponse])
def read_documents(
    case_id: Optional[int] = None,
    appointment_id: Optional[int] = None,
    client_id: Optional[int] = None,
    search: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Get documents with filtering options"""
    try:
        documents = get_documents(
            db=db,
            user_id=current_user.user_id,
            case_id=case_id,
            appointment_id=appointment_id,
            client_id=client_id,
            search=search,
            skip=skip,
            limit=limit
        )
        return documents
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{document_id}", response_model=schemas.DocumentResponse)
def read_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Get a specific document by ID"""
    document = get_document(db, document_id=document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    if document.uploaded_by != current_user.user_id:
        raise HTTPException(status_code=403, detail="Not authorized to access this document")
    
    return schemas.DocumentResponse(
        document_id=document.document_id,
        title=document.title,
        description=document.description,
        file_type=document.file_type,
        file_size=document.file_size,
        created_at=document.created_at,
        case_id=document.case_id,
        case_title=document.case.title if document.case else None,
        client_id=document.client_id,
        client_name=document.client.user.full_name if document.client and document.client.user else None,
        file_path=document.file_path
    )

@router.get("/{document_id}/download")
async def download_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Download a document file"""
    document = get_document(db, document_id=document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    if document.uploaded_by != current_user.user_id:
        raise HTTPException(status_code=403, detail="Not authorized to access this document")
    
    # Check if file exists
    if not os.path.exists(document.file_path):
        raise HTTPException(status_code=404, detail="File not found on server")
    
    # Read file
    try:
        with open(document.file_path, "rb") as f:
            file_content = f.read()
        
        return Response(
            content=file_content,
            media_type=document.file_type or "application/octet-stream",
            headers={
                "Content-Disposition": f"attachment; filename={document.file_name}",
                "Content-Length": str(document.file_size or len(file_content))
            }
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error reading file: {str(e)}")

@router.put("/{document_id}", response_model=schemas.DocumentResponse)
def update_document_endpoint(
    document_id: int,
    title: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    case_id: Optional[int] = Form(None),
    appointment_id: Optional[int] = Form(None),
    client_id: Optional[int] = Form(None),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Update document metadata"""
    try:
        update_data = {}
        if title is not None:
            update_data["title"] = title
        if description is not None:
            update_data["description"] = description
        if case_id is not None:
            update_data["case_id"] = case_id
        if appointment_id is not None:
            update_data["appointment_id"] = appointment_id
        if client_id is not None:
            update_data["client_id"] = client_id
        
        document = update_document(db, document_id, update_data, current_user.user_id)
        
        return schemas.DocumentResponse(
            document_id=document.document_id,
            title=document.title,
            description=document.description,
            file_type=document.file_type,
            file_size=document.file_size,
            created_at=document.created_at,
            case_id=document.case_id,
            case_title=document.case.title if document.case else None,
            client_id=document.client_id,
            client_name=document.client.user.full_name if document.client and document.client.user else None,
            file_path=document.file_path
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/{document_id}")
def remove_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Delete a document"""
    try:
        delete_document(db, document_id, current_user.user_id)
        return {"message": "Document deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))