import logging
import traceback
from datetime import datetime, timedelta, date
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func, or_
from fastapi import HTTPException
from . import models, schemas
from app.routers.auth import get_password_hash, verify_password, verify_password_reset_token
from typing import Optional
from sqlalchemy.orm import joinedload
from sqlalchemy.orm import Session, joinedload

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def safe_case_dict(case_obj):
    """Safely convert Case SQLAlchemy object to dict, handling None values"""
    if case_obj is None:
        return None
    return {
        'case_id': case_obj.case_id,
        'title': case_obj.title,
        'case_number': case_obj.case_number,
        'status': case_obj.status,
        'priority': case_obj.priority,
        'court': case_obj.court,
        'created_at': case_obj.created_at,
        'updated_at': case_obj.updated_at
    }

def handle_error(func):
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            logger.error(f"Error in {func.__name__}: {str(e)}")
            logger.error(traceback.format_exc())
            raise
    return wrapper

# ====================
# USER OPERATIONS
# ====================

@handle_error
def get_user(db: Session, user_id: int):
    return db.query(models.User).filter(models.User.user_id == user_id).first()

@handle_error
def get_user_by_email(db: Session, email: str):
    return db.query(models.User).filter(models.User.email == email).first()

@handle_error
def get_users(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.User).offset(skip).limit(limit).all()

