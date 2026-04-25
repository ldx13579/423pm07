from datetime import datetime
from enum import Enum as PyEnum
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Date, Time, ForeignKey, Enum, Text, Float
from sqlalchemy.orm import relationship
from app.database import Base

class UserRole(str, PyEnum):
    RESIDENT = "resident"
    STAFF = "staff"
    ADMIN = "admin"

class Gender(str, PyEnum):
    MALE = "male"
    FEMALE = "female"

class AppointmentStatus(str, PyEnum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    phone = Column(String(20), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    real_name = Column(String(50), nullable=False)
    id_card = Column(String(18), unique=True, index=True)
    gender = Column(Enum(Gender), default=Gender.MALE)
    birth_date = Column(Date)
    role = Column(Enum(UserRole), default=UserRole.RESIDENT)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    archives = relationship("Archive", back_populates="creator", foreign_keys="Archive.creator_id")
    appointments = relationship("Appointment", back_populates="user")
    vaccinations = relationship("VaccinationRecord", back_populates="operator", foreign_keys="VaccinationRecord.operator_id")
    questionnaire_responses = relationship("QuestionnaireResponse", back_populates="user")

class Archive(Base):
    __tablename__ = "archives"

    id = Column(Integer, primary_key=True, index=True)
    creator_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    real_name = Column(String(50), nullable=False)
    id_card = Column(String(18), index=True, nullable=False)
    gender = Column(Enum(Gender), default=Gender.MALE)
    birth_date = Column(Date, nullable=False)
    phone = Column(String(20))
    relation = Column(String(20), default="本人")
    address = Column(String(200))
    is_primary = Column(Boolean, default=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    creator = relationship("User", back_populates="archives", foreign_keys=[creator_id])
    appointments = relationship("Appointment", back_populates="archive")
    questionnaire_responses = relationship("QuestionnaireResponse", back_populates="archive")
    second_dose_schedules = relationship("SecondDoseSchedule", back_populates="archive")

class Vaccine(Base):
    __tablename__ = "vaccines"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    manufacturer = Column(String(100))
    dosage = Column(String(50))
    total_stock = Column(Integer, default=0)
    used_stock = Column(Integer, default=0)
    min_age = Column(Integer, default=0)
    max_age = Column(Integer)
    applicable_gender = Column(Enum(Gender))
    description = Column(Text)
    is_active = Column(Boolean, default=True)
    dose_count = Column(Integer, default=1)
    interval_days = Column(Integer, default=21)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    time_slots = relationship("TimeSlot", back_populates="vaccine")
    appointments = relationship("Appointment", back_populates="vaccine")
    vaccination_records = relationship("VaccinationRecord", back_populates="vaccine")
    questionnaires = relationship("Questionnaire", back_populates="vaccine")
    second_dose_schedules = relationship("SecondDoseSchedule", back_populates="vaccine")

class VaccinationPoint(Base):
    __tablename__ = "vaccination_points"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    address = Column(String(200), nullable=False)
    contact_phone = Column(String(20))
    description = Column(Text)
    latitude = Column(Float)
    longitude = Column(Float)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    time_slots = relationship("TimeSlot", back_populates="point")
    appointments = relationship("Appointment", back_populates="point")

class TimeSlot(Base):
    __tablename__ = "time_slots"

    id = Column(Integer, primary_key=True, index=True)
    vaccine_id = Column(Integer, ForeignKey("vaccines.id"), nullable=False)
    point_id = Column(Integer, ForeignKey("vaccination_points.id"), nullable=False)
    date = Column(Date, nullable=False, index=True)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    max_capacity = Column(Integer, default=10, nullable=False)
    current_count = Column(Integer, default=0, nullable=False)
    is_active = Column(Boolean, default=True)
    version = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    vaccine = relationship("Vaccine", back_populates="time_slots")
    point = relationship("VaccinationPoint", back_populates="time_slots")
    appointments = relationship("Appointment", back_populates="time_slot")

class Appointment(Base):
    __tablename__ = "appointments"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    archive_id = Column(Integer, ForeignKey("archives.id"), nullable=False)
    vaccine_id = Column(Integer, ForeignKey("vaccines.id"), nullable=False)
    point_id = Column(Integer, ForeignKey("vaccination_points.id"), nullable=False)
    time_slot_id = Column(Integer, ForeignKey("time_slots.id"), nullable=False)
    appointment_date = Column(Date, nullable=False)
    qr_code = Column(String(255), unique=True, index=True)
    status = Column(Enum(AppointmentStatus), default=AppointmentStatus.PENDING)
    reminder_sent_1d = Column(Boolean, default=False)
    reminder_sent_0d = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="appointments")
    archive = relationship("Archive", back_populates="appointments")
    vaccine = relationship("Vaccine", back_populates="appointments")
    point = relationship("VaccinationPoint", back_populates="appointments")
    time_slot = relationship("TimeSlot", back_populates="appointments")
    vaccination_record = relationship("VaccinationRecord", back_populates="appointment", uselist=False)
    questionnaire_response = relationship("QuestionnaireResponse", back_populates="appointment", uselist=False)

class VaccinationRecord(Base):
    __tablename__ = "vaccination_records"

    id = Column(Integer, primary_key=True, index=True)
    appointment_id = Column(Integer, ForeignKey("appointments.id"), nullable=False, unique=True)
    vaccine_id = Column(Integer, ForeignKey("vaccines.id"), nullable=False)
    operator_id = Column(Integer, ForeignKey("users.id"))
    vaccine_batch = Column(String(100), nullable=False)
    vaccination_site = Column(String(50), nullable=False)
    notes = Column(Text)
    vaccinated_at = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)

    appointment = relationship("Appointment", back_populates="vaccination_record")
    vaccine = relationship("Vaccine", back_populates="vaccination_records")
    operator = relationship("User", back_populates="vaccinations", foreign_keys=[operator_id])
    observation_record = relationship("ObservationRecord", back_populates="vaccination_record", uselist=False)
    second_dose_schedule = relationship("SecondDoseSchedule", back_populates="first_vaccination", uselist=False)

class QuestionnaireStatus(str, PyEnum):
    DRAFT = "draft"
    ACTIVE = "active"
    INACTIVE = "inactive"

class QuestionType(str, PyEnum):
    SINGLE_CHOICE = "single_choice"
    MULTIPLE_CHOICE = "multiple_choice"
    BOOLEAN = "boolean"
    TEXT = "text"

class RiskLevel(str, PyEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"

class Questionnaire(Base):
    __tablename__ = "questionnaires"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    description = Column(Text)
    vaccine_id = Column(Integer, ForeignKey("vaccines.id"), nullable=True)
    status = Column(Enum(QuestionnaireStatus), default=QuestionnaireStatus.ACTIVE)
    version = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    questions = relationship("Question", back_populates="questionnaire")
    responses = relationship("QuestionnaireResponse", back_populates="questionnaire")
    vaccine = relationship("Vaccine", back_populates="questionnaires")

class Question(Base):
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, index=True)
    questionnaire_id = Column(Integer, ForeignKey("questionnaires.id"), nullable=False)
    question_text = Column(Text, nullable=False)
    question_type = Column(Enum(QuestionType), default=QuestionType.SINGLE_CHOICE)
    options = Column(Text)
    correct_answer = Column(Text)
    is_contraindication = Column(Boolean, default=False)
    risk_level = Column(Enum(RiskLevel), default=RiskLevel.LOW)
    contraindication_note = Column(Text)
    order = Column(Integer, default=0)
    is_required = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    questionnaire = relationship("Questionnaire", back_populates="questions")
    answers = relationship("QuestionAnswer", back_populates="question")

class QuestionnaireResponse(Base):
    __tablename__ = "questionnaire_responses"

    id = Column(Integer, primary_key=True, index=True)
    questionnaire_id = Column(Integer, ForeignKey("questionnaires.id"), nullable=False)
    archive_id = Column(Integer, ForeignKey("archives.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    appointment_id = Column(Integer, ForeignKey("appointments.id"), nullable=True)
    overall_risk = Column(Enum(RiskLevel), default=RiskLevel.LOW)
    is_eligible = Column(Boolean, default=True)
    recommendation = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    questionnaire = relationship("Questionnaire", back_populates="responses")
    archive = relationship("Archive", back_populates="questionnaire_responses")
    user = relationship("User", back_populates="questionnaire_responses")
    appointment = relationship("Appointment", back_populates="questionnaire_response")
    answers = relationship("QuestionAnswer", back_populates="response")

class QuestionAnswer(Base):
    __tablename__ = "question_answers"

    id = Column(Integer, primary_key=True, index=True)
    response_id = Column(Integer, ForeignKey("questionnaire_responses.id"), nullable=False)
    question_id = Column(Integer, ForeignKey("questions.id"), nullable=False)
    answer_text = Column(Text)
    is_contraindication = Column(Boolean, default=False)
    risk_level = Column(Enum(RiskLevel), default=RiskLevel.LOW)
    created_at = Column(DateTime, default=datetime.utcnow)

    response = relationship("QuestionnaireResponse", back_populates="answers")
    question = relationship("Question", back_populates="answers")

class ObservationRecord(Base):
    __tablename__ = "observation_records"

    id = Column(Integer, primary_key=True, index=True)
    vaccination_record_id = Column(Integer, ForeignKey("vaccination_records.id"), nullable=False, unique=True)
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime)
    duration_minutes = Column(Integer, default=30)
    is_completed = Column(Boolean, default=False)
    reminder_sent = Column(Boolean, default=False)
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    vaccination_record = relationship("VaccinationRecord", back_populates="observation_record")

class SecondDoseSchedule(Base):
    __tablename__ = "second_dose_schedules"

    id = Column(Integer, primary_key=True, index=True)
    first_vaccination_id = Column(Integer, ForeignKey("vaccination_records.id"), nullable=False, unique=True)
    archive_id = Column(Integer, ForeignKey("archives.id"), nullable=False)
    vaccine_id = Column(Integer, ForeignKey("vaccines.id"), nullable=False)
    recommended_date = Column(Date, nullable=False)
    interval_days = Column(Integer, default=21)
    status = Column(String(20), default="pending")
    appointment_id = Column(Integer, ForeignKey("appointments.id"), nullable=True)
    reminder_sent_7d = Column(Boolean, default=False)
    reminder_sent_3d = Column(Boolean, default=False)
    reminder_sent_1d = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    first_vaccination = relationship("VaccinationRecord", foreign_keys=[first_vaccination_id])
    archive = relationship("Archive", foreign_keys=[archive_id])
    vaccine = relationship("Vaccine", foreign_keys=[vaccine_id])
    appointment = relationship("Appointment", foreign_keys=[appointment_id])
