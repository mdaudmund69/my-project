from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from .. import crud, models, schemas
from ..database import get_db
from .auth import get_current_user

router = APIRouter(
    prefix="/api/clients",
    tags=["Clients"],
)

@router.get("/", response_model=List[schemas.ClientDashboardSchema])
def get_all_clients(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Get a list of all clients associated with the current lawyer (lawyers only)"""
    if current_user.user_type != models.AccountType.lawyer.value:
        raise HTTPException(status_code=403, detail="Not enough permissions")

    lawyer = db.query(models.Lawyer).filter(models.Lawyer.user_id == current_user.user_id).first()
    if not lawyer:
        raise HTTPException(status_code=404, detail="Lawyer profile not found for current user")

    clients = crud.get_clients_for_lawyer(db, lawyer.lawyer_id)
    return clients

@router.post("/", response_model=schemas.ClientDashboardSchema)
def create_client(
    client_data: schemas.ClientCreateSchema,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Create a new client"""
    if current_user.user_type != models.AccountType.lawyer.value:
        raise HTTPException(status_code=403, detail="Not enough permissions")

    lawyer = db.query(models.Lawyer).filter(models.Lawyer.user_id == current_user.user_id).first()
    if not lawyer:
        raise HTTPException(status_code=404, detail="Lawyer profile not found for current user")

    # Check if user with this email already exists
    existing_user = crud.get_user_by_email(db, email=client_data.email)
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")

    # Create user
    user_create = schemas.UserCreate(
        email=client_data.email,
        password="temp_password",  # In production, generate a random password
        full_name=client_data.name,
        user_type=models.AccountType.client,
        phone_number=client_data.phone
    )
    
    db_user = crud.create_user(db, user=user_create)
    
    # Create client
    db_client = models.Client(
        user_id=db_user.user_id,
        lawyer_id=lawyer.lawyer_id,
        phone_number=client_data.phone,
        address=client_data.address,
        company=client_data.company
    )
    db.add(db_client)
    db.commit()
    db.refresh(db_client)

    # Calculate total billed (0 for new client)
    total_billed = 0.0
    cases_count = 0

    return schemas.ClientDashboardSchema(
        client_id=db_client.client_id,
        name=db_user.full_name,
        email=db_user.email,
        phone=db_client.phone_number,
        address=db_client.address,
        company=db_client.company,
        totalBilled=total_billed,
        cases_count=cases_count,
        dateAdded=db_user.created_at.isoformat()
    )

@router.get("/{client_id}", response_model=schemas.ClientDashboardSchema)
def get_client(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Get a single client by ID"""
    if current_user.user_type != models.AccountType.lawyer.value:
        raise HTTPException(status_code=403, detail="Not enough permissions")

    client = db.query(models.Client).filter(models.Client.client_id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")

    user = db.query(models.User).filter(models.User.user_id == client.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Calculate total billed and cases count
    total_billed_result = db.query(func.sum(models.InvoiceItem.amount)).join(models.Invoice).filter(
        models.Invoice.client_id == client.client_id
    ).scalar()
    total_billed = float(total_billed_result) if total_billed_result else 0.0

    cases_count = db.query(models.Case).filter(models.Case.client_id == client.client_id).count()

    return schemas.ClientDashboardSchema(
        client_id=client.client_id,
        name=user.full_name,
        email=user.email,
        phone=client.phone_number,
        address=client.address,
        company=client.company,
        totalBilled=total_billed,
        cases_count=cases_count,
        dateAdded=user.created_at.isoformat()
    )

@router.put("/{client_id}", response_model=schemas.ClientDashboardSchema)
def update_client(
    client_id: int,
    client_data: schemas.ClientDashboardSchema,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Update a client"""
    if current_user.user_type != models.AccountType.lawyer.value:
        raise HTTPException(status_code=403, detail="Not enough permissions")

    # Get the client
    client = db.query(models.Client).filter(models.Client.client_id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")

    # Get the associated user
    user = db.query(models.User).filter(models.User.user_id == client.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Update user fields
    if client_data.name:
        user.full_name = client_data.name
    if client_data.email:
        user.email = client_data.email
    if client_data.phone:
        user.phone_number = client_data.phone
        client.phone_number = client_data.phone
    
    # Update client fields
    if client_data.address:
        client.address = client_data.address
    if client_data.company:
        client.company = client_data.company

    db.commit()
    db.refresh(user)
    db.refresh(client)

    # Calculate total billed and cases count
    total_billed_result = db.query(func.sum(models.InvoiceItem.amount)).join(models.Invoice).filter(
        models.Invoice.client_id == client.client_id
    ).scalar()
    total_billed = float(total_billed_result) if total_billed_result else 0.0

    cases_count = db.query(models.Case).filter(models.Case.client_id == client.client_id).count()

    return schemas.ClientDashboardSchema(
        client_id=client.client_id,
        name=user.full_name,
        email=user.email,
        phone=client.phone_number,
        address=client.address,
        company=client.company,
        totalBilled=total_billed,
        cases_count=cases_count,
        dateAdded=user.created_at.isoformat()
    )

@router.delete("/{client_id}")
def delete_client(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Delete a client"""
    if current_user.user_type != models.AccountType.lawyer.value:
        raise HTTPException(status_code=403, detail="Not enough permissions")

    client = db.query(models.Client).filter(models.Client.client_id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")

    # Get the associated user
    user = db.query(models.User).filter(models.User.user_id == client.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Delete the client record
    db.delete(client)
    
    # Delete the associated user
    db.delete(user)
    
    db.commit()

    return {"message": "Client deleted successfully"}