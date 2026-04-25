from typing import List
from datetime import date, datetime, timedelta
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func, and_

from app.database import get_db
from app.models import (
    User,
    Appointment,
    TimeSlot,
    Vaccine,
    VaccinationPoint,
    VaccinationRecord,
    AppointmentStatus,
    UserRole
)
from app.schemas import (
    AppointmentStatistics,
    PointStatistics,
    VaccineStatistics
)
from app.utils.security import require_admin, require_staff_or_admin

router = APIRouter()

@router.get("/statistics/appointments", response_model=AppointmentStatistics)
def get_appointment_statistics(
    current_user: User = Depends(require_staff_or_admin),
    db: Session = Depends(get_db)
):
    total = db.query(func.count(Appointment.id)).scalar()
    pending = db.query(func.count(Appointment.id)).filter(
        Appointment.status == AppointmentStatus.PENDING
    ).scalar()
    completed = db.query(func.count(Appointment.id)).filter(
        Appointment.status == AppointmentStatus.COMPLETED
    ).scalar()
    cancelled = db.query(func.count(Appointment.id)).filter(
        Appointment.status == AppointmentStatus.CANCELLED
    ).scalar()
    
    return AppointmentStatistics(
        total_appointments=total or 0,
        pending_appointments=pending or 0,
        completed_appointments=completed or 0,
        cancelled_appointments=cancelled or 0
    )

@router.get("/statistics/points", response_model=List[PointStatistics])
def get_point_statistics(
    start_date: date = None,
    end_date: date = None,
    current_user: User = Depends(require_staff_or_admin),
    db: Session = Depends(get_db)
):
    if not start_date:
        start_date = date.today()
    if not end_date:
        end_date = start_date + timedelta(days=7)
    
    points = db.query(VaccinationPoint).filter(VaccinationPoint.is_active == True).all()
    result = []
    
    for point in points:
        time_slots = db.query(TimeSlot).filter(
            TimeSlot.point_id == point.id,
            TimeSlot.is_active == True,
            TimeSlot.date.between(start_date, end_date)
        ).all()
        
        total_capacity = sum(slot.max_capacity for slot in time_slots)
        booked_count = sum(slot.current_count for slot in time_slots)
        remaining_count = total_capacity - booked_count
        
        reservation_rate = (booked_count / total_capacity * 100) if total_capacity > 0 else 0.0
        
        result.append(PointStatistics(
            point_id=point.id,
            point_name=point.name,
            total_capacity=total_capacity,
            booked_count=booked_count,
            remaining_count=remaining_count,
            reservation_rate=round(reservation_rate, 2)
        ))
    
    return result

@router.get("/statistics/vaccines", response_model=List[VaccineStatistics])
def get_vaccine_statistics(
    current_user: User = Depends(require_staff_or_admin),
    db: Session = Depends(get_db)
):
    vaccines = db.query(Vaccine).filter(Vaccine.is_active == True).all()
    result = []
    
    for vaccine in vaccines:
        result.append(VaccineStatistics(
            vaccine_id=vaccine.id,
            vaccine_name=vaccine.name,
            total_stock=vaccine.total_stock,
            used_stock=vaccine.used_stock,
            remaining_stock=vaccine.total_stock - vaccine.used_stock
        ))
    
    return result

@router.get("/today-stats")
def get_today_statistics(
    current_user: User = Depends(require_staff_or_admin),
    db: Session = Depends(get_db)
):
    today = date.today()
    
    today_appointments = db.query(Appointment).filter(
        Appointment.appointment_date == today
    ).all()
    
    today_completed = db.query(Appointment).filter(
        Appointment.appointment_date == today,
        Appointment.status == AppointmentStatus.COMPLETED
    ).count()
    
    today_pending = db.query(Appointment).filter(
        Appointment.appointment_date == today,
        Appointment.status.in_([AppointmentStatus.PENDING, AppointmentStatus.CONFIRMED])
    ).count()
    
    time_slots_today = db.query(TimeSlot).filter(
        TimeSlot.date == today,
        TimeSlot.is_active == True
    ).all()
    
    total_capacity = sum(slot.max_capacity for slot in time_slots_today)
    booked_count = sum(slot.current_count for slot in time_slots_today)
    
    return {
        "today": today,
        "total_appointments_today": len(today_appointments),
        "completed_today": today_completed,
        "pending_today": today_pending,
        "total_capacity": total_capacity,
        "booked_count": booked_count,
        "remaining_capacity": total_capacity - booked_count
    }
