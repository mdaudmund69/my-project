from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, DateTime, Text, JSON, Float, Date, Enum as SQLEnum, Numeric
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime
from enum import Enum
from typing import List, Optional
from sqlalchemy.orm import relationship
from pydantic import BaseModel
from datetime import date
from pydantic import Field

# Ensure Base is created only once in your project
Base = declarative_base()

# Enums
class AccountType(str, Enum):
    lawyer = "lawyer"
    client = "client"
    admin = "admin"
    team_member = "team_member"

class AppointmentType(str, Enum):
    meeting = "meeting"
    court = "court"
    call = "call"
    consultation = "consultation"

class AppointmentStatus(str, Enum):
    scheduled = "scheduled"
    completed = "completed"
    canceled = "canceled"

class InvoiceStatus(str, Enum):
    draft = "draft"
    sent = "sent"
    paid = "paid"
    overdue = "overdue"

class TaskStatus(str, Enum):
    pending = "pending"
    upcoming = "upcoming"
    completed = "completed"

class CaseActivityType(str, Enum):
    hearing = "hearing"
    filing = "filing"
    meeting = "meeting"
    deadline = "deadline"

class AffidavitStatus(str, Enum):
    yes = "yes"
    no = "no"
    notapplicable = "notapplicable"

class CourtType(str, Enum):
    supreme = "Supreme Court"
    high = "High Court"
    district = "District Court"
    sessions = "Sessions Court"
    magistrate = "Magistrate Court"

class CasePriority(str, Enum): # Added this Enum
    low = "low"
    medium = "medium"
    high = "high"

class ChatCategory(str, Enum):
    general = "general"
    case = "case"
    consultation = "consultation"
    document = "document"

class MessageStatus(str, Enum):
    sent = "sent"
    delivered = "delivered"
    read = "read"

class SenderType(str, Enum):
    user = "user"
    mentor = "mentor"

# Database Models
class User(Base):
    __tablename__ = 'users'

    user_id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=False)
    user_type = Column(String(50), nullable=False, default='client')
    phone_number = Column(String(20), nullable=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    last_login = Column(DateTime(timezone=True), nullable=True)
    remember_token = Column(String(255), nullable=True)
    email_verified_at = Column(DateTime(timezone=True), nullable=True)
    two_factor_secret = Column(Text, nullable=True)
    two_factor_recovery_codes = Column(Text, nullable=True)
    account_type = Column(String(50), nullable=False, default='client')  # This matches user_type

    lawyer = relationship("Lawyer", back_populates="user", uselist=False)
    client = relationship("Client", back_populates="user", uselist=False)
    team_member = relationship("TeamMember", back_populates="user", uselist=False)
    documents = relationship("Document", back_populates="uploaded_by_user")
    chat_sessions = relationship("ChatSession", back_populates="user")
    settings = relationship("UserSettings", back_populates="user", uselist=False)

    sent_messages = relationship(
        "ChatMessage", 
        foreign_keys="[ChatMessage.sender_id]", 
        primaryjoin="and_(User.user_id==ChatMessage.sender_id, ChatMessage.sender_type=='user')",
        overlaps="sent_messages"  # Add this line
    )
class Lawyer(Base):
    __tablename__ = 'lawyers'

    lawyer_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.user_id'), unique=True, nullable=False)
    bar_number = Column(String(50), unique=True, nullable=False)
    specialization = Column(String(100), nullable=True)
    years_of_experience = Column(Integer, default=0)
    verified = Column(Boolean, default=False)
    verification_documents = Column(JSON, default=list)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="lawyer")
    cases = relationship("Case", back_populates="lawyer")
    team_members = relationship("TeamMember", back_populates="lawyer")
    tasks = relationship("Task", back_populates="lawyer")
    appointments = relationship("Appointment", back_populates="lawyer")
    case_activities = relationship("CaseActivity", back_populates="lawyer")
    invoices = relationship("Invoice", back_populates="lawyer")
    groups = relationship("Group", back_populates="lawyer")
    time_entries = relationship("TimeEntry", back_populates="lawyer")

    chat_sessions = relationship("ChatSession", back_populates="lawyer")
    sent_messages = relationship(
        "ChatMessage", 
        foreign_keys="[ChatMessage.sender_id]", 
        primaryjoin="and_(Lawyer.lawyer_id==ChatMessage.sender_id, ChatMessage.sender_type=='mentor')",
        overlaps="sent_messages"  # Add this line
    )
