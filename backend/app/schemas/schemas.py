from datetime import date, time, datetime
from typing import Optional, List
from pydantic import BaseModel, Field
from app.models import UserRole, Gender, AppointmentStatus

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

class TokenData(BaseModel):
    user_id: Optional[int] = None
    role: Optional[UserRole] = None

class UserBase(BaseModel):
    phone: str = Field(..., min_length=11, max_length=11)
    real_name: str = Field(..., min_length=1, max_length=50)

class UserCreate(UserBase):
    password: str = Field(..., min_length=6)
    id_card: Optional[str] = Field(None, min_length=18, max_length=18)
    gender: Optional[Gender] = Gender.MALE
    birth_date: Optional[date] = None
    role: UserRole = UserRole.RESIDENT

class UserUpdate(BaseModel):
    real_name: Optional[str] = None
    id_card: Optional[str] = None
    gender: Optional[Gender] = None
    birth_date: Optional[date] = None
    phone: Optional[str] = None

class UserResponse(UserBase):
    id: int
    id_card: Optional[str]
    gender: Optional[Gender]
    birth_date: Optional[date]
    role: UserRole
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True

class UserLogin(BaseModel):
    phone: str = Field(..., min_length=11, max_length=11)
    password: str = Field(..., min_length=6)

class ArchiveBase(BaseModel):
    real_name: str = Field(..., min_length=1, max_length=50)
    id_card: str = Field(..., min_length=18, max_length=18)
    gender: Gender = Gender.MALE
    birth_date: date
    phone: Optional[str] = None
    relation: str = "本人"
    address: Optional[str] = None
    is_primary: bool = True
    is_active: bool = True

class ArchiveCreate(ArchiveBase):
    pass

class ArchiveUpdate(BaseModel):
    real_name: Optional[str] = None
    id_card: Optional[str] = None
    gender: Optional[Gender] = None
    birth_date: Optional[date] = None
    phone: Optional[str] = None
    relation: Optional[str] = None
    address: Optional[str] = None
    is_primary: Optional[bool] = None
    is_active: Optional[bool] = None

class ArchiveResponse(ArchiveBase):
    id: int
    creator_id: int
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True

class VaccineBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    manufacturer: Optional[str] = None
    dosage: Optional[str] = None
    total_stock: int = Field(default=0, ge=0)
    min_age: int = Field(default=0, ge=0)
    max_age: Optional[int] = Field(None, ge=0)
    applicable_gender: Optional[Gender] = None
    description: Optional[str] = None
    is_active: bool = True

class VaccineCreate(VaccineBase):
    pass

class VaccineUpdate(BaseModel):
    name: Optional[str] = None
    manufacturer: Optional[str] = None
    dosage: Optional[str] = None
    total_stock: Optional[int] = None
    min_age: Optional[int] = None
    max_age: Optional[int] = None
    applicable_gender: Optional[Gender] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None

class VaccineResponse(VaccineBase):
    id: int
    used_stock: int
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True

class VaccinationPointBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    address: str = Field(..., min_length=1, max_length=200)
    contact_phone: Optional[str] = None
    description: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    is_active: bool = True

class VaccinationPointCreate(VaccinationPointBase):
    pass

class VaccinationPointUpdate(BaseModel):
    name: Optional[str] = None
    address: Optional[str] = None
    contact_phone: Optional[str] = None
    description: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    is_active: Optional[bool] = None

