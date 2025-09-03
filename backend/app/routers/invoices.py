from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .. import crud, models, schemas
from ..database import get_db
from .auth import get_current_user

router = APIRouter(
    prefix="/api/invoices",
    tags=["Invoices"],
)

@router.get("/", response_model=List[schemas.InvoiceSchema])
def get_invoices(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Get all invoices for the lawyer (lawyers only)"""
    if current_user.user_type != models.AccountType.lawyer.value:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    
    lawyer = db.query(models.Lawyer).filter(models.Lawyer.user_id == current_user.user_id).first()
    if not lawyer:
        raise HTTPException(status_code=404, detail="Lawyer profile not found for current user")
    
    return crud.get_invoices_for_lawyer(db, lawyer.lawyer_id)

@router.post("/", response_model=schemas.InvoiceSchema, status_code=status.HTTP_201_CREATED)
def create_invoice(
    invoice_data: schemas.InvoiceCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Create a new invoice (lawyers only)"""
    if current_user.user_type != models.AccountType.lawyer.value:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    
    lawyer = db.query(models.Lawyer).filter(models.Lawyer.user_id == current_user.user_id).first()
    if not lawyer:
        raise HTTPException(status_code=404, detail="Lawyer profile not found for current user")
    
    return crud.create_invoice(db, invoice_data, lawyer.lawyer_id)

@router.get("/{invoice_id}", response_model=schemas.InvoiceSchema)
def get_invoice(
    invoice_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Get a specific invoice (lawyers only)"""
    if current_user.user_type != models.AccountType.lawyer.value:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    
    lawyer = db.query(models.Lawyer).filter(models.Lawyer.user_id == current_user.user_id).first()
    if not lawyer:
        raise HTTPException(status_code=404, detail="Lawyer profile not found for current user")
    
    invoice = crud.get_invoice_by_id(db, invoice_id, lawyer.lawyer_id)
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found or you do not have access to it")
    
    return invoice

@router.put("/{invoice_id}", response_model=schemas.InvoiceSchema)
def update_invoice(
    invoice_id: int,
    invoice_data: schemas.InvoiceUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Update a specific invoice (lawyers only)"""
    if current_user.user_type != models.AccountType.lawyer.value:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    
    lawyer = db.query(models.Lawyer).filter(models.Lawyer.user_id == current_user.user_id).first()
    if not lawyer:
        raise HTTPException(status_code=404, detail="Lawyer profile not found for current user")
    
    invoice = crud.update_invoice(db, invoice_id, invoice_data, lawyer.lawyer_id)
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found or you do not have access to it")
    
    return invoice

@router.delete("/{invoice_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_invoice(
    invoice_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Delete a specific invoice (lawyers only)"""
    if current_user.user_type != models.AccountType.lawyer.value:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    
    lawyer = db.query(models.Lawyer).filter(models.Lawyer.user_id == current_user.user_id).first()
    if not lawyer:
        raise HTTPException(status_code=404, detail="Lawyer profile not found for current user")
    
    success = crud.delete_invoice(db, invoice_id, lawyer.lawyer_id)
    if not success:
        raise HTTPException(status_code=404, detail="Invoice not found or you do not have access to it") 