class TeamMember(Base):
    __tablename__ = 'team_members'

    team_member_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.user_id'), unique=True, nullable=False)
    lawyer_id = Column(Integer, ForeignKey('lawyers.lawyer_id'), nullable=False)
    designation = Column(String(100), nullable=False)
    city = Column(String(100), nullable=True)
    mobile = Column(String(20), nullable=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="team_member")
    lawyer = relationship("Lawyer", back_populates="team_members")
    case_assignments = relationship("CaseTeamAssignment", back_populates="team_member")
    task_assignments = relationship("TaskAssignment", back_populates="team_member")
    appointment_attendees = relationship("AppointmentAttendee", back_populates="team_member")
    group_members = relationship("GroupMember", back_populates="team_member")
    oic_assignments = relationship("OICAssignment", back_populates="team_member")

class Client(Base):
    __tablename__ = 'clients'

    client_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.user_id'), unique=True, nullable=False)
    lawyer_id = Column(Integer, ForeignKey('lawyers.lawyer_id'), nullable=True)  # Made nullable
    phone_number = Column(String(20), nullable=True)
    address = Column(Text, nullable=True)
    company = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="client")
    cases = relationship("Case", back_populates="client")
    appointments = relationship("Appointment", back_populates="client")
    invoices = relationship("Invoice", back_populates="client")
    appointment_attendees = relationship("AppointmentAttendee", back_populates="client")
    documents = relationship("Document", back_populates="client")

class Case(Base):
    __tablename__ = 'cases'

    case_id = Column(Integer, primary_key=True, index=True)
    lawyer_id = Column(Integer, ForeignKey('lawyers.lawyer_id'), nullable=False)
    client_id = Column(Integer, ForeignKey('clients.client_id'), nullable=True)
    court = Column(SQLEnum(CourtType), nullable=False)
    case_number = Column(String(100), nullable=True)
    year = Column(Integer, nullable=False)
    date_of_filing = Column(Date, nullable=True)
    court_hall = Column(String(50), nullable=True)
    floor_no = Column(String(20), nullable=True)
    classification = Column(String(100), nullable=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    before_judge = Column(String(100), nullable=True)
    referred_by = Column(String(100), nullable=True)
    section_category = Column(String(100), nullable=True)
    priority = Column(SQLEnum(CasePriority), nullable=True) # Changed to SQLEnum
    under_acts = Column(String(255), nullable=True)
    under_sections = Column(String(255), nullable=True)
    fir_police_station = Column(String(100), nullable=True)
    fir_number = Column(String(50), nullable=True)
    fir_year = Column(Integer, nullable=True)
    is_affidavit_filed = Column(SQLEnum(AffidavitStatus), default=AffidavitStatus.no)
    status = Column(String(50), default='active')
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    lawyer = relationship("Lawyer", back_populates="cases")
    client = relationship("Client", back_populates="cases")
    team_assignments = relationship("CaseTeamAssignment", back_populates="case")
    tasks = relationship("Task", back_populates="case")
    appointments = relationship("Appointment", back_populates="case")
    activities = relationship("CaseActivity", back_populates="case")
    invoices = relationship("Invoice", back_populates="case")
    documents = relationship("Document", back_populates="case")
    oic_assignments = relationship("OICAssignment", back_populates="case")
    chat_sessions = relationship("ChatSession", back_populates="case")
    time_entries = relationship("TimeEntry", back_populates="case")

class CaseTeamAssignment(Base):
    __tablename__ = 'case_team_assignments'

    assignment_id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey('cases.case_id'), nullable=False)
    team_member_id = Column(Integer, ForeignKey('team_members.team_member_id'), nullable=False)
    role = Column(String(100), nullable=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)

    case = relationship("Case", back_populates="team_assignments")
    team_member = relationship("TeamMember", back_populates="case_assignments")

