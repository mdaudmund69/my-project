from datetime import datetime, date
from typing import List, Optional, Dict, Any, ForwardRef
from pydantic import BaseModel, Field, ConfigDict

from .models import AccountType, AppointmentStatus, AppointmentType, CaseActivityType, CasePriority, CourtType, InvoiceStatus, TaskStatus, AffidavitStatus, ChatCategory, MessageStatus, SenderType

# --- Auth & User Schemas ---
class Token(BaseModel):
    access_token: str
    token_type: str
    user: Dict[str, Any] # Flexible to include lawyer/client specific data

class UserBase(BaseModel):
    email: str
    full_name: str
    user_type: AccountType
    phone_number: Optional[str] = None

class UserCreate(UserBase):
    password: str

class UserUpdate(BaseModel):
    email: Optional[str] = None
    full_name: Optional[str] = None
    user_type: Optional[AccountType] = None
    phone_number: Optional[str] = None
    password: Optional[str] = None # For password change

class User(UserBase):
    user_id: int
    created_at: datetime
    updated_at: datetime
    last_login: Optional[datetime] = None
    # Additional fields for frontend compatibility and profile data
    name: str = Field(alias="full_name") # Alias for frontend
    accountType: AccountType = Field(alias="user_type") # Alias for frontend
    phone: Optional[str] = Field(None, alias="phone_number") # Alias for frontend
    specialization: Optional[str] = None
    yearsOfExperience: Optional[int] = None
    barNumber: Optional[str] = None
    address: Optional[str] = None
    company: Optional[str] = None # Placeholder if needed
    isEmailVerified: Optional[bool] = True # Assuming verified for now
    twoFactorEnabled: Optional[bool] = False # Assuming not enabled for now

    class Config:
        orm_mode = True
        allow_population_by_field_name = True # Allow using alias for population

class Message(BaseModel):
    message: str

class PasswordReset(BaseModel):
    email: str

class PasswordResetConfirm(BaseModel):
    token: str
    new_password: str

# --- Chat Schemas ---
class ChatMessageBase(BaseModel):
    text: str
    sender_type: SenderType # "user" or "mentor"
    is_important: Optional[bool] = False
    case_reference: Optional[str] = None

class ChatMessageCreate(BaseModel):
    session_id: int
    query_text: str # User's message
    response_text: Optional[str] = None # Mentor's response

class ChatMessage(ChatMessageBase):
    id: int
    session_id: int
    sender_id: int # User ID for both user and mentor (AI mentor uses user's ID)
    timestamp: datetime
    status: Optional[MessageStatus] = None
    editable: bool = False # Frontend specific, not directly from DB
    
    class Config:
        orm_mode = True
        allow_population_by_field_name = True

class ChatSessionBase(BaseModel):
    title: str
    category: Optional[ChatCategory] = ChatCategory.general
    is_pinned: Optional[bool] = False
    is_archived: Optional[bool] = False

class ChatSessionCreate(ChatSessionBase):
    pass

class ChatSessionUpdate(BaseModel):
    title: Optional[str] = None
    category: Optional[ChatCategory] = None
    is_pinned: Optional[bool] = None
    is_archived: Optional[bool] = None

class ChatSession(ChatSessionBase):
    id: int
    user_id: int
    lawyer_id: Optional[int] = None
    case_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime
    lastMessage: Optional[str] = None # For frontend display

    class Config:
        orm_mode = True
        allow_population_by_field_name = True

# --- Dashboard Schemas ---
class RecentActivitySchema(BaseModel):
    id: int
    type: str # e.g., "case", "document", "meeting"
    action: str # e.g., "New case filed", "Document uploaded"
    info: str # e.g., "Case: #123 - Divorce", "File: contract.pdf"
    time: str # ISO format datetime string

