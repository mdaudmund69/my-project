from typing import List, Optional
from datetime import datetime, date, timedelta
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from .. import models, schemas, crud
from ..database import get_db
from .auth import get_current_user

router = APIRouter(
    prefix="/api/case-diary",
    tags=["Case Diary"],
)

@router.post("/", response_model=schemas.CaseActivitySchema, status_code=status.HTTP_201_CREATED)
def create_case_activity(
    activity_data: schemas.CaseActivityCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    if current_user.user_type != models.AccountType.lawyer.value:
        raise HTTPException(status_code=403, detail="Only lawyers can create case activities")
    
    lawyer = db.query(models.Lawyer).filter(models.Lawyer.user_id == current_user.user_id).first()
    if not lawyer:
        raise HTTPException(status_code=404, detail="Lawyer profile not found")
    
    return crud.create_case_activity(db, activity_data, lawyer.lawyer_id)

@router.get("/{activity_id}", response_model=schemas.CaseActivitySchema)
def get_case_activity(
    activity_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    if current_user.user_type != models.AccountType.lawyer.value:
        raise HTTPException(status_code=403, detail="Only lawyers can view case activities")
    
    lawyer = db.query(models.Lawyer).filter(models.Lawyer.user_id == current_user.user_id).first()
    if not lawyer:
        raise HTTPException(status_code=404, detail="Lawyer profile not found")
    
    activity = crud.get_case_activity_by_id(db, activity_id, lawyer.lawyer_id)
    if not activity:
        raise HTTPException(status_code=404, detail="Case activity not found")
    return activity

@router.get("/", response_model=List[schemas.CaseActivitySchema])
def get_case_activities(
    case_id: Optional[int] = Query(None),
    activity_type: Optional[str] = Query(None),
    date_range: Optional[str] = Query("all"),
    search_term: Optional[str] = Query(None),
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    if current_user.user_type != models.AccountType.lawyer.value:
        raise HTTPException(status_code=403, detail="Only lawyers can view case activities")
    
    lawyer = db.query(models.Lawyer).filter(models.Lawyer.user_id == current_user.user_id).first()
    if not lawyer:
        raise HTTPException(status_code=404, detail="Lawyer profile not found")
    
    # Calculate date range
    now = datetime.utcnow()
    start_date, end_date = None, None
    
    if date_range == "today":
        start_date = datetime(now.year, now.month, now.day)
        end_date = start_date + timedelta(days=1)
    elif date_range == "week":
        start_date = now - timedelta(days=now.weekday())
        end_date = start_date + timedelta(weeks=1)
    elif date_range == "month":
        start_date = datetime(now.year, now.month, 1)
        if now.month == 12:
            end_date = datetime(now.year + 1, 1, 1)
        else:
            end_date = datetime(now.year, now.month + 1, 1)
    elif date_range == "quarter":
        quarter = (now.month - 1) // 3 + 1
        start_month = 3 * quarter - 2
        start_date = datetime(now.year, start_month, 1)
        end_date = datetime(now.year, start_month + 3, 1) if start_month + 3 <= 12 else datetime(now.year + 1, 1, 1)
    
    return crud.get_all_case_activities_for_lawyer(
        db,
        lawyer.lawyer_id,
        case_id=case_id,
        activity_type=activity_type,
        start_date=start_date,
        end_date=end_date,
        search_term=search_term,
        skip=skip,
        limit=limit
    )

@router.put("/{activity_id}", response_model=schemas.CaseActivitySchema)
def update_case_activity(
    activity_id: int,
    activity_data: schemas.CaseActivityCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    if current_user.user_type != models.AccountType.lawyer.value:
        raise HTTPException(status_code=403, detail="Only lawyers can update case activities")
    
    lawyer = db.query(models.Lawyer).filter(models.Lawyer.user_id == current_user.user_id).first()
    if not lawyer:
        raise HTTPException(status_code=404, detail="Lawyer profile not found")
    
    updated_activity = crud.update_case_activity(db, activity_id, lawyer.lawyer_id, activity_data)
    if not updated_activity:
        raise HTTPException(status_code=404, detail="Case activity not found")
    return updated_activity

@router.delete("/{activity_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_case_activity(
    activity_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    if current_user.user_type != models.AccountType.lawyer.value:
        raise HTTPException(status_code=403, detail="Only lawyers can delete case activities")
    
    lawyer = db.query(models.Lawyer).filter(models.Lawyer.user_id == current_user.user_id).first()
    if not lawyer:
        raise HTTPException(status_code=404, detail="Lawyer profile not found")
    
    result = crud.delete_case_activity(db, activity_id, lawyer.lawyer_id)
    if "not found" in result["message"].lower():
        raise HTTPException(status_code=404, detail=result["message"])
    return