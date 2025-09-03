from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .. import crud, models, schemas
from ..database import get_db
from .auth import get_current_user # Import get_current_user from auth router

router = APIRouter(
    prefix="/api/cases",
    tags=["Cases"],
)

@router.post("/", response_model=schemas.CaseDetailsSchema, status_code=status.HTTP_201_CREATED)
def create_new_case(
    case_data: schemas.CaseCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Create a new case (lawyers only)"""
    if current_user.user_type != models.AccountType.lawyer.value:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    
    lawyer = db.query(models.Lawyer).filter(models.Lawyer.user_id == current_user.user_id).first()
    if not lawyer:
        raise HTTPException(status_code=404, detail="Lawyer profile not found for current user")
    
    db_case = crud.create_case(db, case_data, lawyer.lawyer_id)
    
    # Return the full details of the created case
    return crud.get_case_by_id(db, db_case.case_id, lawyer.lawyer_id)

@router.get("/{case_id}", response_model=schemas.CaseDetailsSchema)
def get_case_details(
    case_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Get details for a specific case (lawyers only)"""
    if current_user.user_type != models.AccountType.lawyer.value:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    
    lawyer = db.query(models.Lawyer).filter(models.Lawyer.user_id == current_user.user_id).first()
    if not lawyer:
        raise HTTPException(status_code=404, detail="Lawyer profile not found for current user")
    
    case = crud.get_case_by_id(db, case_id, lawyer.lawyer_id)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found or you do not have access to it")
    return case

@router.get("/all/cases", response_model=List[Dict[str, Any]]) # Using Dict[str, Any] for now due to varied fields
def get_all_cases_list(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Get a list of all cases for the lawyer (lawyers only)"""
    if current_user.user_type != models.AccountType.lawyer.value:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    
    lawyer = db.query(models.Lawyer).filter(models.Lawyer.user_id == current_user.user_id).first()
    if not lawyer:
        raise HTTPException(status_code=404, detail="Lawyer profile not found for current user")
    return crud.get_all_cases(db, lawyer.lawyer_id)

@router.put("/{case_id}", response_model=schemas.CaseDetailsSchema)
def update_case(
    case_id: int,
    case_data: schemas.CaseUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Update a specific case (lawyers only)"""
    if current_user.user_type != models.AccountType.lawyer.value:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    
    lawyer = db.query(models.Lawyer).filter(models.Lawyer.user_id == current_user.user_id).first()
    if not lawyer:
        raise HTTPException(status_code=404, detail="Lawyer profile not found for current user")
    
    # Check if case exists and belongs to the lawyer
    existing_case = crud.get_case_by_id(db, case_id, lawyer.lawyer_id)
    if not existing_case:
        raise HTTPException(status_code=404, detail="Case not found or you do not have access to it")
    
    # Update the case
    updated_case = crud.update_case(db, case_id, case_data, lawyer.lawyer_id)
    if not updated_case:
        raise HTTPException(status_code=404, detail="Case not found or you do not have access to it")
    
    return updated_case
