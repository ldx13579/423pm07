from typing import List, Optional
from datetime import date, datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import and_

from app.database import get_db
from app.models import (
    User,
    Appointment,
    Archive,
    TimeSlot,
    Vaccine,
    VaccinationPoint,
    AppointmentStatus,
    VaccinationRecord,
    UserRole
)
from app.schemas import (
    AppointmentCreate,
    AppointmentResponse,
    AppointmentDetailResponse,
    AppointmentQuery,
    VerifyQRCode,
    VaccinationRecordCreate,
    VaccinationRecordResponse
)
from app.utils.security import get_current_user, require_staff_or_admin
from app.utils.qrcode_generator import generate_qr_code

router = APIRouter()

@router.post("/", response_model=AppointmentResponse, status_code=status.HTTP_201_CREATED)
def create_appointment(
    appointment_data: AppointmentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    try:
        if not current_user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="您的账户已被禁用"
            )
        
        archive = db.query(Archive).filter(Archive.id == appointment_data.archive_id).first()
        if not archive:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="接种档案不存在"
            )
        
        if not archive.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="该接种档案已被禁用"
            )
        
        if archive.creator_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="权限不足"
            )
        
        time_slot = db.query(TimeSlot).filter(
            TimeSlot.id == appointment_data.time_slot_id
        ).with_for_update().first()
        
        if not time_slot:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="时间段不存在"
            )
        
        if not time_slot.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="该时间段已关闭预约"
            )
        
        if time_slot.vaccine_id != appointment_data.vaccine_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="疫苗ID不匹配"
            )
        
        if time_slot.point_id != appointment_data.point_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="接种点ID不匹配"
            )
        
        if time_slot.current_count >= time_slot.max_capacity:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="该时间段已满"
            )
        
        vaccine = db.query(Vaccine).filter(Vaccine.id == appointment_data.vaccine_id).first()
        if vaccine.total_stock - vaccine.used_stock <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="该疫苗库存不足"
            )
        
        existing_appointment = db.query(Appointment).filter(
            Appointment.archive_id == appointment_data.archive_id,
            Appointment.vaccine_id == appointment_data.vaccine_id,
            Appointment.status.in_([AppointmentStatus.PENDING, AppointmentStatus.CONFIRMED])
        ).first()
        if existing_appointment:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="该人员已有该疫苗的待处理预约"
            )
        
        qr_code = generate_qr_code(current_user.id, appointment_data.archive_id)
        
        new_appointment = Appointment(
            user_id=current_user.id,
            qr_code=qr_code,
            appointment_date=time_slot.date,
            **appointment_data.model_dump()
        )
        
        time_slot.current_count += 1
        time_slot.version += 1
        
        db.add(new_appointment)
        db.commit()
        db.refresh(new_appointment)
        
        return new_appointment
        
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"预约失败: {str(e)}"
        )

@router.get("/", response_model=List[AppointmentDetailResponse])
def get_user_appointments(
    status: Optional[AppointmentStatus] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(Appointment).filter(Appointment.user_id == current_user.id)
    
    if status is not None:
        query = query.filter(Appointment.status == status)
    if start_date is not None:
        query = query.filter(Appointment.appointment_date >= start_date)
    if end_date is not None:
        query = query.filter(Appointment.appointment_date <= end_date)
    
    appointments = query.order_by(Appointment.appointment_date.desc()).all()
    return appointments

@router.get("/{appointment_id}", response_model=AppointmentDetailResponse)
def get_appointment(
    appointment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    appointment = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appointment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="预约不存在"
        )
    
    if appointment.user_id != current_user.id and current_user.role not in [UserRole.ADMIN, UserRole.STAFF]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足"
        )
    
    return appointment

@router.post("/{appointment_id}/cancel", response_model=AppointmentResponse)
def cancel_appointment(
    appointment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    appointment = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appointment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="预约不存在"
        )
    
    if appointment.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足"
        )
    
    if appointment.status not in [AppointmentStatus.PENDING, AppointmentStatus.CONFIRMED]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该预约无法取消"
        )
    
    time_slot = db.query(TimeSlot).filter(TimeSlot.id == appointment.time_slot_id).first()
    if time_slot and time_slot.current_count > 0:
        time_slot.current_count -= 1
    
    appointment.status = AppointmentStatus.CANCELLED
    db.commit()
    db.refresh(appointment)
    
    return appointment