class Task(Base):
    __tablename__ = 'tasks'

    task_id = Column(Integer, primary_key=True, index=True)
    lawyer_id = Column(Integer, ForeignKey('lawyers.lawyer_id'), nullable=False)
    case_id = Column(Integer, ForeignKey('cases.case_id'), nullable=True)
    description = Column(Text, nullable=False)
    start_date = Column(DateTime(timezone=True), nullable=False)
    end_date = Column(DateTime(timezone=True), nullable=False)
    is_private = Column(Boolean, default=False)
    status = Column(SQLEnum(TaskStatus), default=TaskStatus.pending)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    lawyer = relationship("Lawyer", back_populates="tasks")
    case = relationship("Case", back_populates="tasks")
    assignments = relationship("TaskAssignment", back_populates="task")

class TaskAssignment(Base):
    __tablename__ = 'task_assignments'

    assignment_id = Column(Integer, primary_key=True, index=True)
    task_id = Column(Integer, ForeignKey('tasks.task_id'), nullable=False)
    team_member_id = Column(Integer, ForeignKey('team_members.team_member_id'), nullable=False)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)

    task = relationship("Task", back_populates="assignments")
    team_member = relationship("TeamMember", back_populates="task_assignments")

class Appointment(Base):
    __tablename__ = 'appointments'

    appointment_id = Column(Integer, primary_key=True, index=True)
    lawyer_id = Column(Integer, ForeignKey('lawyers.lawyer_id'), nullable=False)
    client_id = Column(Integer, ForeignKey('clients.client_id'), nullable=True)
    case_id = Column(Integer, ForeignKey('cases.case_id'), nullable=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    start_date = Column(DateTime(timezone=True), nullable=False)
    end_date = Column(DateTime(timezone=True), nullable=False)
    type = Column(SQLEnum(AppointmentType), nullable=False)
    location = Column(String(255), nullable=False)
    status = Column(SQLEnum(AppointmentStatus), default=AppointmentStatus.scheduled)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    lawyer = relationship("Lawyer", back_populates="appointments")
    client = relationship("Client", back_populates="appointments")
    case = relationship("Case", back_populates="appointments")
    attendees = relationship("AppointmentAttendee", back_populates="appointment")
    documents = relationship("Document", back_populates="appointment")

class AppointmentAttendee(Base):
    __tablename__ = 'appointment_attendees'

    attendee_id = Column(Integer, primary_key=True, index=True)
    appointment_id = Column(Integer, ForeignKey('appointments.appointment_id'), nullable=False)
    team_member_id = Column(Integer, ForeignKey('team_members.team_member_id'), nullable=True)
    client_id = Column(Integer, ForeignKey('clients.client_id'), nullable=True)
    name = Column(String(100), nullable=True)
    email = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)

    appointment = relationship("Appointment", back_populates="attendees")
    team_member = relationship("TeamMember", back_populates="appointment_attendees")
    client = relationship("Client", back_populates="appointment_attendees")