@handle_error
def create_user(db: Session, user: schemas.UserCreate):
    hashed_password = get_password_hash(user.password)
    print(hashed_password)
    db_user = models.User(
        email=user.email,
        password_hash=hashed_password,
        full_name=user.full_name,
        user_type=user.user_type.value, # Store enum value as string
        account_type=user.user_type.value,  # Set account_type to match user_type
        phone_number=user.phone_number,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

@handle_error
def update_user(db: Session, user_id: int, user_update: schemas.UserUpdate):
    db_user = db.query(models.User).filter(models.User.user_id == user_id).first()
    if not db_user:
        return None
    
    update_data = user_update.dict(exclude_unset=True)
    if 'password' in update_data:
        update_data['password_hash'] = get_password_hash(update_data.pop('password'))
    
    # If user_type is being updated, also update account_type
    if 'user_type' in update_data:
        update_data['user_type'] = update_data['user_type'].value # Store enum value as string
        update_data['account_type'] = update_data['user_type']
    
    for field, value in update_data.items():
        setattr(db_user, field, value)
    
    db_user.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(db_user)
    return db_user

@handle_error
def delete_user(db: Session, user_id: int):
    db_user = db.query(models.User).filter(models.User.user_id == user_id).first()
    if db_user:
        db.delete(db_user)
        db.commit()
        return {"message": "User deleted successfully"}
    return {"message": "User not found"}

@handle_error
def authenticate_user(db: Session, email: str, password: str):
    user = get_user_by_email(db, email)
    if not user or not verify_password(password, user.password_hash):
        return False
    return user

@handle_error
def get_user_by_refresh_token(db: Session, refresh_token: str):
    return db.query(models.User).filter(models.User.remember_token == refresh_token).first()

# ====================
# CHAT OPERATIONS
# ====================

@handle_error
def create_chat_session(db: Session, session_data: schemas.ChatSessionCreate, user_id: int, lawyer_id: Optional[int] = None, case_id: Optional[int] = None):
    db_session = models.ChatSession(
        user_id=user_id,
        lawyer_id=lawyer_id,
        case_id=case_id,
        title=session_data.title,
        category=session_data.category.value, # Store enum value as string
        is_pinned=session_data.is_pinned,
        is_archived=session_data.is_archived,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    db.add(db_session)
    db.commit()
    db.refresh(db_session)
    
    return db_session

@handle_error
def get_chat_session_by_id(db: Session, session_id: int, user_id: int):
    return db.query(models.ChatSession).filter(
        models.ChatSession.session_id == session_id,
        models.ChatSession.user_id == user_id
    ).first()

@handle_error
def update_chat_session(db: Session, session_id: int, user_id: int, session_update: schemas.ChatSessionUpdate):
    db_session = get_chat_session_by_id(db, session_id, user_id)
    if not db_session:
        return None
    
    update_data = session_update.dict(exclude_unset=True)
    if 'category' in update_data:
        update_data['category'] = update_data['category'].value # Store enum value as string

    for field, value in update_data.items():
        setattr(db_session, field, value)
    
    db_session.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(db_session)
    return db_session

@handle_error
def create_chat_message(db: Session, session_id: int, sender_id: int, sender_type: models.SenderType, text: str, is_important: bool = False, case_reference: Optional[str] = None):
    now = datetime.utcnow()
    db_message = models.ChatMessage(
        session_id=session_id,
        sender_type=sender_type.value, # Store enum value as string
        sender_id=sender_id,
        text=text,
        status=models.MessageStatus.sent.value, # Default status
        is_important=is_important,
        case_reference=case_reference,
        created_at=now,
        updated_at=now
    )
    db.add(db_message)
    db.commit()
    db.refresh(db_message)

    # Update session's updated_at
    db_session = db.query(models.ChatSession).filter(models.ChatSession.session_id == session_id).first()
    if db_session:
        db_session.updated_at = now
        db.commit()
    
    return db_message

@handle_error
def update_chat_message(db: Session, message_id: int, user_id: int, is_important: Optional[bool] = None, status: Optional[models.MessageStatus] = None):
    db_message = db.query(models.ChatMessage).filter(
        models.ChatMessage.message_id == message_id,
        models.ChatMessage.sender_id == user_id # Assuming user can only update their own messages or messages in their session
    ).first()
    
    if not db_message:
        return None
    
    if is_important is not None:
        db_message.is_important = is_important
    if status is not None:
        db_message.status = status.value # Store enum value as string
    
    db_message.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(db_message)
    return db_message

@handle_error
def get_chat_history(db: Session, session_id: int, user_id: int):
    messages = db.query(models.ChatMessage).filter(
        models.ChatMessage.session_id == session_id
    ).order_by(models.ChatMessage.created_at.asc()).all()
    
    # Ensure the session belongs to the user
    session = db.query(models.ChatSession).filter(
        models.ChatSession.session_id == session_id,
        models.ChatSession.user_id == user_id
    ).first()
    if not session:
        return [] # Or raise HTTPException
    
    return messages

@handle_error
def get_chat_sessions(db: Session, user_id: int):
    sessions = db.query(models.ChatSession).filter(
        models.ChatSession.user_id == user_id
    ).order_by(models.ChatSession.is_pinned.desc(), models.ChatSession.updated_at.desc()).all()
    
    result_sessions = []
    for session in sessions:
        last_message = db.query(models.ChatMessage).filter(
            models.ChatMessage.session_id == session.session_id
        ).order_by(models.ChatMessage.created_at.desc()).first()
        
        result_sessions.append(schemas.ChatSession(
            id=session.session_id,  # Changed from 'id'
            user_id=session.user_id,
            lawyer_id=session.lawyer_id,
            case_id=session.case_id,
            title=session.title,
            category=session.category,
            is_pinned=session.is_pinned,
            is_archived=session.is_archived,
            created_at=session.created_at,
            updated_at=session.updated_at,
            lastMessage=last_message.text if last_message else "No messages yet"
        ))
    return result_sessions

@handle_error
def delete_chat_session(db: Session, session_id: int, user_id: int):
    # Find all messages in the session and delete them first
    messages = db.query(models.ChatMessage).filter(
        models.ChatMessage.session_id == session_id
    ).all()
    
    for message in messages:
        db.delete(message)
    
    # Then delete the session
    db_session = db.query(models.ChatSession).filter(
        models.ChatSession.session_id == session_id, 
        models.ChatSession.user_id == user_id
    ).first()
    
    if db_session:
        db.delete(db_session)
        db.commit()
        return {"message": "Chat session deleted successfully"}
    return {"message": "Chat session not found"}

# ====================
# PASSWORD RESET OPERATIONS
# ====================

@handle_error
def create_password_reset_token(db: Session, email: str):
    user = get_user_by_email(db, email)
    if not user:
        return None
    
    token = auth.create_password_reset_token(email)
    return token

@handle_error
def verify_reset_token(db: Session, token: str):
    email = verify_password_reset_token(token)
    if not email:
        return None
    
    user = get_user_by_email(db, email)
    if not user:
        return None
    
    return user.user_id

@handle_error
def reset_password(db: Session, user_id: int, new_password: str):
    user = get_user(db, user_id)
    if not user:
        return False
    
    hashed_password = get_password_hash(new_password)
    user.password_hash = hashed_password
    user.updated_at = datetime.utcnow()
    
    db.commit()
    return True

# ====================
# DASHBOARD OPERATIONS
# ====================

@handle_error
def get_dashboard_stats(db: Session, lawyer_id: int):
    # Active Cases
    active_cases_count = db.query(models.Case).filter(
        models.Case.lawyer_id == lawyer_id,
        models.Case.status == 'active'
    ).count()

    # Total Clients (clients associated with this lawyer's cases)
    total_clients_count = db.query(models.Client).join(models.Case).filter(
        models.Case.lawyer_id == lawyer_id
    ).distinct(models.Client.client_id).count()

    # Upcoming Appointments
    now = datetime.utcnow()
    upcoming_appointments_count = db.query(models.Appointment).filter(
        models.Appointment.lawyer_id == lawyer_id,
        models.Appointment.start_date > now,
        models.Appointment.status == models.AppointmentStatus.scheduled
    ).count()

    # Total Revenue (sum of all invoice items for this lawyer)
    total_revenue_result = db.query(func.sum(models.InvoiceItem.amount)).join(models.Invoice).filter(
        models.Invoice.lawyer_id == lawyer_id
    ).scalar()
    total_revenue = float(total_revenue_result) if total_revenue_result else 0.0

    # Outstanding Revenue (sum of invoice items for unpaid/draft/sent/overdue invoices)
    outstanding_revenue_result = db.query(func.sum(models.InvoiceItem.amount)).join(models.Invoice).filter(
        models.Invoice.lawyer_id == lawyer_id,
        models.Invoice.status.in_([models.InvoiceStatus.draft, models.InvoiceStatus.sent, models.InvoiceStatus.overdue])
    ).scalar()
    outstanding_revenue = float(outstanding_revenue_result) if outstanding_revenue_result else 0.0

    # Recent Activities (last 10 activities, combining CaseActivity, Appointment, and Document)
    recent_activities = []

    # Case Activities
    case_activities = db.query(models.CaseActivity).filter(
        models.CaseActivity.lawyer_id == lawyer_id
    ).order_by(models.CaseActivity.activity_date.desc()).limit(5).all() # Limit to 5 for balance
    for activity in case_activities:
        activity_type_map = {
            models.CaseActivityType.hearing: "case",
            models.CaseActivityType.filing: "case",
            models.CaseActivityType.meeting: "meeting",
            models.CaseActivityType.deadline: "case",
        }
        recent_activities.append(schemas.RecentActivitySchema(
            id=activity.activity_id,
            type=activity_type_map.get(activity.type, "case"),
            action=f"{activity.type.value.capitalize()} for Case: {activity.title}", # Use activity.title
            info=activity.description or activity.title,
            time=activity.activity_date.isoformat()
        ))

    # Appointments
    appointments = db.query(models.Appointment).filter(
        models.Appointment.lawyer_id == lawyer_id
    ).options(
        joinedload(models.Appointment.client).joinedload(models.Client.user)
    ).order_by(models.Appointment.start_date.desc()).limit(5).all() # Limit to 5 for balance
    for apt in appointments:
        apt_type_map = {
            models.AppointmentType.meeting: "meeting",
            models.AppointmentType.court: "court",
            models.AppointmentType.call: "meeting",
            models.AppointmentType.consultation: "meeting",
        }
        client_name = apt.client.user.full_name if apt.client and apt.client.user else "N/A"
        recent_activities.append(schemas.RecentActivitySchema(
            id=apt.appointment_id,
            type=apt_type_map.get(apt.type, "meeting"),
            action=f"{apt.type.value.capitalize()} with {client_name}",
            info=apt.description or apt.title,
            time=apt.start_date.isoformat()
        ))
    
    # Documents (uploaded by this lawyer's user_id)
    lawyer_user_id = db.query(models.Lawyer.user_id).filter(models.Lawyer.lawyer_id == lawyer_id).scalar()
    if lawyer_user_id:
        documents = db.query(models.Document).filter(
            models.Document.uploaded_by == lawyer_user_id
        ).order_by(models.Document.created_at.desc()).limit(5).all()
        for doc in documents:
            recent_activities.append(schemas.RecentActivitySchema(
                id=doc.document_id,
                type="document",
                action=f"Document uploaded: {doc.title}",
                info=doc.description or doc.file_type,
                time=doc.created_at.isoformat()
            ))

    # Sort all activities by time and take the latest 10
    recent_activities.sort(key=lambda x: datetime.fromisoformat(x.time), reverse=True)
    recent_activities = recent_activities[:10]


    return schemas.DashboardStatsSchema(
        activeCases=active_cases_count,
        totalClients=total_clients_count,
        upcomingAppointments=upcoming_appointments_count,
        totalRevenue=total_revenue,
        outstandingRevenue=outstanding_revenue,
        recentActivities=recent_activities
    )

@handle_error
def get_cases_for_dashboard(db: Session, lawyer_id: int, skip: int = 0, limit: int = 5):
    cases = db.query(models.Case).filter(
        models.Case.lawyer_id == lawyer_id
    ).options(
        joinedload(models.Case.client).joinedload(models.Client.user),
        joinedload(models.Case.lawyer).joinedload(models.Lawyer.user)
    ).order_by(models.Case.updated_at.desc()).offset(skip).limit(limit).all()

    result_cases = []
    for case in cases:
        client_name = case.client.user.full_name if case.client and case.client.user else "N/A"
        client_email = case.client.user.email if case.client and case.client.user else "N/A"
        client_phone = case.client.phone_number if case.client else None
        client_address = case.client.address if case.client else None
        client_company = case.client.company if hasattr(case.client, 'company') else None

        # Handle null case_number
        case_number = case.case_number if case.case_number else "N/A"

        # Calculate total billed amount for the case
        total_billed_result = db.query(func.sum(models.InvoiceItem.amount)).join(models.Invoice).filter(
            models.Invoice.case_id == case.case_id
        ).scalar()
        total_billed = float(total_billed_result) if total_billed_result else 0.0

        # Get hourly rate and total hours
        hourly_rate = 150.0  # Default or fetch from profile
        total_hours = db.query(func.sum(models.TimeEntry.hours)).filter(
            models.TimeEntry.case_id == case.case_id
        ).scalar()
        total_hours = float(total_hours) if total_hours else 0.0

        # Find next hearing date
        next_hearing_activity = db.query(models.CaseActivity.activity_date).filter(
            models.CaseActivity.case_id == case.case_id,
            models.CaseActivity.activity_date > datetime.utcnow(),
            models.CaseActivity.type.in_([models.CaseActivityType.hearing, models.CaseActivityType.deadline])
        ).order_by(models.CaseActivity.activity_date.asc()).first()
        
        next_court_appointment = db.query(models.Appointment.start_date).filter(
            models.Appointment.case_id == case.case_id,
            models.Appointment.start_date > datetime.utcnow(),
            models.Appointment.type == models.AppointmentType.court
        ).order_by(models.Appointment.start_date.asc()).first()

        final_next_hearing = None
        if next_hearing_activity and next_court_appointment:
            final_next_hearing = min(next_hearing_activity[0], next_court_appointment[0])
        elif next_hearing_activity:
            final_next_hearing = next_hearing_activity[0]
        elif next_court_appointment:
            final_next_hearing = next_court_appointment[0]

        result_cases.append(schemas.CaseDashboardSchema(
            case_id=case.case_id,
            title=case.title,
            case_number=case_number,  # Use the handled case_number
            priority=case.priority.value if case.priority else 'medium',
            client=schemas.ClientDashboardSchema(
                client_id=case.client.client_id if case.client else 0,
                name=client_name,
                email=client_email,
                totalBilled=total_billed,
                cases_count=db.query(models.Case).filter(models.Case.client_id == case.client.client_id).count() if case.client else 0,
                phone=client_phone,
                address=client_address,
                company=client_company
            ),
            court=case.court.value,
            updated_at=case.updated_at,
            nextHearing=final_next_hearing,
            status=case.status,
            billingInfo=schemas.CaseBillingInfoSchema(
                totalAmount=total_billed,
                hourlyRate=hourly_rate,
                totalHours=total_hours
            )
        ))
    return result_cases

@handle_error
def get_upcoming_appointments(db: Session, lawyer_id: int, skip: int = 0, limit: int = 5):
    now = datetime.utcnow()
    appointments = db.query(models.Appointment).filter(
        models.Appointment.lawyer_id == lawyer_id,
        models.Appointment.start_date > now
    ).options(
        joinedload(models.Appointment.attendees),
        joinedload(models.Appointment.client).joinedload(models.Client.user) # Load client user for potential use
    ).order_by(models.Appointment.start_date.asc()).offset(skip).limit(limit).all()

    result_appointments = []
    for apt in appointments:
        attendees_count = len(apt.attendees) if apt.attendees else 0
        attendee_names = []
        for attendee in apt.attendees:
            if attendee.team_member and attendee.team_member.user:
                attendee_names.append(attendee.team_member.user.full_name)
            elif attendee.client and attendee.client.user:
                attendee_names.append(attendee.client.user.full_name)
            elif attendee.name:
                attendee_names.append(attendee.name)

        result_appointments.append(schemas.AppointmentDashboardSchema(
            appointment_id=apt.appointment_id,
            title=apt.title,
            type=apt.type.value, # Enum to string
            start_date=apt.start_date,
            description=apt.description,
            location=apt.location,
            attendees_count=attendees_count,
            status=apt.status.value, # Enum to string
            attendees=attendee_names
        ))
    return result_appointments

@handle_error
def get_clients_for_dashboard(db: Session, lawyer_id: int, skip: int = 0, limit: int = 3):
    # Get clients associated with this lawyer
    clients = db.query(models.Client).filter(
        models.Client.lawyer_id == lawyer_id
    ).options(
        joinedload(models.Client.user)
    ).order_by(
        models.Client.created_at.desc()
    ).offset(skip).limit(limit).all()

    result_clients = []
    for client in clients:
        # Calculate total billed amount for the client
        total_billed_result = db.query(func.sum(models.InvoiceItem.amount)).join(models.Invoice).filter(
            models.Invoice.client_id == client.client_id
        ).scalar()
        total_billed = float(total_billed_result) if total_billed_result else 0.0

        # Count cases for the client
        cases_count = db.query(models.Case).filter(models.Case.client_id == client.client_id).count()

        result_clients.append(schemas.ClientDashboardSchema(
            client_id=client.client_id,
            name=client.user.full_name if client.user.full_name else "N/A",
            email=client.user.email if client.user else "N/A",
            totalBilled=total_billed,
            cases_count=cases_count,
            phone=client.phone_number,
            address=client.address,
            company=client.company if hasattr(client, 'company') else None
        ))
    return result_clients

# ====================
# CASE OPERATIONS
# ====================

@handle_error
def create_case(db: Session, case: schemas.CaseCreate, lawyer_id: int):
    db_case = models.Case(
        lawyer_id=lawyer_id,
        client_id=case.client_id,
        court=case.court, # Store enum value as string
        case_number=case.caseNumber,
        title=case.title,
        description=case.description,
        priority=case.priority if case.priority else None, # Store enum value as string
        year=case.year,
        date_of_filing=case.dateOfFiling,
        court_hall=case.courtHall,
        floor_no=case.floorNo,
        classification=case.classification,
        before_judge=case.beforeJudge,
        referred_by=case.referredBy,
        section_category=case.sectionCategory,
        under_acts=case.underActs,
        under_sections=case.underSections,
        fir_police_station=case.firPoliceStation,
        fir_number=case.firNumber,
        fir_year=case.firYear,
        is_affidavit_filed=case.isAffidavitFiled.value, # Store enum value as string
        status='active', # Default status for new cases
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    db.add(db_case)
    db.commit()
    db.refresh(db_case)
    return db_case

@handle_error
def update_case(db: Session, case_id: int, case_data: schemas.CaseUpdate, lawyer_id: int):
    # First check if case exists and belongs to the lawyer
    db_case = db.query(models.Case).filter(
        models.Case.case_id == case_id,
        models.Case.lawyer_id == lawyer_id
    ).first()
    
    if not db_case:
        return None
    
    # Update only the fields that are provided
    if case_data.title is not None:
        db_case.title = case_data.title
    if case_data.description is not None:
        db_case.description = case_data.description
    if case_data.court is not None:
        db_case.court = case_data.court
    if case_data.case_number is not None:
        db_case.case_number = case_data.case_number
    if case_data.priority is not None:
        db_case.priority = case_data.priority
    if case_data.status is not None:
        db_case.status = case_data.status
    if case_data.before_judge is not None:
        db_case.before_judge = case_data.before_judge
    if case_data.referred_by is not None:
        db_case.referred_by = case_data.referred_by
    if case_data.section_category is not None:
        db_case.section_category = case_data.section_category
    if case_data.under_acts is not None:
        db_case.under_acts = case_data.under_acts
    if case_data.under_sections is not None:
        db_case.under_sections = case_data.under_sections
    if case_data.fir_police_station is not None:
        db_case.fir_police_station = case_data.fir_police_station
    if case_data.fir_number is not None:
        db_case.fir_number = case_data.fir_number
    if case_data.fir_year is not None:
        db_case.fir_year = case_data.fir_year
    if case_data.is_affidavit_filed is not None:
        db_case.is_affidavit_filed = case_data.is_affidavit_filed
    if case_data.court_hall is not None:
        db_case.court_hall = case_data.court_hall
    if case_data.floor_no is not None:
        db_case.floor_no = case_data.floor_no
    if case_data.classification is not None:
        db_case.classification = case_data.classification
    if case_data.year is not None:
        db_case.year = case_data.year
    if case_data.date_of_filing is not None:
        # Convert string to date if needed
        if isinstance(case_data.date_of_filing, str):
            try:
                db_case.date_of_filing = datetime.strptime(case_data.date_of_filing, "%Y-%m-%d").date()
            except ValueError:
                # If date parsing fails, store as string or skip
                pass
        else:
            db_case.date_of_filing = case_data.date_of_filing
    
    # Update the updated_at timestamp
    db_case.updated_at = datetime.utcnow()
    
    db.commit()
    db.refresh(db_case)
    
    # Return the updated case using the same format as get_case_by_id
    return get_case_by_id(db, case_id, lawyer_id)

# Invoice CRUD Functions
@handle_error
def get_invoices_for_lawyer(db: Session, lawyer_id: int):
    """Get all invoices for a lawyer"""
    invoices = db.query(models.Invoice).filter(
        models.Invoice.lawyer_id == lawyer_id
    ).options(
        joinedload(models.Invoice.client).joinedload(models.Client.user),
        joinedload(models.Invoice.case),
        joinedload(models.Invoice.items)
    ).all()

    result = []
    for invoice in invoices:
        client_name = invoice.client.user.full_name if invoice.client and invoice.client.user else "N/A"
        case_title = invoice.case.title if invoice.case else None
        
        result.append(schemas.InvoiceSchema(
            invoice_id=invoice.invoice_id,
            lawyer_id=invoice.lawyer_id,
            client_id=invoice.client_id,
            case_id=invoice.case_id,
            invoice_number=invoice.invoice_number,
            issue_date=invoice.issue_date,
            due_date=invoice.due_date,
            status=invoice.status,
            notes=invoice.notes,
            created_at=invoice.created_at,
            updated_at=invoice.updated_at,
            items=[
                schemas.InvoiceItemSchema(
                    item_id=item.item_id,
                    invoice_id=item.invoice_id,
                    description=item.description,
                    quantity=item.quantity,
                    rate=float(item.rate),
                    amount=float(item.amount),
                    created_at=item.created_at
                ) for item in invoice.items
            ],
            client_name=client_name,
            case_title=case_title
        ))
    
    return result

@handle_error
def create_invoice(db: Session, invoice_data: schemas.InvoiceCreate, lawyer_id: int):
    """Create a new invoice"""
    # Generate invoice number
    invoice_number = f"INV-{datetime.utcnow().strftime('%Y%m%d')}-{db.query(models.Invoice).filter(
        models.Invoice.lawyer_id == lawyer_id
    ).count() + 1:03d}"
    
    # Parse due date
    due_date = datetime.strptime(invoice_data.dueDate, "%Y-%m-%d").date()
    
    # Create invoice
    db_invoice = models.Invoice(
        lawyer_id=lawyer_id,
        client_id=int(invoice_data.clientId),
        case_id=int(invoice_data.caseId) if invoice_data.caseId else None,
        invoice_number=invoice_number,
        issue_date=datetime.utcnow().date(),
        due_date=due_date,
        status=models.InvoiceStatus.draft,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    
    db.add(db_invoice)
    db.flush()  # Get the invoice_id
    
    # Create invoice items
    for item_data in invoice_data.items:
        db_item = models.InvoiceItem(
            invoice_id=db_invoice.invoice_id,
            description=item_data.description,
            quantity=item_data.quantity,
            rate=item_data.rate,
            amount=item_data.amount,
            created_at=datetime.utcnow()
        )
        db.add(db_item)
    
    db.commit()
    db.refresh(db_invoice)
    
    # Return the created invoice
    return get_invoice_by_id(db, db_invoice.invoice_id, lawyer_id)

@handle_error
def get_invoice_by_id(db: Session, invoice_id: int, lawyer_id: int):
    """Get a specific invoice by ID"""
    invoice = db.query(models.Invoice).filter(
        models.Invoice.invoice_id == invoice_id,
        models.Invoice.lawyer_id == lawyer_id
    ).options(
        joinedload(models.Invoice.client).joinedload(models.Client.user),
        joinedload(models.Invoice.case),
        joinedload(models.Invoice.items)
    ).first()
    
    if not invoice:
        return None
    
    client_name = invoice.client.user.full_name if invoice.client and invoice.client.user else "N/A"
    case_title = invoice.case.title if invoice.case else None
    
    return schemas.InvoiceSchema(
        invoice_id=invoice.invoice_id,
        lawyer_id=invoice.lawyer_id,
        client_id=invoice.client_id,
        case_id=invoice.case_id,
        invoice_number=invoice.invoice_number,
        issue_date=invoice.issue_date,
        due_date=invoice.due_date,
        status=invoice.status,
        notes=invoice.notes,
        created_at=invoice.created_at,
        updated_at=invoice.updated_at,
        items=[
            schemas.InvoiceItemSchema(
                item_id=item.item_id,
                invoice_id=item.invoice_id,
                description=item.description,
                quantity=item.quantity,
                rate=float(item.rate),
                amount=float(item.amount),
                created_at=item.created_at
            ) for item in invoice.items
        ],
        client_name=client_name,
        case_title=case_title
    )

@handle_error
def update_invoice(db: Session, invoice_id: int, invoice_data: schemas.InvoiceUpdate, lawyer_id: int):
    """Update an invoice"""
    db_invoice = db.query(models.Invoice).filter(
        models.Invoice.invoice_id == invoice_id,
        models.Invoice.lawyer_id == lawyer_id
    ).first()
    
    if not db_invoice:
        return None
    
    # Update fields if provided
    if invoice_data.client_id is not None:
        db_invoice.client_id = invoice_data.client_id
    if invoice_data.case_id is not None:
        db_invoice.case_id = invoice_data.case_id
    if invoice_data.invoice_number is not None:
        db_invoice.invoice_number = invoice_data.invoice_number
    if invoice_data.issue_date is not None:
        db_invoice.issue_date = invoice_data.issue_date
    if invoice_data.due_date is not None:
        db_invoice.due_date = invoice_data.due_date
    if invoice_data.status is not None:
        db_invoice.status = invoice_data.status
    if invoice_data.notes is not None:
        db_invoice.notes = invoice_data.notes
    
    db_invoice.updated_at = datetime.utcnow()
    
    # Update items if provided
    if invoice_data.items is not None:
        # Delete existing items
        db.query(models.InvoiceItem).filter(
            models.InvoiceItem.invoice_id == invoice_id
        ).delete()
        
        # Add new items
        for item_data in invoice_data.items:
            db_item = models.InvoiceItem(
                invoice_id=invoice_id,
                description=item_data.description,
                quantity=item_data.quantity,
                rate=item_data.rate,
                amount=item_data.amount,
                created_at=datetime.utcnow()
            )
            db.add(db_item)
    
    db.commit()
    db.refresh(db_invoice)
    
    return get_invoice_by_id(db, invoice_id, lawyer_id)

@handle_error
def delete_invoice(db: Session, invoice_id: int, lawyer_id: int):
    """Delete an invoice"""
    db_invoice = db.query(models.Invoice).filter(
        models.Invoice.invoice_id == invoice_id,
        models.Invoice.lawyer_id == lawyer_id
    ).first()
    
    if not db_invoice:
        return False
    
    # Delete invoice items first
    db.query(models.InvoiceItem).filter(
        models.InvoiceItem.invoice_id == invoice_id
    ).delete()
    
    # Delete invoice
    db.delete(db_invoice)
    db.commit()
    
    return True

@handle_error
def get_case_by_id(db: Session, case_id: int, lawyer_id: int):
    case = db.query(models.Case).filter(
        models.Case.case_id == case_id,
        models.Case.lawyer_id == lawyer_id # Ensure lawyer can only access their own cases
    ).options(
        joinedload(models.Case.client).joinedload(models.Client.user),
        joinedload(models.Case.lawyer).joinedload(models.Lawyer.user)
    ).first()

    if not case:
        return None

    client_name = case.client.user.full_name if case.client and case.client.user else "N/A"
    client_email = case.client.user.email if case.client and case.client.user else "N/A"
    client_phone = case.client.phone_number if case.client else None
    client_address = case.client.address if case.client else None
    client_company = case.client.company if hasattr(case.client, 'company') else None # Assuming client model has company

    # Calculate total billed amount for the case
    total_billed_result = db.query(func.sum(models.InvoiceItem.amount)).join(models.Invoice).filter(
        models.Invoice.case_id == case.case_id
    ).scalar()
    total_billed = float(total_billed_result) if total_billed_result else 0.0

    # Get hourly rate and total hours for the case (example, assuming from first invoice item or a default)
    hourly_rate = 150.0 # Default or fetch from lawyer profile/case settings
    total_hours = db.query(func.sum(models.TimeEntry.hours)).filter(
        models.TimeEntry.case_id == case.case_id
    ).scalar()
    total_hours = float(total_hours) if total_hours else 0.0

    # Find next hearing date from CaseActivity
    next_hearing_activity = db.query(models.CaseActivity.activity_date).filter(
        models.CaseActivity.case_id == case.case_id,
        models.CaseActivity.activity_date > datetime.utcnow(),
        models.CaseActivity.type.in_([models.CaseActivityType.hearing, models.CaseActivityType.deadline])
    ).order_by(models.CaseActivity.activity_date.asc()).first()
    
    # Find next court appointment
    next_court_appointment = db.query(models.Appointment.start_date).filter(
        models.Appointment.case_id == case.case_id,
        models.Appointment.start_date > datetime.utcnow(),
        models.Appointment.type == models.AppointmentType.court
    ).order_by(models.Appointment.start_date.asc()).first()

    final_next_hearing = None
    if next_hearing_activity and next_court_appointment:
        final_next_hearing = min(next_hearing_activity[0], next_court_appointment[0])
    elif next_hearing_activity:
        final_next_hearing = next_hearing_activity[0]
    elif next_court_appointment:
        final_next_hearing = next_court_appointment[0]

    assigned_lawyers = [case.lawyer.user.full_name] if case.lawyer and case.lawyer.user else []

    return schemas.CaseDetailsSchema(
        case_id=case.case_id,
        title=case.title,
        case_number=case.case_number,
        priority=case.priority.value if case.priority else 'Medium',
        client=schemas.ClientDashboardSchema(
            client_id=case.client.client_id if case.client else 0,
            name=client_name,
            email=client_email,
            totalBilled=total_billed, # This is total billed for the client, not just this case
            cases_count=db.query(models.Case).filter(models.Case.client_id == case.client.client_id).count() if case.client else 0,
            phone=client_phone,
            address=client_address,
            company=client_company
        ),
        court=case.court.value,
        updated_at=case.updated_at,
        nextHearing=final_next_hearing,
        status=case.status,
        billingInfo=schemas.CaseBillingInfoSchema(
            totalAmount=total_billed,
            hourlyRate=hourly_rate,
            totalHours=total_hours
        ),
        description=case.description,
        created_at=case.created_at,
        assignedLawyers=assigned_lawyers,
        before_judge=case.before_judge,
        referred_by=case.referred_by,
        section_category=case.section_category,
        under_acts=case.under_acts,
        under_sections=case.under_sections,
        fir_police_station=case.fir_police_station,
        fir_number=case.fir_number,
        fir_year=case.fir_year,
        is_affidavit_filed=case.is_affidavit_filed.value,
        court_hall=case.court_hall,
        floor_no=case.floor_no,
        classification=case.classification,
        year=case.year,
        date_of_filing=case.date_of_filing
    )

@handle_error
def get_all_cases(db: Session, lawyer_id: int, skip: int = 0, limit: int = 100):
    cases = db.query(models.Case).filter(
        models.Case.lawyer_id == lawyer_id
    ).options(
        joinedload(models.Case.client).joinedload(models.Client.user),
        joinedload(models.Case.lawyer).joinedload(models.Lawyer.user)
    ).order_by(models.Case.updated_at.desc()).offset(skip).limit(limit).all()

    result_cases = []
    for case in cases:
        client_name = case.client.user.full_name if case.client and case.client.user else "N/A"
        assigned_lawyers = [case.lawyer.user.full_name] if case.lawyer and case.lawyer.user else []

        # Find next hearing date from CaseActivity
        next_hearing_activity = db.query(models.CaseActivity.activity_date).filter(
            models.CaseActivity.case_id == case.case_id,
            models.CaseActivity.activity_date > datetime.utcnow(),
            models.CaseActivity.type.in_([models.CaseActivityType.hearing, models.CaseActivityType.deadline])
        ).order_by(models.CaseActivity.activity_date.asc()).first()
        
        # Find next court appointment
        next_court_appointment = db.query(models.Appointment.start_date).filter(
            models.Appointment.case_id == case.case_id,
            models.Appointment.start_date > datetime.utcnow(),
            models.Appointment.type == models.AppointmentType.court
        ).order_by(models.Appointment.start_date.asc()).first()

        final_next_hearing = None
        if next_hearing_activity and next_court_appointment:
            final_next_hearing = min(next_hearing_activity[0], next_court_appointment[0])
        elif next_hearing_activity:
            final_next_hearing = next_hearing_activity[0]
        elif next_court_appointment:
            final_next_hearing = next_court_appointment[0]

        result_cases.append({
            "id": case.case_id,
            "court": case.court.value,
            "caseNumber": case.case_number,
            "title": case.title,
            "teamMembers": assigned_lawyers,
            "clients": [client_name],
            "hearingDate": final_next_hearing.isoformat() if final_next_hearing else "N/A",
            "stage": case.status # Using status as stage for now
        })
    return result_cases

@handle_error
def get_clients_for_lawyer(db: Session, lawyer_id: int):
    """Get all clients for this lawyer (including those without cases)"""
    # Get clients associated with this lawyer
    clients = db.query(models.Client).filter(
        models.Client.lawyer_id == lawyer_id
    ).options(
        joinedload(models.Client.user)
    ).order_by(
        models.Client.created_at.desc()
    ).all()

    result_clients = []
    for client in clients:
        # Calculate total billed amount for the client
        total_billed_result = db.query(func.sum(models.InvoiceItem.amount)).join(models.Invoice).filter(
            models.Invoice.client_id == client.client_id
        ).scalar()
        total_billed = float(total_billed_result) if total_billed_result else 0.0

        # Count cases for the client
        cases_count = db.query(models.Case).filter(models.Case.client_id == client.client_id).count()

        result_clients.append(schemas.ClientDashboardSchema(
            client_id=client.client_id,
            name=client.user.full_name if client.user else "N/A",
            email=client.user.email if client.user else "N/A",
            totalBilled=total_billed,
            cases_count=cases_count,
            phone=client.phone_number,
            address=client.address,
            company=client.company if hasattr(client, 'company') else None,
            dateAdded=client.created_at.isoformat()
        ))
    return result_clients

@handle_error
def create_appointment(db: Session, appointment_data: schemas.AppointmentCreate, lawyer_id: int):
    db_appointment = models.Appointment(
        lawyer_id=lawyer_id,
        client_id=appointment_data.client_id,
        case_id=appointment_data.case_id,
        title=appointment_data.title,
        description=appointment_data.description,
        start_date=appointment_data.start_date,
        end_date=appointment_data.end_date,
        type=appointment_data.type.value,  # Store enum value as string
        location=appointment_data.location,
        status=models.AppointmentStatus.scheduled.value,  # Default status
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    
    db.add(db_appointment)
    db.commit()
    db.refresh(db_appointment)
    
    # Add attendees if provided
    if appointment_data.attendees:
        for attendee in appointment_data.attendees:
            # Check if attendee is a client or team member
            if attendee.get('client_id'):
                db_attendee = models.AppointmentAttendee(
                    appointment_id=db_appointment.appointment_id,
                    client_id=attendee['client_id'],
                    created_at=datetime.utcnow()
                )
            elif attendee.get('team_member_id'):
                db_attendee = models.AppointmentAttendee(
                    appointment_id=db_appointment.appointment_id,
                    team_member_id=attendee['team_member_id'],
                    created_at=datetime.utcnow()
                )
            else:
                db_attendee = models.AppointmentAttendee(
                    appointment_id=db_appointment.appointment_id,
                    name=attendee.get('name'),
                    email=attendee.get('email'),
                    created_at=datetime.utcnow()
                )
            db.add(db_attendee)
        db.commit()
    
    return get_appointment(db, db_appointment.appointment_id)

@handle_error
def get_appointment(db: Session, appointment_id: int):
    appointment = db.query(models.Appointment).filter(
        models.Appointment.appointment_id == appointment_id
    ).options(
        joinedload(models.Appointment.attendees),
        joinedload(models.Appointment.client).joinedload(models.Client.user),
        joinedload(models.Appointment.case)
    ).first()
    
    if not appointment:
        return None
    
    # Transform attendees to list of names
    attendee_names = []
    for attendee in appointment.attendees:
        if attendee.team_member and attendee.team_member.user:
            attendee_names.append(attendee.team_member.user.full_name)
        elif attendee.client and attendee.client.user:
            attendee_names.append(attendee.client.user.full_name)
        elif attendee.name:
            attendee_names.append(attendee.name)
    
    return schemas.AppointmentDashboardSchema(
        appointment_id=appointment.appointment_id,
        title=appointment.title,
        type=appointment.type,
        start_date=appointment.start_date,
        end_date=appointment.end_date,
        description=appointment.description,
        location=appointment.location,
        attendees_count=len(appointment.attendees),
        status=appointment.status,
        attendees=attendee_names,
        client_id=appointment.client_id,
        case_id=appointment.case_id,
        lawyer_id=appointment.lawyer_id
    )

@handle_error
def get_appointments_for_lawyer(
    db: Session, 
    lawyer_id: int, 
    start_date: Optional[datetime] = None, 
    end_date: Optional[datetime] = None,
    type: Optional[str] = None
):
    query = db.query(models.Appointment).filter(
        models.Appointment.lawyer_id == lawyer_id
    ).options(
        joinedload(models.Appointment.attendees),
        joinedload(models.Appointment.client).joinedload(models.Client.user),
        joinedload(models.Appointment.case)
    )
    
    if start_date:
        query = query.filter(models.Appointment.start_date >= start_date)
    if end_date:
        query = query.filter(models.Appointment.end_date <= end_date)
    if type:
        query = query.filter(models.Appointment.type == type)
    
    appointments = query.order_by(models.Appointment.start_date.asc()).all()
    
    result = []
    for apt in appointments:
        attendees_count = len(apt.attendees) if apt.attendees else 0
        attendee_names = []
        for attendee in apt.attendees:
            if attendee.team_member and attendee.team_member.user:
                attendee_names.append(attendee.team_member.user.full_name)
            elif attendee.client and attendee.client.user:
                attendee_names.append(attendee.client.user.full_name)
            elif attendee.name:
                attendee_names.append(attendee.name)
        
        result.append(schemas.AppointmentDashboardSchema(
            appointment_id=apt.appointment_id,
            title=apt.title,
            type=apt.type,
            start_date=apt.start_date,
            end_date=apt.end_date,
            description=apt.description,
            location=apt.location,
            attendees_count=attendees_count,
            status=apt.status,
            attendees=attendee_names,
            client_id=apt.client_id,
            case_id=apt.case_id,
            lawyer_id=apt.lawyer_id
        ))
    return result

@handle_error
def get_appointments_for_client(
    db: Session, 
    client_id: int, 
    start_date: Optional[datetime] = None, 
    end_date: Optional[datetime] = None,
    type: Optional[str] = None
):
    query = db.query(models.Appointment).filter(
        models.Appointment.client_id == client_id
    ).options(
        joinedload(models.Appointment.attendees),
        joinedload(models.Appointment.lawyer).joinedload(models.Lawyer.user),
        joinedload(models.Appointment.case)
    )
    
    if start_date:
        query = query.filter(models.Appointment.start_date >= start_date)
    if end_date:
        query = query.filter(models.Appointment.end_date <= end_date)
    if type:
        query = query.filter(models.Appointment.type == type)
    
    appointments = query.order_by(models.Appointment.start_date.asc()).all()
    
    result = []
    for apt in appointments:
        attendees_count = len(apt.attendees) if apt.attendees else 0
        attendee_names = []
        for attendee in apt.attendees:
            if attendee.team_member and attendee.team_member.user:
                attendee_names.append(attendee.team_member.user.full_name)
            elif attendee.client and attendee.client.user:
                attendee_names.append(attendee.client.user.full_name)
            elif attendee.name:
                attendee_names.append(attendee.name)
        
        result.append(schemas.AppointmentDashboardSchema(
            appointment_id=apt.appointment_id,
            title=apt.title,
            type=apt.type,
            start_date=apt.start_date,
            end_date=apt.end_date,
            description=apt.description,
            location=apt.location,
            attendees_count=attendees_count,
            status=apt.status,
            attendees=attendee_names,
            client_id=apt.client_id,
            case_id=apt.case_id,
            lawyer_id=apt.lawyer_id
        ))
    return result

@handle_error
def update_appointment(db: Session, appointment_id: int, appointment_data: schemas.AppointmentUpdate):
    db_appointment = db.query(models.Appointment).filter(
        models.Appointment.appointment_id == appointment_id
    ).first()
    
    if not db_appointment:
        return None
    
    update_data = appointment_data.dict(exclude_unset=True)
    
    if 'type' in update_data:
        update_data['type'] = update_data['type'].value
    
    if 'status' in update_data:
        update_data['status'] = update_data['status'].value
    
    for field, value in update_data.items():
        setattr(db_appointment, field, value)
    
    db_appointment.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(db_appointment)
    
    return get_appointment(db, db_appointment.appointment_id)

@handle_error
def delete_appointment(db: Session, appointment_id: int):
    # First delete all attendees
    db.query(models.AppointmentAttendee).filter(
        models.AppointmentAttendee.appointment_id == appointment_id
    ).delete()
    
    # Then delete the appointment
    db.query(models.Appointment).filter(
        models.Appointment.appointment_id == appointment_id
    ).delete()
    
    db.commit()




@handle_error
def get_team_members(db: Session, lawyer_id: int):
    """Get all team members for a specific lawyer"""
    members = db.query(models.TeamMember).filter(
        models.TeamMember.lawyer_id == lawyer_id
    ).options(
        joinedload(models.TeamMember.user)
    ).all()
    
    # Handle null values
    for member in members:
        if member.city is None:
            member.city = ""
        if member.mobile is None:
            member.mobile = ""
        if member.user and member.user.full_name is None:
            member.user.full_name = ""
    
    return members

@handle_error
def get_team_member(db: Session, member_id: int):
    """Get a single team member by ID"""
    member = db.query(models.TeamMember).filter(
        models.TeamMember.team_member_id == member_id
    ).options(
        joinedload(models.TeamMember.user)
    ).first()
    
    if member:
        if member.city is None:
            member.city = ""
        if member.mobile is None:
            member.mobile = ""
        if member.user and member.user.full_name is None:
            member.user.full_name = ""
    
    return member

@handle_error
def delete_team_member(db: Session, member_id: int):
    """Delete a team member by ID"""
    member = db.query(models.TeamMember).filter(
        models.TeamMember.team_member_id == member_id
    ).first()
    
    if not member:
        raise HTTPException(status_code=404, detail="Team member not found")
    
    db.delete(member)
    db.commit()
    return True
@handle_error
def create_team_member(db: Session, lawyer_id: int, member_data: schemas.TeamMemberCreate):
    # First check if email already exists
    existing_user = db.query(models.User).filter(
        models.User.email == member_data.email
    ).first()
    
    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    # Create the user
    db_user = models.User(
        email=member_data.email,
        password_hash="temp_password",  # In production, generate a random password and send email
        full_name=f"{member_data.first_name} {member_data.last_name}",
        user_type=models.AccountType.team_member.value,
        account_type=models.AccountType.team_member.value,
        phone_number=member_data.mobile,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    
    # Create the team member
    db_member = models.TeamMember(
        user_id=db_user.user_id,
        lawyer_id=lawyer_id,
        designation=member_data.designation,
        city=member_data.city,
        mobile=member_data.mobile,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    db.add(db_member)
    db.commit()
    db.refresh(db_member)
    
    # Reload with user relationship
    return db.query(models.TeamMember).filter(
        models.TeamMember.team_member_id == db_member.team_member_id
    ).options(
        joinedload(models.TeamMember.user)
    ).first()
    
@handle_error
def update_team_member(db: Session, member_id: int, member_data: schemas.TeamMemberUpdate):
    db_member = db.query(models.TeamMember).filter(
        models.TeamMember.team_member_id == member_id
    ).first()
    
    if not db_member:
        return None
    
    update_data = member_data.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_member, field, value)
    
    db_member.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(db_member)
    return db_member

@handle_error
def delete_team_member(db: Session, member_id: int):
    # First get the member to access user_id
    db_member = db.query(models.TeamMember).filter(
        models.TeamMember.team_member_id == member_id
    ).first()
    
    if db_member:
        # Delete the team member record
        db.delete(db_member)
        
        # Delete the associated user
        db_user = db.query(models.User).filter(
            models.User.user_id == db_member.user_id
        ).first()
        if db_user:
            db.delete(db_user)
        
        db.commit()
        return {"message": "Team member deleted successfully"}
    return {"message": "Team member not found"}

@handle_error


def create_document(db: Session, document_data: schemas.DocumentCreate):
    # Create file path
    import os
    from datetime import datetime
    
    # Create uploads directory if it doesn't exist
    upload_dir = "uploads"
    if not os.path.exists(upload_dir):
        os.makedirs(upload_dir)
    
    # Generate unique filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_extension = os.path.splitext(document_data.file_name)[1]
    unique_filename = f"{timestamp}_{document_data.file_name}"
    file_path = os.path.join(upload_dir, unique_filename)
    
    # Save file to disk
    with open(file_path, "wb") as f:
        f.write(document_data.file_data)
    
    db_document = models.Document(
        title=document_data.title,
        description=document_data.description,
        file_path=file_path,
        file_type=document_data.file_type,
        file_size=document_data.file_size,
        uploaded_by=document_data.uploaded_by,
        case_id=document_data.case_id,
        appointment_id=document_data.appointment_id,
        client_id=document_data.client_id
    )
    db.add(db_document)
    db.commit()
    db.refresh(db_document)
    return db_document

@handle_error
def get_documents(
    db: Session,
    user_id: int,
    case_id: Optional[int] = None,
    appointment_id: Optional[int] = None,
    client_id: Optional[int] = None,
    search: Optional[str] = None,
    skip: int = 0,
    limit: int = 100
):
    """Get documents with filtering and authorization"""
    query = db.query(models.Document).filter(models.Document.uploaded_by == user_id)
    
    # Apply filters
    if case_id:
        query = query.filter(models.Document.case_id == case_id)
    if appointment_id:
        query = query.filter(models.Document.appointment_id == appointment_id)
    if client_id:
        query = query.filter(models.Document.client_id == client_id)
    if search:
        search_term = f"%{search}%"
        query = query.filter(
            or_(
                models.Document.title.ilike(search_term),
                models.Document.description.ilike(search_term),
                models.Document.file_name.ilike(search_term)
            )
        )
    
    # Get documents with related data
    documents = query.options(
        joinedload(models.Document.case),
        joinedload(models.Document.client).joinedload(models.Client.user),
        joinedload(models.Document.uploaded_by_user)
    ).offset(skip).limit(limit).all()
    
    # Convert to response format
    result = []
    for doc in documents:
        doc_dict = {
            "document_id": doc.document_id,
            "title": doc.title,
            "description": doc.description,
            "file_type": doc.file_type,
            "file_size": doc.file_size,
            "created_at": doc.created_at,
            "case_id": doc.case_id,
            "case_title": doc.case.title if doc.case else None,
            "client_id": doc.client_id,
            "client_name": doc.client.user.full_name if doc.client and doc.client.user else None,
            "file_path": doc.file_path
        }
        result.append(doc_dict)
    
    return result

@handle_error
def get_document(db: Session, document_id: int):
    return db.query(models.Document)\
        .options(
            joinedload(models.Document.uploaded_by_user),
            joinedload(models.Document.case),
            joinedload(models.Document.appointment),
            joinedload(models.Document.client).joinedload(models.Client.user)
        )\
        .filter(models.Document.document_id == document_id)\
        .first()

@handle_error
def update_document(db: Session, document_id: int, document_data: dict, user_id: int):
    """Update document with authorization check"""
    document = db.query(models.Document).filter(
        models.Document.document_id == document_id,
        models.Document.uploaded_by == user_id
    ).first()
    
    if not document:
        raise HTTPException(status_code=404, detail="Document not found or not authorized")
    
    # Update fields
    for field, value in document_data.items():
        if hasattr(document, field) and value is not None:
            setattr(document, field, value)
    
    document.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(document)
    return document

@handle_error
def delete_document(db: Session, document_id: int, user_id: int):
    """Delete document with authorization check and file cleanup"""
    import os
    
    document = db.query(models.Document).filter(
        models.Document.document_id == document_id,
        models.Document.uploaded_by == user_id
    ).first()
    
    if not document:
        raise HTTPException(status_code=404, detail="Document not found or not authorized")
    
    # Delete file from disk
    if os.path.exists(document.file_path):
        os.remove(document.file_path)
    
    # Delete from database
    db.delete(document)
    db.commit()
    return True

def create_case_activity(db: Session, activity_data: schemas.CaseActivityCreate, lawyer_id: int):
    # Check if case exists and belongs to lawyer
    case = db.query(models.Case).filter(
        models.Case.case_id == activity_data.case_id,
        models.Case.lawyer_id == lawyer_id
    ).first()
    
    if not case:
        raise HTTPException(status_code=404, detail="Case not found or doesn't belong to you")
    
    db_activity = models.CaseActivity(
        case_id=activity_data.case_id,
        lawyer_id=lawyer_id,
        type=activity_data.type,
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
    
    # Return the activity in the proper schema format
    return schemas.CaseActivitySchema(
        activity_id=db_activity.activity_id,
        case_id=db_activity.case_id,
        lawyer_id=db_activity.lawyer_id,
        type=db_activity.type,
        title=db_activity.title,
        description=db_activity.description,
        activity_date=db_activity.activity_date,
        location=db_activity.location,
        notes=db_activity.notes,
        created_at=db_activity.created_at,
        updated_at=db_activity.updated_at,
        case_title=case.title if case else "N/A",
        case_number=case.case_number if case else None,
        case_status=case.status if case else "N/A"
    )

def get_case_activity_by_id(db: Session, activity_id: int, lawyer_id: int):
    activity = db.query(models.CaseActivity).filter(
        models.CaseActivity.activity_id == activity_id,
        models.CaseActivity.lawyer_id == lawyer_id
    ).options(
        joinedload(models.CaseActivity.case),
        joinedload(models.CaseActivity.lawyer).joinedload(models.Lawyer.user)
    ).first()
    
    if not activity:
        return None
    
    # Get related case info
    case = activity.case
    lawyer = activity.lawyer
    
    return schemas.CaseActivitySchema(
        activity_id=activity.activity_id,
        case_id=activity.case_id,
        lawyer_id=activity.lawyer_id,
        type=activity.type,
        title=activity.title,
        description=activity.description,
        activity_date=activity.activity_date,
        location=activity.location,
        notes=activity.notes,
        created_at=activity.created_at,
        updated_at=activity.updated_at,
        case_title=case.title if case else "N/A",
        case_number=case.case_number if case else None,
        case_status=case.status if case else "N/A"
    )

def get_all_case_activities_for_lawyer(
    db: Session, 
    lawyer_id: int,
    case_id: Optional[int] = None,
    activity_type: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    search_term: Optional[str] = None,
    skip: int = 0,
    limit: int = 100
):
    query = db.query(models.CaseActivity).filter(
        models.CaseActivity.lawyer_id == lawyer_id
    ).options(
        joinedload(models.CaseActivity.case),
        joinedload(models.CaseActivity.lawyer).joinedload(models.Lawyer.user)
    )
    
    if case_id:
        query = query.filter(models.CaseActivity.case_id == case_id)
    
    if activity_type:
        query = query.filter(models.CaseActivity.type == activity_type)
    
    if start_date:
        query = query.filter(models.CaseActivity.activity_date >= start_date)
    
    if end_date:
        query = query.filter(models.CaseActivity.activity_date <= end_date)
    
    if search_term:
        query = query.filter(
            or_(
                models.CaseActivity.title.ilike(f"%{search_term}%"),
                models.CaseActivity.description.ilike(f"%{search_term}%"),
                models.CaseActivity.notes.ilike(f"%{search_term}%")
            )
        )
    
    activities = query.order_by(
        models.CaseActivity.activity_date.desc()
    ).offset(skip).limit(limit).all()
    
    result = []
    for activity in activities:
        case = activity.case
        result.append(schemas.CaseActivitySchema(
            activity_id=activity.activity_id,
            case_id=activity.case_id,
            lawyer_id=activity.lawyer_id,
            type=activity.type,
            title=activity.title,
            description=activity.description,
            activity_date=activity.activity_date,
            location=activity.location,
            notes=activity.notes,
            created_at=activity.created_at,
            updated_at=activity.updated_at,
            case_title=case.title if case else "N/A",
            case_number=case.case_number if case else None,
            case_status=case.status if case else "N/A"
        ))
    
    return result

def update_case_activity(db: Session, activity_id: int, lawyer_id: int, activity_data: schemas.CaseActivityCreate):
    db_activity = db.query(models.CaseActivity).filter(
        models.CaseActivity.activity_id == activity_id,
        models.CaseActivity.lawyer_id == lawyer_id
    ).first()
    
    if not db_activity:
        return None
    
    update_data = activity_data.dict(exclude_unset=True)
    
    if 'type' in update_data:
        update_data['type'] = update_data['type'].value
    
    for field, value in update_data.items():
        setattr(db_activity, field, value)
    
    db_activity.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(db_activity)
    return db_activity

def delete_case_activity(db: Session, activity_id: int, lawyer_id: int):
    db_activity = db.query(models.CaseActivity).filter(
        models.CaseActivity.activity_id == activity_id,
        models.CaseActivity.lawyer_id == lawyer_id
    ).first()
    
    if not db_activity:
        return {"message": "Case activity not found or you don't have permission"}
    
    db.delete(db_activity)
    db.commit()
    return {"message": "Case activity deleted successfully"}
@handle_error
def create_task(db: Session, task_data: schemas.TaskCreate, lawyer_id: int):
    db_task = models.Task(
        lawyer_id=lawyer_id,
        case_id=task_data.case_id,
        description=task_data.description,
        start_date=task_data.start_date,
        end_date=task_data.end_date,
        is_private=task_data.is_private,
        status=task_data.status.value if task_data.status else models.TaskStatus.pending.value,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    
    # Create task assignments if team members are provided
    if task_data.team_member_ids:
        for member_id in task_data.team_member_ids:
            db_assignment = models.TaskAssignment(
                task_id=db_task.task_id,
                team_member_id=member_id,
                created_at=datetime.utcnow()
            )
            db.add(db_assignment)
        db.commit()
    
    # Return the task in the proper schema format
    return schemas.TaskSchema(
        task_id=db_task.task_id,
        lawyer_id=db_task.lawyer_id,
        description=db_task.description,
        start_date=db_task.start_date,
        end_date=db_task.end_date,
        is_private=db_task.is_private,
        status=db_task.status,
        case_id=db_task.case_id,
        created_at=db_task.created_at,
        updated_at=db_task.updated_at,
        case=safe_case_dict(db_task.case),
        assignments=[]
    )

@handle_error
def get_task(db: Session, task_id: int, lawyer_id: int):
    task = db.query(models.Task).filter(
        models.Task.task_id == task_id,
        models.Task.lawyer_id == lawyer_id
    ).options(
        joinedload(models.Task.assignments).joinedload(models.TaskAssignment.team_member).joinedload(models.TeamMember.user),
        joinedload(models.Task.case)
    ).first()
    
    if not task:
        return None
    
    # Return the task in the proper schema format
    return schemas.TaskSchema(
        task_id=task.task_id,
        lawyer_id=task.lawyer_id,
        description=task.description,
        start_date=task.start_date,
        end_date=task.end_date,
        is_private=task.is_private,
        status=task.status,
        case_id=task.case_id,
        created_at=task.created_at,
        updated_at=task.updated_at,
        case=safe_case_dict(task.case),
        assignments=[schemas.TeamMemberSchema(
            team_member_id=assignment.team_member.team_member_id,
            user_id=assignment.team_member.user_id,
            lawyer_id=assignment.team_member.lawyer_id,
            designation=assignment.team_member.designation,
            city=assignment.team_member.city,
            mobile=assignment.team_member.mobile,
            created_at=assignment.team_member.created_at,
            updated_at=assignment.team_member.updated_at,
            user=assignment.team_member.user.__dict__
        ) for assignment in task.assignments]
    )

@handle_error
def get_tasks_for_lawyer(
    db: Session, 
    lawyer_id: int,
    status_filter: Optional[str] = None,
    case_id: Optional[int] = None,
    is_private: Optional[bool] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    skip: int = 0,
    limit: int = 100
):
    query = db.query(models.Task).filter(
        models.Task.lawyer_id == lawyer_id
    ).options(
        joinedload(models.Task.assignments).joinedload(models.TaskAssignment.team_member).joinedload(models.TeamMember.user),
        joinedload(models.Task.case)
    )
    
    if status_filter:
        query = query.filter(models.Task.status == status_filter)
    if case_id:
        query = query.filter(models.Task.case_id == case_id)
    if is_private is not None:
        query = query.filter(models.Task.is_private == is_private)
    if start_date:
        query = query.filter(models.Task.start_date >= start_date)
    if end_date:
        query = query.filter(models.Task.end_date <= end_date)
    
    tasks = query.order_by(models.Task.start_date.asc()).offset(skip).limit(limit).all()
    
    # Convert to schema format
    return [schemas.TaskSchema(
        task_id=task.task_id,
        lawyer_id=task.lawyer_id,
        description=task.description,
        start_date=task.start_date,
        end_date=task.end_date,
        is_private=task.is_private,
        status=task.status,
        case_id=task.case_id,
        created_at=task.created_at,
        updated_at=task.updated_at,
        case=safe_case_dict(task.case),
        assignments=[schemas.TeamMemberSchema(
            team_member_id=assignment.team_member.team_member_id,
            user_id=assignment.team_member.user_id,
            lawyer_id=assignment.team_member.lawyer_id,
            designation=assignment.team_member.designation,
            city=assignment.team_member.city,
            mobile=assignment.team_member.mobile,
            created_at=assignment.team_member.created_at,
            updated_at=assignment.team_member.updated_at,
            user=assignment.team_member.user.__dict__
        ) for assignment in task.assignments]
    ) for task in tasks]

@handle_error
def update_task(db: Session, task_id: int, lawyer_id: int, task_data: schemas.TaskUpdate):
    db_task = db.query(models.Task).filter(
        models.Task.task_id == task_id,
        models.Task.lawyer_id == lawyer_id
    ).first()
    
    if not db_task:
        return None
    
    update_data = task_data.dict(exclude_unset=True)
    
    if 'status' in update_data and update_data['status']:
        update_data['status'] = update_data['status'].value
    
    for field, value in update_data.items():
        setattr(db_task, field, value)
    
    db_task.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(db_task)
    
    # Update assignments if team_member_ids are provided
    if 'team_member_ids' in update_data:
        # First delete existing assignments
        db.query(models.TaskAssignment).filter(
            models.TaskAssignment.task_id == task_id
        ).delete()
        
        # Add new assignments
        for member_id in update_data['team_member_ids']:
            db_assignment = models.TaskAssignment(
                task_id=task_id,
                team_member_id=member_id,
                created_at=datetime.utcnow()
            )
            db.add(db_assignment)
        db.commit()
    
    # Return the task in the proper schema format
    return schemas.TaskSchema(
        task_id=db_task.task_id,
        lawyer_id=db_task.lawyer_id,
        description=db_task.description,
        start_date=db_task.start_date,
        end_date=db_task.end_date,
        is_private=db_task.is_private,
        status=db_task.status,
        case_id=db_task.case_id,
        created_at=db_task.created_at,
        updated_at=db_task.updated_at,
        case=safe_case_dict(db_task.case),
        assignments=[]
    )

@handle_error
def delete_task(db: Session, task_id: int, lawyer_id: int):
    # First delete all assignments
    db.query(models.TaskAssignment).filter(
        models.TaskAssignment.task_id == task_id
    ).delete()
    
    # Then delete the task
    db_task = db.query(models.Task).filter(
        models.Task.task_id == task_id,
        models.Task.lawyer_id == lawyer_id
    ).first()
    
    if db_task:
        db.delete(db_task)
        db.commit()
        return True
    return False

@handle_error
def update_user_profile(db: Session, user_id: int, profile_data: dict):
    """Update user profile information"""
    db_user = db.query(models.User).filter(models.User.user_id == user_id).first()
    if not db_user:
        return None
    
    # Update user fields
    if 'name' in profile_data:
        db_user.full_name = profile_data['name']
    if 'email' in profile_data:
        db_user.email = profile_data['email']
    if 'phone' in profile_data:
        db_user.phone_number = profile_data['phone']
    
    # Update lawyer-specific fields if user is a lawyer
    if db_user.user_type == "lawyer":
        lawyer = db.query(models.Lawyer).filter(models.Lawyer.user_id == user_id).first()
        if lawyer:
            if 'specialization' in profile_data:
                lawyer.specialization = profile_data['specialization']
            if 'barNumber' in profile_data:
                lawyer.bar_number = profile_data['barNumber']
            if 'yearsOfExperience' in profile_data:
                lawyer.years_of_experience = profile_data['yearsOfExperience']
            # Note: address field doesn't exist in Lawyer model, so we skip it
            # if 'address' in profile_data:
            #     lawyer.address = profile_data['address']
    
    db_user.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(db_user)
    return db_user

@handle_error
def change_user_password(db: Session, user_id: int, current_password: str, new_password: str):
    """Change user password with current password verification"""
    db_user = db.query(models.User).filter(models.User.user_id == user_id).first()
    if not db_user:
        return False
    
    # Verify current password
    if not verify_password(current_password, db_user.password_hash):
        return False
    
    # Hash new password
    hashed_password = get_password_hash(new_password)
    db_user.password_hash = hashed_password
    db_user.updated_at = datetime.utcnow()
    
    db.commit()
    return True

@handle_error
def get_user_settings(db: Session, user_id: int):
    """Get user settings"""
    return db.query(models.UserSettings).filter(models.UserSettings.user_id == user_id).first()

@handle_error
def update_user_settings(db: Session, user_id: int, settings_data: dict):
    """Update user settings"""
    db_settings = db.query(models.UserSettings).filter(models.UserSettings.user_id == user_id).first()
    
    if not db_settings:
        # Create new settings if they don't exist
        db_settings = models.UserSettings(
            user_id=user_id,
            notification_settings=settings_data.get('notification_settings', {}),
            appearance_settings=settings_data.get('appearance_settings', {})
        )
        db.add(db_settings)
    else:
        # Update existing settings
        if 'notification_settings' in settings_data:
            db_settings.notification_settings = settings_data['notification_settings']
        if 'appearance_settings' in settings_data:
            db_settings.appearance_settings = settings_data['appearance_settings']
    
    db_settings.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(db_settings)
    return db_settings