class DashboardStatsSchema(BaseModel):
    activeCases: int
    totalClients: int
    upcomingAppointments: int
    totalRevenue: float
    outstandingRevenue: float
    recentActivities: List[RecentActivitySchema]

class ClientCreateSchema(BaseModel):
    name: str
    email: str
    phone: Optional[str] = None
    address: Optional[str] = None
    company: Optional[str] = None

class ClientDashboardSchema(BaseModel):
    client_id: int
    name: str
    email: str
    totalBilled: float
    cases_count: int
    phone: Optional[str] = None
    address: Optional[str] = None
    company: Optional[str] = None

    class Config:
        orm_mode = True

class CaseBillingInfoSchema(BaseModel):
    totalAmount: float
    hourlyRate: float
    totalHours: float

class CaseDashboardSchema(BaseModel):
    case_id: int
    title: str
    case_number: Optional[str] = None  # Make this optional
    priority: str
    client: ClientDashboardSchema
    court: str
    updated_at: datetime
    nextHearing: Optional[datetime] = None
    status: str
    billingInfo: CaseBillingInfoSchema

    class Config:
        orm_mode = True

class AppointmentDashboardSchema(BaseModel):
    appointment_id: int
    title: str
    type: str # Enum value as string
    start_date: datetime
    end_date: Optional[datetime] = None
    description: Optional[str] = None
    location: str
    attendees_count: int
    status: str # Enum value as string
    attendees: List[str] # List of attendee names
    client_id: Optional[int] = None
    case_id: Optional[int] = None
    lawyer_id: Optional[int] = None

    class Config:
        orm_mode = True

# --- Case Schemas ---
class CaseCreate(BaseModel):
    client_id: Optional[int] = None # Made optional for now
    court: CourtType
    caseNumber: Optional[str] = Field(None, alias="case_number")
    year: int
    dateOfFiling: Optional[date] = Field(None, alias="date_of_filing")
    courtHall: Optional[str] = Field(None, alias="court_hall")
    floorNo: Optional[str] = Field(None, alias="floor_no")
    classification: Optional[str] = None
    title: str
    description: Optional[str] = None
    beforeJudge: Optional[str] = Field(None, alias="before_judge")
    referredBy: Optional[str] = Field(None, alias="referred_by")
    sectionCategory: Optional[str] = Field(None, alias="section_category")
    priority: Optional[CasePriority] = None
    underActs: Optional[str] = Field(None, alias="under_acts")
    underSections: Optional[str] = Field(None, alias="under_sections")
    firPoliceStation: Optional[str] = Field(None, alias="fir_police_station")
    firNumber: Optional[str] = Field(None, alias="fir_number")
    firYear: Optional[int] = Field(None, alias="fir_year")
    isAffidavitFiled: Optional[AffidavitStatus] = Field(AffidavitStatus.no, alias="is_affidavit_filed")
    # selectedTeamMembers: str # Not directly mapped to DB model, handled separately if needed

    class Config:
        use_enum_values = True # Convert enums to their values (strings)
        allow_population_by_field_name = True

class CaseUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    court: Optional[str] = None
    case_number: Optional[str] = None
    priority: Optional[str] = None
    status: Optional[str] = None
    before_judge: Optional[str] = None
    referred_by: Optional[str] = None
    section_category: Optional[str] = None
    under_acts: Optional[str] = None
    under_sections: Optional[str] = None
    fir_police_station: Optional[str] = None
    fir_number: Optional[str] = None
    fir_year: Optional[int] = None
    is_affidavit_filed: Optional[str] = None
    court_hall: Optional[str] = None
    floor_no: Optional[str] = None
    classification: Optional[str] = None
    year: Optional[int] = None
    date_of_filing: Optional[str] = None

    class Config:
        use_enum_values = True
        allow_population_by_field_name = True

