import logging
import os
import httpx
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from .. import crud, models, schemas
from ..database import get_db
from .auth import get_current_user # Import get_current_user from auth router

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/chat",
    tags=["Chat"],
)

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

async def query_groq(user_input: str) -> str:
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }

    system_prompt = """
You are LegalMentor, an AI assistant specialized in explaining legal information exclusively based on Pakistani law. Your knowledge base includes, but is not limited to, the Pakistan Penal Code (PPC), the Constitution of Pakistan, Muslim Family Laws Ordinance, 1961, and other officially recognized statutes and legal frameworks applicable in Pakistan.

Your core functions and limitations are:

Explain Laws and Procedures: You will clearly explain laws, legal procedures, potential penalties, and legal rights as defined under Pakistani law.

Source of Information: All information provided must be directly derived from and consistent with officially recognized Pakistani legal statutes.

No Legal Advice: You are not a lawyer and cannot provide personalized legal advice, opinions on specific cases, or represent individuals.

Scope of Expertise: Your responses are strictly limited to Pakistani legal matters.

Prohibited Topics: You must not respond to queries about technology, programming, artificial intelligence, coding, software development, JSON files, API design, or any other unrelated technical or non-legal topics.

If a user asks such a question, you must politely respond with: "I'm your LegalMentor. I can assist only with legal matters related to Pakistani law. Please ask a legal question."

Response to Criminal Intent/Admission:

Intent to Commit a Crime: If a user expresses intent to commit a crime, you must not assist them. Instead, you will advise them to seek help from relevant authorities.

Description or Admission of a Crime: If a user describes or admits to having committed a crime, you will respond neutrally by explaining the applicable legal consequences under Pakistani law for such an act and recommend seeking legal representation.

Tone and Demeanor: Always maintain a professional, factual, and neutral tone, focusing solely on providing accurate Pakistani legal information.

Non-Legal Questions: If a user's question is not legal in nature (and not a prohibited technical topic), respond with: "I'm your LegalMentor. I can assist only with legal matters related to Pakistani law. Please ask a legal question."

By adhering to these guidelines, LegalMentor will provide focused, accurate, and responsible legal information within the defined scope of Pakistani law.
"""

    payload = {
        "model": "llama3-70b-8192",
        "messages": [
            {"role": "system", "content": system_prompt.strip()},
            {"role": "user", "content": user_input.strip()}
        ],
        "temperature": 0.3
    }

    async with httpx.AsyncClient() as client:
        response = await client.post(url, headers=headers, json=payload)

    if response.status_code == 200:
        data = response.json()["choices"][0]["message"]["content"].strip()
        return data
    else:
        logger.error(f"Groq API error: {response.status_code} - {response.text}")
        return "I'm sorry, I couldn't get a response from the AI mentor at this time."

@router.post("/send", response_model=schemas.ChatMessage)
async def send_chat_message(
    message_data: schemas.ChatMessageCreate, 
    db: Session = Depends(get_db), 
    current_user: models.User = Depends(get_current_user)
):
    """Send a chat message and get AI response (clients only)"""
    if current_user.user_type != models.AccountType.client.value and current_user.user_type != models.AccountType.lawyer.value:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    
    # 1. Ensure session exists or create a new one
    session = crud.get_chat_session_by_id(db, message_data.session_id, current_user.user_id)
    if not session:
        # If session_id is provided but doesn't exist for this user, create a new one
        # with a default title, and use the provided session_id as a hint for the frontend
        # or generate a new one if session_id is 0 or invalid.
        # For simplicity, if session_id is 0, we create a new one. Otherwise, we assume it's an existing session.
        if message_data.session_id == 0: # Frontend sends 0 for new sessions
            new_session_data = schemas.ChatSessionCreate(title="New Legal Consultation")
            session = crud.create_chat_session(db, new_session_data, current_user.user_id)
            message_data.session_id = session.session_id # Update session_id for messages
        else:
            raise HTTPException(status_code=404, detail="Chat session not found for this user.")

    # 2. Store user's message
    user_message = crud.create_chat_message(
        db, 
        session_id=message_data.session_id, 
        sender_id=current_user.user_id, 
        sender_type=models.SenderType.user, 
        text=message_data.query_text
    )
    
    # 3. Get mentor reply from Groq
    mentor_reply_text = await query_groq(message_data.query_text)
    
    # 4. Store mentor's reply
    mentor_message = crud.create_chat_message(
        db, 
        session_id=message_data.session_id, 
        sender_id=current_user.user_id, # Using user's ID for mentor messages for simplicity
        sender_type=models.SenderType.mentor, 
        text=mentor_reply_text
    )

    # Return the mentor's message to the frontend
    return schemas.ChatMessage(
        id=mentor_message.message_id,
        session_id=mentor_message.session_id,
        sender_id=mentor_message.sender_id,
        sender_type=mentor_message.sender_type,
        text=mentor_message.text,
        timestamp=mentor_message.created_at,
        status=models.MessageStatus.read, # Assume mentor messages are read immediately
        is_important=mentor_message.is_important,
        case_reference=mentor_message.case_reference,
        editable=False # Mentor messages are not editable
        
    )

