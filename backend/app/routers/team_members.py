from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from .. import crud, models, schemas
from ..database import get_db
from ..routers.auth import get_current_user

router = APIRouter(
    prefix="/api/team-members",
    tags=["Team Members"],
)

@router.get("/", response_model=list[schemas.TeamMemberSchema])
def get_team_members(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Get all team members for the current lawyer"""
    if current_user.user_type != "lawyer":  # Using string comparison
        raise HTTPException(status_code=403, detail="Only lawyers can access team members")
    
    lawyer = db.query(models.Lawyer).filter(
        models.Lawyer.user_id == current_user.user_id
    ).first()
    
    if not lawyer:
        raise HTTPException(status_code=404, detail="Lawyer profile not found")
    
    return crud.get_team_members(db, lawyer.lawyer_id)

@router.delete("/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_team_member(
    member_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Delete a team member"""
    if current_user.user_type != "lawyer":
        raise HTTPException(status_code=403, detail="Only lawyers can delete team members")
    
    lawyer = db.query(models.Lawyer).filter(
        models.Lawyer.user_id == current_user.user_id
    ).first()
    
    if not lawyer:
        raise HTTPException(status_code=404, detail="Lawyer profile not found")
    
    db_member = crud.get_team_member(db, member_id)
    if not db_member or db_member.lawyer_id != lawyer.lawyer_id:
        raise HTTPException(status_code=404, detail="Team member not found or not authorized")
    
    crud.delete_team_member(db, member_id)
    return None
@router.post("/", response_model=schemas.TeamMemberSchema)
def create_team_members(
    member_data: schemas.TeamMemberCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Create a new team member"""
    if current_user.user_type != models.AccountType.lawyer.value:
        raise HTTPException(status_code=403, detail="Only lawyers can create team members")
    
    lawyer = db.query(models.Lawyer).filter(models.Lawyer.user_id == current_user.user_id).first()
    if not lawyer:
        raise HTTPException(status_code=404, detail="Lawyer profile not found")
    
    return crud.create_team_member(db, lawyer.lawyer_id, member_data)

@router.put("/{member_id}", response_model=schemas.TeamMemberSchema)
def update_team_members(
    member_id: int,
    member_data: schemas.TeamMemberUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Update a team member"""
    if current_user.user_type != models.AccountType.lawyer.value:
        raise HTTPException(status_code=403, detail="Only lawyers can update team members")
    
    lawyer = db.query(models.Lawyer).filter(models.Lawyer.user_id == current_user.user_id).first()
    if not lawyer:
        raise HTTPException(status_code=404, detail="Lawyer profile not found")
    
    db_member = crud.get_team_member(db, member_id)
    if not db_member or db_member.lawyer_id != lawyer.lawyer_id:
        raise HTTPException(status_code=404, detail="Team member not found or not authorized")
    
    return crud.update_team_member(db, member_id, member_data)