class CaseDetailsSchema(BaseModel):
    case_id: int
    title: str
    case_number: Optional[str]
    priority: str
    client: ClientDashboardSchema
    court: str
    updated_at: datetime
    nextHearing: Optional[datetime]
    status: str
    billingInfo: CaseBillingInfoSchema
    description: Optional[str]
    created_at: datetime
    assignedLawyers: List[str]
    before_judge: Optional[str]
    referred_by: Optional[str]
    section_category: Optional[str]
    under_acts: Optional[str]
    under_sections: Optional[str]
    fir_police_station: Optional[str]
    fir_number: Optional[str]
    fir_year: Optional[int]
    is_affidavit_filed: str # Enum value as string
    court_hall: Optional[str]
    floor_no: Optional[str]
    classification: Optional[str]
    year: int
    date_of_filing: Optional[date]

    class Config:
        orm_mode = True
        use_enum_values = True
        allow_population_by_field_name = True

class CaseActivityCreate(BaseModel):
    case_id: int
    type: CaseActivityType
    title: str
    description: Optional[str] = None
    activity_date: datetime
    location: Optional[str] = None
    notes: Optional[str] = None

    class Config:
        use_enum_values = True

class CaseActivitySchema(BaseModel):
    activity_id: int
    case_id: int
    lawyer_id: int
    type: str # Enum value as string
    title: str
    description: Optional[str] = None
    activity_date: datetime
    location: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    # Fields from related Case for display
    case_title: str
    case_number: Optional[str]
    case_status: str

    class Config:
        orm_mode = True
        use_enum_values = True

class AppointmentBase(BaseModel):
    title: str
    description: Optional[str] = None
    start_date: datetime
    end_date: datetime
    type: AppointmentType
    location: str
    client_id: Optional[int] = None
    case_id: Optional[int] = None

class AppointmentCreate(AppointmentBase):
    attendees: Optional[List[Dict[str, Any]]] = None

class AppointmentUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    type: Optional[AppointmentType] = None
    location: Optional[str] = None
    status: Optional[AppointmentStatus] = None
    client_id: Optional[int] = None
    case_id: Optional[int] = None
    attendees: Optional[List[Dict[str, Any]]] = None
    
class TeamMemberBase(BaseModel):
    designation: str
    city: str
    mobile: str

class TeamMemberCreate(BaseModel):
    first_name: str
    last_name: str
    email: str
    designation: str
    city: str
    mobile: str

class TeamMemberUpdate(BaseModel):
    designation: Optional[str] = None
    city: Optional[str] = None
    mobile: Optional[str] = None

class UserBaseSchema(BaseModel):
    user_id: int
    email: str
    full_name: Optional[str] = None  # Make optional
    phone_number: Optional[str] = None

    class Config:
        orm_mode = True

class TeamMemberSchema(TeamMemberBase):
    team_member_id: int
    user_id: int
    lawyer_id: int
    created_at: datetime
    updated_at: datetime
    user: UserBaseSchema

    class Config:
        orm_mode = True
        
class Notification(BaseModel):
    id: str
    title: str
    message: str
    type: str  # 'info' | 'warning' | 'error' | 'success'
    read: bool
    createdAt: str
    actionUrl: Optional[str] = None

    class Config:
        orm_mode = True
        

# Forward references removed to avoid circular imports

class DocumentBase(BaseModel):
    title: str
    description: Optional[str] = None
    file_name: str
    file_type: str
    file_size: int

class DocumentCreate(DocumentBase):
    uploaded_by: int
    file_data: bytes
    case_id: Optional[int] = None
    appointment_id: Optional[int] = None
    client_id: Optional[int] = None

# Use string literals for forward references
class Document(DocumentBase):
    document_id: int
    uploaded_by: int
    file_path: str
    created_at: datetime
    updated_at: datetime
    case_id: Optional[int] = None
    appointment_id: Optional[int] = None
    client_id: Optional[int] = None
    uploaded_by_user: Optional["User"] = None
    case: Optional[Dict[str, Any]] = None
    appointment: Optional[Dict[str, Any]] = None
    client: Optional[Dict[str, Any]] = None
    
    model_config = ConfigDict(from_attributes=True)