@router.post("/verify-qr", response_model=AppointmentDetailResponse)
def verify_qr_code(
    verify_data: VerifyQRCode,
    current_user: User = Depends(require_staff_or_admin),
    db: Session = Depends(get_db)
):
    appointment = db.query(Appointment).filter(Appointment.qr_code == verify_data.qr_code).first()
    if not appointment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="无效的预约码"
        )
    
    if appointment.status != AppointmentStatus.CONFIRMED and appointment.status != AppointmentStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"预约状态异常: {appointment.status.value}"
        )
    
    today = date.today()
    if appointment.appointment_date != today:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"该预约的接种日期为 {appointment.appointment_date}，不是今天"
        )
    
    time_slot = db.query(TimeSlot).filter(TimeSlot.id == appointment.time_slot_id).first()
    if not time_slot or not time_slot.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该预约的时间段已无效"
        )
    
    point = db.query(VaccinationPoint).filter(VaccinationPoint.id == appointment.point_id).first()
    if not point or not point.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该预约的接种点已无效"
        )
    
    now = datetime.now().time()
    if now < time_slot.start_time:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"该预约时间段为 {time_slot.start_time} - {time_slot.end_time}，尚未到核销时间"
        )
    
    return appointment

@router.post("/complete", response_model=VaccinationRecordResponse)
def complete_vaccination(
    record_data: VaccinationRecordCreate,
    current_user: User = Depends(require_staff_or_admin),
    db: Session = Depends(get_db)
):
    from app.models import ObservationRecord, SecondDoseSchedule
    
    appointment = db.query(Appointment).filter(Appointment.id == record_data.appointment_id).first()
    if not appointment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="预约不存在"
        )
    
    if appointment.status not in [AppointmentStatus.PENDING, AppointmentStatus.CONFIRMED]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该预约无法完成接种"
        )
    
    existing_record = db.query(VaccinationRecord).filter(
        VaccinationRecord.appointment_id == record_data.appointment_id
    ).first()
    if existing_record:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该预约已完成接种"
        )
    
    vaccine = db.query(Vaccine).filter(Vaccine.id == appointment.vaccine_id).first()
    if not vaccine:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="该预约的疫苗信息不存在"
        )
    
    if not vaccine.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"该疫苗({vaccine.name})已被禁用，无法完成接种"
        )
    
    if vaccine.total_stock - vaccine.used_stock <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"该疫苗({vaccine.name})库存不足"
        )
    
    vaccine.used_stock += 1
    appointment.status = AppointmentStatus.COMPLETED
    
    new_record = VaccinationRecord(
        appointment_id=record_data.appointment_id,
        vaccine_id=appointment.vaccine_id,
        operator_id=current_user.id,
        vaccine_batch=record_data.vaccine_batch,
        vaccination_site=record_data.vaccination_site,
        notes=record_data.notes
    )
    
    db.add(new_record)
    db.flush()
    
    start_time = datetime.now()
    observation = ObservationRecord(
        vaccination_record_id=new_record.id,
        start_time=start_time,
        duration_minutes=30,
        is_completed=False,
        reminder_sent=False
    )
    db.add(observation)
    
    if vaccine.dose_count > 1:
        existing_schedule = db.query(SecondDoseSchedule).filter(
            SecondDoseSchedule.first_vaccination_id == new_record.id
        ).first()
        
        if not existing_schedule:
            interval_days = vaccine.interval_days
            recommended_date = date.today() + timedelta(days=interval_days)
            
            new_schedule = SecondDoseSchedule(
                first_vaccination_id=new_record.id,
                archive_id=appointment.archive_id,
                vaccine_id=vaccine.id,
                recommended_date=recommended_date,
                interval_days=interval_days,
                status="pending"
            )
            db.add(new_schedule)
    
    db.commit()
    db.refresh(new_record)
    
    return new_record

@router.get("/all", response_model=List[AppointmentDetailResponse])
def get_all_appointments(
    point_id: Optional[int] = None,
    vaccine_id: Optional[int] = None,
    status: Optional[AppointmentStatus] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    current_user: User = Depends(require_staff_or_admin),
    db: Session = Depends(get_db)
):
    query = db.query(Appointment)
    
    if point_id is not None:
        query = query.filter(Appointment.point_id == point_id)
    if vaccine_id is not None:
        query = query.filter(Appointment.vaccine_id == vaccine_id)
    if status is not None:
        query = query.filter(Appointment.status == status)
    if start_date is not None:
        query = query.filter(Appointment.appointment_date >= start_date)
    if end_date is not None:
        query = query.filter(Appointment.appointment_date <= end_date)
    
    appointments = query.order_by(Appointment.appointment_date.desc()).all()
    return appointments