class CaseActivity(Base):
    __tablename__ = 'case_activities'

    activity_id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey('cases.case_id'), nullable=False)
    lawyer_id = Column(Integer, ForeignKey('lawyers.lawyer_id'), nullable=False)
    type = Column(SQLEnum(CaseActivityType), nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    activity_date = Column(DateTime(timezone=True), nullable=False)
    location = Column(String(255), nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    case = relationship("Case", back_populates="activities")
    lawyer = relationship("Lawyer", back_populates="case_activities")

class Invoice(Base):
    __tablename__ = 'invoices'

    invoice_id = Column(Integer, primary_key=True, index=True)
    lawyer_id = Column(Integer, ForeignKey('lawyers.lawyer_id'), nullable=False)
    client_id = Column(Integer, ForeignKey('clients.client_id'), nullable=False)
    case_id = Column(Integer, ForeignKey('cases.case_id'), nullable=True)
    invoice_number = Column(String(50), unique=True, nullable=False)
    issue_date = Column(Date, nullable=False)
    due_date = Column(Date, nullable=False)
    status = Column(SQLEnum(InvoiceStatus), default=InvoiceStatus.draft)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    lawyer = relationship("Lawyer", back_populates="invoices")
    client = relationship("Client", back_populates="invoices")
    case = relationship("Case", back_populates="invoices")
    items = relationship("InvoiceItem", back_populates="invoice")

class InvoiceItem(Base):
    __tablename__ = 'invoice_items'

    item_id = Column(Integer, primary_key=True, index=True)
    invoice_id = Column(Integer, ForeignKey('invoices.invoice_id'), nullable=False)
    description = Column(Text, nullable=False)
    quantity = Column(Integer, default=1)
    rate = Column(Numeric(10, 2), nullable=False)
    amount = Column(Numeric(10, 2), nullable=False)  # Computed column in application logic
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)

    invoice = relationship("Invoice", back_populates="items")

class Document(Base):
    __tablename__ = 'documents'

    document_id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey('cases.case_id'), nullable=True)
    appointment_id = Column(Integer, ForeignKey('appointments.appointment_id'), nullable=True)
    client_id = Column(Integer, ForeignKey('clients.client_id'), nullable=True)
    uploaded_by = Column(Integer, ForeignKey('users.user_id'), nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    file_path = Column(Text, nullable=False)
    file_type = Column(String(100), nullable=True)
    file_size = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    case = relationship("Case", back_populates="documents")
    appointment = relationship("Appointment", back_populates="documents")
    client = relationship("Client", back_populates="documents")
    uploaded_by_user = relationship("User", back_populates="documents")

class Group(Base):
    __tablename__ = 'groups'

    group_id = Column(Integer, primary_key=True, index=True)
    lawyer_id = Column(Integer, ForeignKey('lawyers.lawyer_id'), nullable=False)
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    lawyer = relationship("Lawyer", back_populates="groups")
    members = relationship("GroupMember", back_populates="group")

class GroupMember(Base):
    __tablename__ = 'group_members'

    group_member_id = Column(Integer, primary_key=True, index=True)
    group_id = Column(Integer, ForeignKey('groups.group_id'), nullable=False)
    team_member_id = Column(Integer, ForeignKey('team_members.team_member_id'), nullable=False)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)

    group = relationship("Group", back_populates="members")
    team_member = relationship("TeamMember", back_populates="group_members")

class OICAssignment(Base):
    __tablename__ = 'oic_assignments'

    assignment_id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey('cases.case_id'), nullable=False)
    team_member_id = Column(Integer, ForeignKey('team_members.team_member_id'), nullable=False)
    start_date = Column(DateTime(timezone=True), nullable=False)
    end_date = Column(DateTime(timezone=True), nullable=True)
    is_current = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    case = relationship("Case", back_populates="oic_assignments")
    team_member = relationship("TeamMember", back_populates="oic_assignments")

class ChatSession(Base):
    __tablename__ = 'chat_sessions'

    session_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.user_id'), nullable=False)
    lawyer_id = Column(Integer, ForeignKey('lawyers.lawyer_id'), nullable=True)
    case_id = Column(Integer, ForeignKey('cases.case_id'), nullable=True)
    title = Column(String(255), nullable=False)
    category = Column(SQLEnum(ChatCategory), default=ChatCategory.general)
    is_pinned = Column(Boolean, default=False)
    is_archived = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="chat_sessions")
    lawyer = relationship("Lawyer", back_populates="chat_sessions")
    case = relationship("Case", back_populates="chat_sessions")
    messages = relationship("ChatMessage", back_populates="session")

class ChatMessage(Base):
    __tablename__ = 'chat_messages'

    message_id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey('chat_sessions.session_id'), nullable=False)
    sender_type = Column(SQLEnum(SenderType), nullable=False)
    sender_id = Column(Integer, nullable=False)
    text = Column(Text, nullable=False)
    status = Column(SQLEnum(MessageStatus), nullable=True)
    is_important = Column(Boolean, default=False)
    is_edited = Column(Boolean, default=False)
    case_reference = Column(String(100), nullable=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    session = relationship("ChatSession", back_populates="messages")


class TimeEntry(Base):
    __tablename__ = 'time_entries'

    time_entry_id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey('cases.case_id'), nullable=True)
    lawyer_id = Column(Integer, ForeignKey('lawyers.lawyer_id'), nullable=False)
    description = Column(Text, nullable=False)
    hours = Column(Float, nullable=False)
    date = Column(Date, nullable=False)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    case = relationship("Case", back_populates="time_entries")
    lawyer = relationship("Lawyer", back_populates="time_entries")

class UserSettings(Base):
    __tablename__ = 'user_settings'

    settings_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.user_id'), unique=True, nullable=False)
    notification_settings = Column(JSON, default=dict)
    appearance_settings = Column(JSON, default=dict)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="settings")