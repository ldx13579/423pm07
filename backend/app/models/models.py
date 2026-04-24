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
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    time_slots = relationship("TimeSlot", back_populates="vaccine")
    appointments = relationship("Appointment", back_populates="vaccine")
    vaccination_records = relationship("VaccinationRecord", back_populates="vaccine")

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
