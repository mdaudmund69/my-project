from datetime import datetime, timedelta
from typing import Optional, List

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from .. import crud, models, schemas
from ..database import get_db
from ..routers.auth import get_current_user

router = APIRouter(
    prefix="/api/calendar",
    tags=["Calendar"],
)

@router.get("/appointments", response_model=List[schemas.AppointmentDashboardSchema])
def get_appointments(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    type: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Get appointments with optional filters"""
    if current_user.user_type == models.AccountType.lawyer.value:
        lawyer = db.query(models.Lawyer).filter(models.Lawyer.user_id == current_user.user_id).first()
        if not lawyer:
            raise HTTPException(status_code=404, detail="Lawyer profile not found")
        return crud.get_appointments_for_lawyer(db, lawyer.lawyer_id, start_date, end_date, type)
    else:
        client = db.query(models.Client).filter(models.Client.user_id == current_user.user_id).first()
        if not client:
            raise HTTPException(status_code=404, detail="Client profile not found")
        return crud.get_appointments_for_client(db, client.client_id, start_date, end_date, type)

@router.get("/appointments/{appointment_id}", response_model=schemas.AppointmentDashboardSchema)
def get_appointment(
    appointment_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Get a specific appointment"""
    appointment = crud.get_appointment(db, appointment_id)
    if not appointment:
        raise HTTPException(status_code=404, detail="Appointment not found")
    
    # Check authorization
    if current_user.user_type == models.AccountType.lawyer.value:
        lawyer = db.query(models.Lawyer).filter(models.Lawyer.user_id == current_user.user_id).first()
        if not lawyer or appointment.lawyer_id != lawyer.lawyer_id:
            raise HTTPException(status_code=403, detail="Not authorized to view this appointment")
    else:
        client = db.query(models.Client).filter(models.Client.user_id == current_user.user_id).first()
        if not client or (appointment.client_id and appointment.client_id != client.client_id):
            raise HTTPException(status_code=403, detail="Not authorized to view this appointment")
    
    return appointment

@router.post("/appointments", response_model=schemas.AppointmentDashboardSchema)
def create_appointment(
    appointment: schemas.AppointmentCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Create a new appointment"""
    if current_user.user_type != models.AccountType.lawyer.value:
        raise HTTPException(status_code=403, detail="Only lawyers can create appointments")
    
    lawyer = db.query(models.Lawyer).filter(models.Lawyer.user_id == current_user.user_id).first()
    if not lawyer:
        raise HTTPException(status_code=404, detail="Lawyer profile not found")
    
    # Validate appointment time
    if appointment.start_date >= appointment.end_date:
        raise HTTPException(status_code=400, detail="End date must be after start date")
    
    return crud.create_appointment(db, appointment, lawyer.lawyer_id)

@router.put("/appointments/{appointment_id}", response_model=schemas.AppointmentDashboardSchema)
def update_appointment(
    appointment_id: int,
    appointment: schemas.AppointmentUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Update an appointment"""
    if current_user.user_type != models.AccountType.lawyer.value:
        raise HTTPException(status_code=403, detail="Only lawyers can update appointments")
    
    lawyer = db.query(models.Lawyer).filter(models.Lawyer.user_id == current_user.user_id).first()
    if not lawyer:
        raise HTTPException(status_code=404, detail="Lawyer profile not found")
    
    db_appointment = crud.get_appointment(db, appointment_id)
    if not db_appointment or db_appointment.lawyer_id != lawyer.lawyer_id:
        raise HTTPException(status_code=404, detail="Appointment not found or not authorized")
    
    return crud.update_appointment(db, appointment_id, appointment)

@router.delete("/appointments/{appointment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_appointment(
    appointment_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Delete an appointment"""
    if current_user.user_type != models.AccountType.lawyer.value:
        raise HTTPException(status_code=403, detail="Only lawyers can delete appointments")
    
    lawyer = db.query(models.Lawyer).filter(models.Lawyer.user_id == current_user.user_id).first()
    if not lawyer:
        raise HTTPException(status_code=404, detail="Lawyer profile not found")
    
    db_appointment = crud.get_appointment(db, appointment_id)
    if not db_appointment or db_appointment.lawyer_id != lawyer.lawyer_id:
        raise HTTPException(status_code=404, detail="Appointment not found or not authorized")
    
    crud.delete_appointment(db, appointment_id)
    return None

@router.get("/clients", response_model=List[schemas.ClientDashboardSchema])
def get_clients_for_lawyer(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Get clients for the current lawyer"""
    if current_user.user_type != models.AccountType.lawyer.value:
        raise HTTPException(status_code=403, detail="Only lawyers can access client list")
    
    lawyer = db.query(models.Lawyer).filter(models.Lawyer.user_id == current_user.user_id).first()
    if not lawyer:
        raise HTTPException(status_code=404, detail="Lawyer profile not found")
    
    return crud.get_clients_for_lawyer(db, lawyer.lawyer_id)