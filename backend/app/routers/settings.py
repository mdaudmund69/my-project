from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from .. import crud, models, schemas
from ..database import get_db
from .auth import get_current_user
from typing import Dict, Any

router = APIRouter(prefix="/api/settings", tags=["Settings"])

@router.put("/profile")
async def update_profile(
    profile_data: schemas.UserProfileUpdate,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update user profile information"""
    try:
        updated_user = crud.update_user_profile(
            db, 
            current_user.user_id, 
            {
                'name': profile_data.name,
                'email': profile_data.email,
                'phone': profile_data.phone,
                'address': profile_data.address if profile_data.address else None,
                'specialization': profile_data.specialization,
                'barNumber': profile_data.barNumber,
                'yearsOfExperience': profile_data.yearsOfExperience
            }
        )
        
        if not updated_user:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Return updated user data
        return {
            "user_id": updated_user.user_id,
            "email": updated_user.email,
            "full_name": updated_user.full_name,
            "name": updated_user.full_name,
            "user_type": updated_user.user_type,
            "accountType": updated_user.user_type,
            "phone_number": updated_user.phone_number,
            "created_at": updated_user.created_at,
            "updated_at": updated_user.updated_at
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update profile: {str(e)}")

@router.put("/password")
async def change_password(
    password_data: schemas.PasswordChange,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Change user password"""
    try:
        # Validate password confirmation
        if password_data.new_password != password_data.confirm_password:
            raise HTTPException(status_code=400, detail="New passwords do not match")
        
        # Validate password length
        if len(password_data.new_password) < 8:
            raise HTTPException(status_code=400, detail="Password must be at least 8 characters long")
        
        success = crud.change_user_password(
            db, 
            current_user.user_id, 
            password_data.current_password, 
            password_data.new_password
        )
        
        if not success:
            raise HTTPException(status_code=400, detail="Current password is incorrect")
        
        return {"message": "Password updated successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to change password: {str(e)}")

@router.get("/preferences")
async def get_user_preferences(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get user notification and appearance preferences"""
    try:
        settings = crud.get_user_settings(db, current_user.user_id)
        
        if not settings:
            # Return default settings
            return {
                "notification_settings": {
                    "email_notifications": True,
                    "push_notifications": True,
                    "case_updates": True,
                    "appointment_reminders": True,
                    "invoice_alerts": True,
                    "team_updates": False
                },
                "appearance_settings": {
                    "theme": "light",
                    "language": "en",
                    "timezone": "UTC-5",
                    "date_format": "MM/DD/YYYY"
                }
            }
        
        return {
            "notification_settings": settings.notification_settings or {},
            "appearance_settings": settings.appearance_settings or {}
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get preferences: {str(e)}")

@router.put("/preferences")
async def update_user_preferences(
    preferences: Dict[str, Any],
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update user notification and appearance preferences"""
    try:
        updated_settings = crud.update_user_settings(db, current_user.user_id, preferences)
        
        return {
            "message": "Preferences updated successfully",
            "settings": {
                "notification_settings": updated_settings.notification_settings,
                "appearance_settings": updated_settings.appearance_settings
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update preferences: {str(e)}")

@router.get("/profile")
async def get_user_profile(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get current user profile information"""
    try:
        # Get lawyer-specific information if user is a lawyer
        profile_data = {
            "user_id": current_user.user_id,
            "email": current_user.email,
            "name": current_user.full_name,
            "phone": current_user.phone_number,
            "created_at": current_user.created_at,
            "updated_at": current_user.updated_at
        }
        
        if current_user.user_type == "lawyer":
            lawyer = db.query(models.Lawyer).filter(models.Lawyer.user_id == current_user.user_id).first()
            if lawyer:
                profile_data.update({
                    "specialization": lawyer.specialization,
                    "barNumber": lawyer.bar_number,
                    "yearsOfExperience": lawyer.years_of_experience,
                    # Note: address field doesn't exist in Lawyer model, so we'll use None
                    "address": None
                })
        
        return profile_data
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get profile: {str(e)}") 