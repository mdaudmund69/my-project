from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app import crud, models, schemas, auth
from app.database import get_db

router = APIRouter(prefix="/api/contact", tags=["contact"])

@router.post("/", response_model=schemas.Contact)
def create_contact(
    contact: schemas.ContactCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user_optional)
):
    user_id = current_user.user_id if current_user else None
    return crud.create_contact(db, contact, user_id)

# Add this function to auth.py
"""
async def get_current_user_optional(
    token: str = Depends(oauth2_scheme_optional), 
    db: Session = Depends(get_db)
):
    if not token:
        return None
    
    try:
        payload = auth.decode_access_token(token)
        email: str = payload.get("sub")
        if email is None:
            return None
    except:
        return None
    
    user = crud.get_user_by_email(db, email=email)
    return user

# And add this to auth.py
oauth2_scheme_optional = OAuth2PasswordBearerOptional(tokenUrl="api/auth/login")

# OAuth2PasswordBearerOptional class (add to auth.py)
class OAuth2PasswordBearerOptional(OAuth2PasswordBearer):
    async def __call__(self, request: Request) -> Optional[str]:
        try:
            return await super().__call__(request)
        except HTTPException:
            return None
"""
