import logging
import traceback
from typing import Dict, Any, Optional
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from passlib.context import CryptContext
import os
from jose import JWTError, jwt
from .. import crud, models, schemas
from ..database import get_db

logger = logging.getLogger(__name__)
SECRET_KEY = os.getenv("SECRET_KEY", "your_default_secret_key_change_this_in_production")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = 3000
RESET_TOKEN_EXPIRE_MINUTES = 15
router = APIRouter(
    prefix="/api/auth",
    tags=["Auth"],
)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/auth/login")
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
def get_password_hash(password: str):
    return pwd_context.hash(password)
def verify_password(plain_password: str, hashed_password: str):
    return pwd_context.verify(plain_password, hashed_password)
async def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_access_token(token)
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except Exception as e:
        logger.error(f"Token validation error: {e}")
        raise credentials_exception
    user = crud.get_user_by_email(db, email=email)
    print('user', user.user_type)
    if user is None:
        raise credentials_exception
    return user
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def decode_access_token(token: str):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Could not validate credentials: {str(e)}",
            headers={"WWW-Authenticate": "Bearer"},
        )

# Password reset tokens
def create_password_reset_token(email: str):
    to_encode = {"sub": email, "type": "reset"}
    expire = datetime.utcnow() + timedelta(minutes=RESET_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def verify_password_reset_token(token: str):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        token_type: str = payload.get("type")
        if email is None or token_type != "reset":
            return None
        return email
    except JWTError:
        return None

# Authentication functions
def authenticate_user(db: Session, email: str, password: str):
    user = crud.get_user_by_email(db, email=email)
    if not user or not verify_password(password, user.hashed_password):
        return False
    return user



async def get_current_active_user(current_user: schemas.User = Depends(get_current_user)):
    # Since our User model doesn't have is_active, we'll assume all users are active
    # In a real application, you might want to add an is_active field to the User model
    return current_user

async def get_current_lawyer(current_user: schemas.User = Depends(get_current_active_user), db: Session = Depends(get_db)):
    if current_user.user_type != "lawyer":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized as a lawyer")
    lawyer = db.query(models.Lawyer).filter(models.Lawyer.user_id == current_user.user_id).first()
    if not lawyer:
        raise HTTPException(status_code=404, detail="Lawyer profile not found")
    return lawyer

def get_user_profile_data(user: models.User, db: Session) -> Dict[str, Any]:
    """Get complete user profile data including lawyer/client specific info"""
    user_data = {
        "user_id": user.user_id,
        "email": user.email,
        "full_name": user.full_name,
        "name": user.full_name,  # For frontend compatibility
        "user_type": user.user_type,
        "account_type": user.user_type,  # Use user_type consistently
        "accountType": user.user_type,  # For frontend compatibility - use user_type
        "phone_number": user.phone_number,
        "created_at": user.created_at.isoformat() if user.created_at else None,
        "updated_at": user.updated_at.isoformat() if user.updated_at else None,
    }
    
    # Add lawyer-specific data if user is a lawyer
    if user.user_type == "lawyer":
        lawyer = db.query(models.Lawyer).filter(models.Lawyer.user_id == user.user_id).first()
        if lawyer:
            user_data.update({
                "lawyer_id": lawyer.lawyer_id,
                "bar_number": lawyer.bar_number,
                "specialization": lawyer.specialization,
                "years_of_experience": lawyer.years_of_experience,
                "verified": lawyer.verified
            })
    
    # Add client-specific data if user is a client
    elif user.user_type == "client":
        client = db.query(models.Client).filter(models.Client.user_id == user.user_id).first()
        if client:
            user_data.update({
                "client_id": client.client_id,
                "address": client.address,
                "phone_number": client.phone_number # Ensure phone number is picked from client if available
            })
    
    return user_data



@router.post("/signup", response_model=schemas.Token)
def signup(user_data: dict, db: Session = Depends(get_db)):
    """Register a new user"""
    try:
        # Check if user already exists
        db_user = crud.get_user_by_email(db, email=user_data.get("email"))
        if db_user:
            raise HTTPException(status_code=400, detail="Email already registered")
        
        # Create user schema with proper field mapping
        user_create = schemas.UserCreate(
            email=user_data.get("email"),
            password=user_data.get("password"),
            full_name=user_data.get("name"),  # Frontend sends "name", backend expects "full_name"
            user_type=user_data.get("accountType"),  # Frontend sends "accountType", backend expects "user_type"
            phone_number=user_data.get("phone")
        )
        
        # Create user
        user = crud.create_user(db=db, user=user_create)
        logger.info(f"User created successfully: {user.email} with type: {user.user_type}")
        
        # Create lawyer or client profile based on account type
        if user_data.get("accountType") == models.AccountType.lawyer:
            # Create lawyer profile
            lawyer_data = models.Lawyer(
                user_id=user.user_id,
                bar_number=user_data.get("barNumber") or f"BAR{user.user_id}",
                specialization=user_data.get("specialization"),
                years_of_experience=user_data.get("yearsOfExperience") or 0,
                verified=False
            )
            db.add(lawyer_data)
            db.commit()
            db.refresh(lawyer_data)
            logger.info(f"Lawyer profile created for user: {user.email}")
            
        elif user_data.get("accountType") == models.AccountType.client:
            # Create client profile
            client_data = models.Client(
                user_id=user.user_id,
                phone_number=user_data.get("phone"),
                address=user_data.get("address")
            )
            db.add(client_data)
            db.commit()
            db.refresh(client_data)
            logger.info(f"Client profile created for user: {user.email}")
        
        # Create access token
        access_token = create_access_token(data={"sub": user.email})
        
        # Get complete user profile data
        user_profile = get_user_profile_data(user, db)
        
        return {
            "access_token": access_token, 
            "token_type": "bearer",
            "user": user_profile
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Signup error: {str(e)}")
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail="Internal server error during signup")

@router.post("/login", response_model=schemas.Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """Login user with proper email validation and user type checking"""
    try:
        logger.info(f"Login attempt for email: {form_data.username}")
        
        # Authenticate user by email and password
        user = crud.authenticate_user(db, form_data.username, form_data.password)
        if not user:
            logger.warning(f"Failed login attempt for email: {form_data.username}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        logger.info(f"User authenticated successfully: {user.email} with type: {user.user_type}")
        
        # Update last login timestamp
        user.last_login = datetime.utcnow()
        db.commit()
        
        # Create access token
        access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"sub": user.email}, expires_delta=access_token_expires
        )
        
        # Get complete user profile data
        user_profile = get_user_profile_data(user, db)
        
        logger.info(f"Login successful for {user.email}, account type: {user.user_type}")
        logger.info(f"User profile data returned: {user_profile}")
        
        return {
            "access_token": access_token, 
            "token_type": "bearer",
            "user": user_profile
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Login error: {str(e)}")
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail="Internal server error during login")

@router.get("/users/me", response_model=schemas.User)
def read_users_me(current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get current user information with complete profile data"""
    try:
        user_profile = get_user_profile_data(current_user, db)        # Manually map fields for the User schema if they are not directly from DB model
        user_schema_data = {
            "user_id": user_profile.get("user_id"),
            "email": user_profile.get("email"),
            "full_name": user_profile.get("full_name"),
            "user_type": user_profile.get("user_type"),
            "phone_number": user_profile.get("phone_number"),
            "account_type": user_profile.get("account_type"),
            "created_at": user_profile.get("created_at"),
            "updated_at": user_profile.get("updated_at"),
            "name": user_profile.get("name"),
            "accountType": user_profile.get("accountType"),
            "phone": user_profile.get("phone_number"),
            "specialization": user_profile.get("specialization"),
            "yearsOfExperience": user_profile.get("years_of_experience"),
            "barNumber": user_profile.get("bar_number"),
            "address": user_profile.get("address"),
            "company": None # Assuming no company field in models, set to None or derive if available
        }
        return schemas.User(**user_schema_data)
    except Exception as e:
        logger.error(f"Error getting user profile: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get user profile")

@router.post("/forgot-password", response_model=schemas.Message)
def forgot_password(email_data: schemas.PasswordReset, db: Session = Depends(get_db)):
    """Request password reset"""
    token = crud.create_password_reset_token(db, email_data.email)
    if token:
        # In a real app, send email here
        # send_reset_email(email_data.email, token)
        logger.info(f"Password reset token generated for {email_data.email}: {token}")
    return {"message": "If the email is registered, a password reset link will be sent."}

@router.post("/reset-password", response_model=schemas.Message)
def reset_password(reset_data: schemas.PasswordResetConfirm, db: Session = Depends(get_db)):
    """Reset password with token"""
    user_id = crud.verify_reset_token(db, reset_data.token)
    if not user_id:
        raise HTTPException(status_code=400, detail="Invalid or expired token")
    success = crud.reset_password(db, user_id, reset_data.new_password)
    if not success:
        raise HTTPException(status_code=400, detail="Failed to reset password")
    return {"message": "Password reset successfully"}

@router.post("/refresh-token", response_model=schemas.Token)
def refresh_token(refresh_token: str, db: Session = Depends(get_db)):
    """Refresh access token"""
    user = crud.get_user_by_refresh_token(db, refresh_token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid refresh token")
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(data={"sub": user.email}, expires_delta=access_token_expires)
    
    # Get complete user profile data
    user_profile = get_user_profile_data(user, db)
    
    return {
        "access_token": access_token, 
        "token_type": "bearer",
        "user": user_profile
    }
