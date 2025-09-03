import logging
import traceback
from datetime import datetime, date
from typing import List, Optional
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func, or_

from . import models, schemas

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def handle_error(func):
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            logger.error(f"Error in {func.__name__}: {str(e)}")
            logger.error(traceback.format_exc())
            raise
    return wrapper

@handle_error
def create_case_activity(db: Session, activity_data: schemas.CaseActivityCreate, lawyer_id: int):
    db_activity = models.CaseActivity(
        case_id=activity_data.case_id,
        lawyer_id=lawyer_id,
        type=activity_data.type.value,
        title=activity_data.title,
        description=activity_data.description,
        activity_date=activity_data.activity_date,
        location=activity_data.location,
        notes=activity_data.notes,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    db.add(db_activity)
    db.commit()
    db.refresh(db_activity)
    return db_activity

@handle_error
def get_case_activity_by_id(db: Session, activity_id: int, lawyer_id: int):
    activity = db.query(models.CaseActivity).filter(
        models.CaseActivity.activity_id == activity_id,
        models.CaseActivity.lawyer_id == lawyer_id
    ).options(
        joinedload(models.CaseActivity.case)
    ).first()

    if not activity:
        return None
    
    return schemas.CaseActivitySchema(
        activity_id=activity.activity_id,
        case_id=activity.case_id,
        lawyer_id=activity.lawyer_id,
        type=activity.type.value,
        title=activity.title,
        description=activity.description,
        activity_date=activity.activity_date,
        location=activity.location,
        notes=activity.notes,
        created_at=activity.created_at,
        updated_at=activity.updated_at,
        case_title=activity.case.title if activity.case else "N/A",
        case_number=activity.case.case_number if activity.case else "N/A",
        case_status=activity.case.status if activity.case else "N/A"
    )

@handle_error
def get_all_case_activities_for_lawyer(
    db: Session, 
    lawyer_id: int, 
    case_id: Optional[int] = None,
    activity_type: Optional[models.CaseActivityType] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    search_term: Optional[str] = None,
    skip: int = 0, 
    limit: int = 100
) -> List[schemas.CaseActivitySchema]:
    query = db.query(models.CaseActivity).filter(
        models.CaseActivity.lawyer_id == lawyer_id
    ).options(
        joinedload(models.CaseActivity.case)
    )

    if case_id:
        query = query.filter(models.CaseActivity.case_id == case_id)
    if activity_type:
        query = query.filter(models.CaseActivity.type == activity_type.value)
    if start_date:
        query = query.filter(models.CaseActivity.activity_date >= start_date)
    if end_date:
        query = query.filter(models.CaseActivity.activity_date <= end_date)
    if search_term:
        search_pattern = f"%{search_term.lower()}%"
        query = query.filter(
            or_(
                func.lower(models.CaseActivity.title).like(search_pattern),
                func.lower(models.CaseActivity.description).like(search_pattern),
                func.lower(models.CaseActivity.location).like(search_pattern),
                func.lower(models.Case.title).like(search_pattern) # Search in case title
            )
        )

    activities = query.order_by(models.CaseActivity.activity_date.desc()).offset(skip).limit(limit).all()

    result = []
    for activity in activities:
        result.append(schemas.CaseActivitySchema(
            activity_id=activity.activity_id,
            case_id=activity.case_id,
            lawyer_id=activity.lawyer_id,
            type=activity.type.value,
            title=activity.title,
            description=activity.description,
            activity_date=activity.activity_date,
            location=activity.location,
            notes=activity.notes,
            created_at=activity.created_at,
            updated_at=activity.updated_at,
            case_title=activity.case.title if activity.case else "N/A",
            case_number=activity.case.case_number if activity.case else "N/A",
            case_status=activity.case.status if activity.case else "N/A"
        ))
    return result

@handle_error
def update_case_activity(db: Session, activity_id: int, lawyer_id: int, activity_update: schemas.CaseActivityCreate):
    db_activity = db.query(models.CaseActivity).filter(
        models.CaseActivity.activity_id == activity_id,
        models.CaseActivity.lawyer_id == lawyer_id
    ).first()

    if not db_activity:
        return None
    
    update_data = activity_update.dict(exclude_unset=True)
    if 'type' in update_data:
        update_data['type'] = update_data['type'].value

    for field, value in update_data.items():
        setattr(db_activity, field, value)
    
    db_activity.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(db_activity)
    return db_activity

@handle_error
def delete_case_activity(db: Session, activity_id: int, lawyer_id: int):
    db_activity = db.query(models.CaseActivity).filter(
        models.CaseActivity.activity_id == activity_id,
        models.CaseActivity.lawyer_id == lawyer_id
    ).first()

    if db_activity:
        db.delete(db_activity)
        db.commit()
        return {"message": "Case activity deleted successfully"}
    return {"message": "Case activity not found or you do not have access to it"}

@handle_error
def get_case_activity_counts(db: Session, lawyer_id: int):
    total_activities = db.query(models.CaseActivity).filter(
        models.CaseActivity.lawyer_id == lawyer_id
    ).count()

    upcoming_activities = db.query(models.CaseActivity).filter(
        models.CaseActivity.lawyer_id == lawyer_id,
        models.CaseActivity.activity_date >= datetime.utcnow()
    ).count()

    # Count of distinct cases with activities
    cases_with_activities = db.query(models.CaseActivity.case_id).filter(
        models.CaseActivity.lawyer_id == lawyer_id
    ).distinct().count()

    return {
        "total_activities": total_activities,
        "upcoming_activities": upcoming_activities,
        "cases_with_activities": cases_with_activities
    }
