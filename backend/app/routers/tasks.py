from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from .. import crud, schemas, models
from ..database import get_db
from .auth import get_current_lawyer

router = APIRouter(
    prefix="/api/tasks",
    tags=["Tasks"],
)

@router.post("/", response_model=schemas.TaskSchema)
def create_task(
    task: schemas.TaskCreate,
    db: Session = Depends(get_db),
    current_lawyer: models.Lawyer = Depends(get_current_lawyer)
):
    return crud.create_task(db=db, task_data=task, lawyer_id=current_lawyer.lawyer_id)

@router.get("/", response_model=List[schemas.TaskSchema])
def read_tasks(
    status: Optional[str] = None,
    case_id: Optional[int] = None,
    is_private: Optional[bool] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_lawyer: models.Lawyer = Depends(get_current_lawyer)
):
    tasks = crud.get_tasks_for_lawyer(
        db=db,
        lawyer_id=current_lawyer.lawyer_id,
        status_filter=status,
        case_id=case_id,
        is_private=is_private,
        start_date=start_date,
        end_date=end_date,
        skip=skip,
        limit=limit
    )
    return tasks

@router.get("/{task_id}", response_model=schemas.TaskSchema)
def read_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_lawyer: models.Lawyer = Depends(get_current_lawyer)
):
    task = crud.get_task(db=db, task_id=task_id, lawyer_id=current_lawyer.lawyer_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return task

@router.put("/{task_id}", response_model=schemas.TaskSchema)
def update_task(
    task_id: int,
    task: schemas.TaskUpdate,
    db: Session = Depends(get_db),
    current_lawyer: models.Lawyer = Depends(get_current_lawyer)
):
    db_task = crud.update_task(db=db, task_id=task_id, lawyer_id=current_lawyer.lawyer_id, task_data=task)
    if db_task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return db_task

@router.delete("/{task_id}", response_model=schemas.Message)
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_lawyer: models.Lawyer = Depends(get_current_lawyer)
):
    success = crud.delete_task(db=db, task_id=task_id, lawyer_id=current_lawyer.lawyer_id)
    if not success:
        raise HTTPException(status_code=404, detail="Task not found")
    return {"message": "Task deleted successfully"}