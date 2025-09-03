from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from .. import models, schemas
from ..database import get_db
from ..crud import (
    get_dashboard_stats,
    get_cases_for_dashboard,
    get_upcoming_appointments,
    get_clients_for_dashboard,
)
from .auth import get_current_user

router = APIRouter(
    prefix="/api/dashboard",
    tags=["Dashboard"],
)

@router.get("/", response_model=schemas.DashboardStatsSchema)
def get_dashboard_analytics(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    if current_user.user_type not in [models.AccountType.admin.value, models.AccountType.lawyer.value]:
        raise HTTPException(status_code=403, detail="Not enough permissions")

    if current_user.user_type == models.AccountType.lawyer.value:
        lawyer = db.query(models.Lawyer).filter(models.Lawyer.user_id == current_user.user_id).first()
        if not lawyer:
            raise HTTPException(status_code=404, detail="Lawyer profile not found for current user")
        return get_dashboard_stats(db, lawyer.lawyer_id)

    raise HTTPException(status_code=501, detail="Admin dashboard analytics not implemented")

@router.get("/cases", response_model=list[schemas.CaseDashboardSchema])
def get_cases_data(
    skip: int = 0,
    limit: int = 5,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    if current_user.user_type != models.AccountType.lawyer.value:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    
    lawyer = db.query(models.Lawyer).filter(models.Lawyer.user_id == current_user.user_id).first()
    if not lawyer:
        raise HTTPException(status_code=404, detail="Lawyer profile not found for current user")
    
    return get_cases_for_dashboard(db, lawyer.lawyer_id, skip, limit)

@router.get("/appointments", response_model=list[schemas.AppointmentDashboardSchema])
def get_appointments_data(
    skip: int = 0,
    limit: int = 5,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    if current_user.user_type != models.AccountType.lawyer.value:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    
    lawyer = db.query(models.Lawyer).filter(models.Lawyer.user_id == current_user.user_id).first()
    if not lawyer:
        raise HTTPException(status_code=404, detail="Lawyer profile not found for current user")
    
    return get_upcoming_appointments(db, lawyer.lawyer_id, skip, limit)

@router.get("/clients", response_model=list[schemas.ClientDashboardSchema])
def get_clients_data(
    skip: int = 0,
    limit: int = 3,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    if current_user.user_type != models.AccountType.lawyer.value:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    
    lawyer = db.query(models.Lawyer).filter(models.Lawyer.user_id == current_user.user_id).first()
    if not lawyer:
        raise HTTPException(status_code=404, detail="Lawyer profile not found for current user")
    
    return get_clients_for_dashboard(db, lawyer.lawyer_id, skip, limit)