# Document response schema for frontend
class DocumentResponse(BaseModel):
    document_id: int
    title: str
    description: Optional[str] = None
    file_type: str
    file_size: int
    created_at: datetime
    case_id: Optional[int] = None
    case_title: Optional[str] = None
    client_id: Optional[int] = None
    client_name: Optional[str] = None
    file_path: str

    class Config:
        orm_mode = True

# Update forward references after all classes are defined
Document.model_rebuild()
Document.update_forward_refs()
class TaskBase(BaseModel):
    description: str
    start_date: datetime
    end_date: datetime
    is_private: bool = False
    status: Optional[TaskStatus] = TaskStatus.pending
    case_id: Optional[int] = None

class TaskCreate(TaskBase):
    team_member_ids: Optional[List[int]] = None

class TaskUpdate(BaseModel):
    description: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    is_private: Optional[bool] = None
    status: Optional[TaskStatus] = None
    case_id: Optional[int] = None
    team_member_ids: Optional[List[int]] = None

class TaskSchema(TaskBase):
    task_id: int
    lawyer_id: int
    created_at: datetime
    updated_at: datetime
    case: Optional[Dict[str, Any]] = None
    assignments: List[TeamMemberSchema] = []

    class Config:
        orm_mode = True

# Invoice Schemas
class InvoiceItemBase(BaseModel):
    description: str
    quantity: int
    rate: float
    amount: float

class InvoiceItemCreate(InvoiceItemBase):
    pass

class InvoiceItemSchema(InvoiceItemBase):
    item_id: int
    invoice_id: int
    created_at: datetime

    class Config:
        orm_mode = True

class InvoiceBase(BaseModel):
    client_id: int
    case_id: Optional[int] = None
    invoice_number: str
    issue_date: date
    due_date: date
    status: str = "draft"  # Use string instead of enum to avoid circular import
    notes: Optional[str] = None

class InvoiceCreate(BaseModel):
    clientId: str
    caseId: Optional[str] = None
    dueDate: str
    items: List[InvoiceItemCreate]
    amount: float

class InvoiceUpdate(BaseModel):
    client_id: Optional[int] = None
    case_id: Optional[int] = None
    invoice_number: Optional[str] = None
    issue_date: Optional[date] = None
    due_date: Optional[date] = None
    status: Optional[str] = None  # Use string instead of enum to avoid circular import
    notes: Optional[str] = None
    items: Optional[List[InvoiceItemCreate]] = None

class InvoiceSchema(InvoiceBase):
    invoice_id: int
    lawyer_id: int
    created_at: datetime
    updated_at: datetime
    items: List[InvoiceItemSchema] = []
    client_name: Optional[str] = None
    case_title: Optional[str] = None

    class Config:
        orm_mode = True

# User Profile Update Schemas
class UserProfileUpdate(BaseModel):
    name: str
    email: str
    phone: Optional[str] = None
    address: Optional[str] = None
    specialization: Optional[str] = None
    barNumber: Optional[str] = None
    yearsOfExperience: Optional[int] = None

class PasswordChange(BaseModel):
    current_password: str
    new_password: str
    confirm_password: str

class NotificationSettings(BaseModel):
    email_notifications: bool = True
    push_notifications: bool = True
    case_updates: bool = True
    appointment_reminders: bool = True
    invoice_alerts: bool = True
    team_updates: bool = False

class AppearanceSettings(BaseModel):
    theme: str = "light"
    language: str = "en"
    timezone: str = "UTC-5"
    date_format: str = "MM/DD/YYYY"

class UserSettings(BaseModel):
    user_id: int
    notification_settings: Optional[NotificationSettings] = None
    appearance_settings: Optional[AppearanceSettings] = None
    created_at: datetime
    updated_at: datetime