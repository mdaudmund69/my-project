from datetime import datetime, timedelta
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..routers.auth import get_current_user

router = APIRouter(
    prefix="/api/notifications",
    tags=["Notifications"],
)

@router.get("/", response_model=List[schemas.Notification])
def get_notifications(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Get all notifications for the current user"""
    # In a real app, you would query the database for user's notifications
    # This is a mock implementation that returns sample notifications
    
    mock_notifications = [
        {
            "id": "1",
            "title": "New Appointment Scheduled",
            "message": "You have a new meeting with John Doe tomorrow at 10:00 AM",
            "type": "info",
            "read": False,
            "createdAt": (datetime.utcnow() - timedelta(hours=2)).isoformat(),
            "actionUrl": "/calendar"
        },
        {
            "id": "2",
            "title": "Case Update",
            "message": "The hearing for Case #12345 has been rescheduled",
            "type": "warning",
            "read": False,
            "createdAt": (datetime.utcnow() - timedelta(days=1)).isoformat(),
            "actionUrl": "/cases/12345"
        }
    ]
    
    return mock_notifications

@router.put("/{notification_id}/read")
def mark_notification_as_read(
    notification_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Mark a specific notification as read"""
    # In a real app, you would update the notification in the database
    # This is a mock implementation that always returns success
    
    return {"message": "Notification marked as read"}

@router.put("/read-all")
def mark_all_notifications_as_read(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Mark all notifications as read for the current user"""
    # In a real app, you would update all notifications for the user in the database
    # This is a mock implementation that always returns success
    
    return {"message": "All notifications marked as read"}