class VaccinationPointResponse(VaccinationPointBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True

class TimeSlotBase(BaseModel):
    vaccine_id: int
    point_id: int
    date: date
    start_time: time
    end_time: time
    max_capacity: int = Field(default=10, ge=1)
    is_active: bool = True

class TimeSlotCreate(TimeSlotBase):
    pass

class TimeSlotResponse(TimeSlotBase):
    id: int
    current_count: int
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True

class TimeSlotDetailResponse(TimeSlotResponse):
    vaccine: Optional[VaccineResponse] = None
    point: Optional[VaccinationPointResponse] = None

class AppointmentBase(BaseModel):
    archive_id: int
    vaccine_id: int
    point_id: int
    time_slot_id: int

class AppointmentCreate(AppointmentBase):
    pass

class AppointmentResponse(AppointmentBase):
    id: int
    user_id: int
    appointment_date: date
    qr_code: Optional[str] = None
    status: AppointmentStatus
    reminder_sent_1d: bool
    reminder_sent_0d: bool
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True

class AppointmentDetailResponse(AppointmentResponse):
    archive: Optional[ArchiveResponse] = None
    vaccine: Optional[VaccineResponse] = None
    point: Optional[VaccinationPointResponse] = None

class AppointmentQuery(BaseModel):
    vaccine_id: Optional[int] = None
    point_id: Optional[int] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    status: Optional[AppointmentStatus] = None

class VaccinationRecordBase(BaseModel):
    vaccine_batch: str = Field(..., min_length=1, max_length=100)
    vaccination_site: str = Field(..., min_length=1, max_length=50)
    notes: Optional[str] = None

class VaccinationRecordCreate(VaccinationRecordBase):
    appointment_id: int

class VaccinationRecordResponse(VaccinationRecordBase):
    id: int
    appointment_id: int
    vaccine_id: int
    operator_id: Optional[int] = None
    vaccinated_at: datetime
    created_at: datetime

    class Config:
        from_attributes = True

class VerifyQRCode(BaseModel):
    qr_code: str

class AppointmentStatistics(BaseModel):
    total_appointments: int = 0
    pending_appointments: int = 0
    completed_appointments: int = 0
    cancelled_appointments: int = 0

class PointStatistics(BaseModel):
    point_id: int
    point_name: str
    total_capacity: int = 0
    booked_count: int = 0
    remaining_count: int = 0
    reservation_rate: float = 0.0

class VaccineStatistics(BaseModel):
    vaccine_id: int
    vaccine_name: str
    total_stock: int = 0
    used_stock: int = 0
    remaining_stock: int = 0

from typing import Generic, TypeVar, Optional, List
from app.models import QuestionnaireStatus, QuestionType, RiskLevel

T = TypeVar('T')

class PaginatedResponse(BaseModel, Generic[T]):
    total: int
    skip: int
    limit: int
    data: List[T]

    class Config:
        from_attributes = True

class QuestionBase(BaseModel):
    question_text: str
    question_type: QuestionType = QuestionType.SINGLE_CHOICE
    options: Optional[List[str]] = None
    is_contraindication: bool = False
    risk_level: RiskLevel = RiskLevel.LOW
    contraindication_note: Optional[str] = None
    order: int = 0
    is_required: bool = True

class QuestionCreate(QuestionBase):
    pass

class QuestionUpdate(BaseModel):
    question_text: Optional[str] = None
    question_type: Optional[QuestionType] = None
    options: Optional[List[str]] = None
    is_contraindication: Optional[bool] = None
    risk_level: Optional[RiskLevel] = None
    contraindication_note: Optional[str] = None
    order: Optional[int] = None
    is_required: Optional[bool] = None

class QuestionResponse(QuestionBase):
    id: int
    questionnaire_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class QuestionnaireBase(BaseModel):
    name: str
    description: Optional[str] = None
    vaccine_id: Optional[int] = None
    status: QuestionnaireStatus = QuestionnaireStatus.ACTIVE
    version: int = 1

class QuestionnaireCreate(QuestionnaireBase):
    questions: List[QuestionCreate] = []

class QuestionnaireUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    vaccine_id: Optional[int] = None
    status: Optional[QuestionnaireStatus] = None
    version: Optional[int] = None

class QuestionnaireResponse(QuestionnaireBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    questions: List[QuestionResponse] = []

    class Config:
        from_attributes = True

class QuestionAnswerBase(BaseModel):
    question_id: int
    answer_text: str

class QuestionAnswerCreate(QuestionAnswerBase):
    pass

class QuestionAnswerResponse(QuestionAnswerBase):
    id: int
    response_id: int
    is_contraindication: bool = False
    risk_level: RiskLevel = RiskLevel.LOW
    created_at: datetime

    class Config:
        from_attributes = True

class QuestionnaireResponseBase(BaseModel):
    questionnaire_id: int
    archive_id: int
    appointment_id: Optional[int] = None

class QuestionnaireResponseCreate(QuestionnaireResponseBase):
    answers: List[QuestionAnswerCreate]

class QuestionnaireResponseResponse(QuestionnaireResponseBase):
    id: int
    user_id: int
    overall_risk: RiskLevel = RiskLevel.LOW
    is_eligible: bool = True
    recommendation: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    answers: List[QuestionAnswerResponse] = []

    class Config:
        from_attributes = True

class ObservationRecordBase(BaseModel):
    vaccination_record_id: int
    duration_minutes: int = 30

class ObservationRecordResponse(BaseModel):
    id: int
    vaccination_record_id: int
    start_time: datetime
    end_time: Optional[datetime] = None
    duration_minutes: int = 30
    is_completed: bool = False
    reminder_sent: bool = False
    notes: Optional[str] = None
    remaining_seconds: int = 0
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class SecondDoseScheduleBase(BaseModel):
    first_vaccination_id: int
    archive_id: int
    vaccine_id: int
    recommended_date: date
    interval_days: int = 21

class SecondDoseScheduleResponse(BaseModel):
    id: int
    first_vaccination_id: int
    archive_id: int
    vaccine_id: int
    recommended_date: date
    interval_days: int = 21
    status: str = "pending"
    appointment_id: Optional[int] = None
    reminder_sent_7d: bool = False
    reminder_sent_3d: bool = False
    reminder_sent_1d: bool = False
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class ImportResult(BaseModel):
    total: int
    success: int
    failed: int
    errors: List[str] = []
    imported_ids: List[int] = []

    class Config:
        from_attributes = True