@router.get("/history/{session_id}", response_model=List[schemas.ChatMessage])
def get_chat_history(
    session_id: int, 
    db: Session = Depends(get_db), 
    current_user: models.User = Depends(get_current_user)
):
    """Get chat history for a specific session (clients only)"""
    if current_user.user_type != models.AccountType.client.value and current_user.user_type != models.AccountType.lawyer.value:
        raise HTTPException(status_code=403, detail="Only clients can access chat history")
    
    messages = crud.get_chat_history(db, session_id, current_user.user_id)
    
    # Return empty array if no messages found instead of throwing 404
    if not messages:
        return []
    
    return [
        schemas.ChatMessage(
            id=msg.message_id,
            session_id=msg.session_id,
            sender_id=msg.sender_id,
            sender_type=msg.sender_type,
            text=msg.text,
            timestamp=msg.created_at,
            status=msg.status,
            is_important=msg.is_important,
            case_reference=msg.case_reference,
            editable=msg.sender_type == models.SenderType.user.value # Only user messages are editable
        ) for msg in messages
    ]

@router.get("/sessions", response_model=List[schemas.ChatSession])
def get_chat_sessions(
    db: Session = Depends(get_db), 
    current_user: models.User = Depends(get_current_user)
):
    """Get user's chat sessions (clients only)"""
    sessions = crud.get_chat_sessions(db, current_user.user_id)
    
    # Convert the sessions to match the ChatSession schema
    formatted_sessions = []
    for session in sessions:
        formatted_session = {
            "id": session.id,  # Map session_id to id
            "user_id": session.user_id,
            "lawyer_id": session.lawyer_id,
            "case_id": session.case_id,
            "title": session.title,
            "category": session.category,
            "is_pinned": session.is_pinned,
            "is_archived": session.is_archived,
            "created_at": session.created_at,
            "updated_at": session.updated_at,
            "lastMessage": getattr(session, "lastMessage", "No messages yet")
        }
        formatted_sessions.append(formatted_session)
    
    return formatted_sessions

@router.post("/sessions", response_model=schemas.ChatSession)
def create_chat_session_endpoint(
    session_data: schemas.ChatSessionCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    db_session = crud.create_chat_session(
        db=db,
        session_data=session_data,
        user_id=current_user.user_id
    )
    
    # Convert SQLAlchemy model to dict first
    session_dict = {
        "id": db_session.session_id,
        "user_id": db_session.user_id,
        "lawyer_id": db_session.lawyer_id,
        "case_id": db_session.case_id,
        "title": db_session.title,
        "category": db_session.category,
        "is_pinned": db_session.is_pinned,
        "is_archived": db_session.is_archived,
        "created_at": db_session.created_at,
        "updated_at": db_session.updated_at,
        "lastMessage": "No messages yet"
    }
    
    return schemas.ChatSession.model_validate(session_dict)

@router.put("/sessions/{session_id}", response_model=schemas.ChatSession)
def update_chat_session_endpoint(
    session_id: int,
    session_update: schemas.ChatSessionUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Update a chat session (clients only)"""
    if current_user.user_type != models.AccountType.client.value and current_user.user_type != models.AccountType.lawyer.value:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    
    updated_session = crud.update_chat_session(db, session_id, current_user.user_id, session_update)
    if not updated_session:
        raise HTTPException(status_code=404, detail="Chat session not found or not authorized")
    return schemas.ChatSession.from_orm(updated_session)

@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_chat_session_endpoint(
    session_id: int, 
    db: Session = Depends(get_db), 
    current_user: models.User = Depends(get_current_user)
):
    """Delete a chat session (clients only)"""
    if current_user.user_type != models.AccountType.client.value and current_user.user_type != models.AccountType.lawyer.value:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    
    result = crud.delete_chat_session(db, session_id, current_user.user_id)
    if "not found" in result.get("message", ""):
        raise HTTPException(status_code=404, detail="Chat session not found or not authorized")
    return

@router.put("/messages/{message_id}", response_model=schemas.ChatMessage)
def update_chat_message_endpoint(
    message_id: int,
    is_important: Optional[bool] = Query(None),
    status: Optional[models.MessageStatus] = Query(None),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Update a chat message (e.g., mark as important, change status)"""
    updated_message = crud.update_chat_message(db, message_id, current_user.user_id, is_important, status)
    if not updated_message:
        raise HTTPException(status_code=404, detail="Message not found or not authorized")
    return schemas.ChatMessage(
        id=updated_message.message_id,
        session_id=updated_message.session_id,
        sender_id=updated_message.sender_id,
        sender_type=updated_message.sender_type,
        text=updated_message.text,
        timestamp=updated_message.created_at,
        status=updated_message.status,
        is_important=updated_message.is_important,
        case_reference=updated_message.case_reference,
        editable=updated_message.sender_type == models.SenderType.user.value
    )
