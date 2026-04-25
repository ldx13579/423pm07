from datetime import date, datetime, timedelta
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    User,
    SecondDoseSchedule,
    VaccinationRecord,
    Vaccine,
    Archive,
    Appointment,
    TimeSlot,
    AppointmentStatus
)
from app.schemas import (
    SecondDoseScheduleResponse,
    SecondDoseScheduleBase,
    PaginatedResponse
)
from app.utils.security import get_current_user, require_staff_or_admin, require_admin

router = APIRouter()

def _verify_archive_access(
    current_user: User,
    archive: Archive,
    require_admin: bool = False
) -> bool:
    if current_user.role in ['admin', 'staff']:
        return True
    
    if require_admin:
        return False
    
    if archive.creator_id == current_user.id:
        return True
    
    return False

@router.post("/create-from-vaccination", response_model=SecondDoseScheduleResponse)
def create_second_dose_schedule(
    vaccination_record_id: int,
    current_user: User = Depends(require_staff_or_admin),
    db: Session = Depends(get_db)
):
    vaccination_record = db.query(VaccinationRecord).filter(
        VaccinationRecord.id == vaccination_record_id
    ).first()
    
    if not vaccination_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="接种记录不存在"
        )
    
    existing_schedule = db.query(SecondDoseSchedule).filter(
        SecondDoseSchedule.first_vaccination_id == vaccination_record_id
    ).first()
    
    if existing_schedule:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该接种记录已存在第二针预约计划"
        )
    
    vaccine = db.query(Vaccine).filter(
        Vaccine.id == vaccination_record.vaccine_id
    ).first()
    
    if not vaccine:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="疫苗信息不存在"
        )
    
    if vaccine.dose_count <= 1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该疫苗只需要接种1剂，无需第二针"
        )
    
    appointment = vaccination_record.appointment
    if not appointment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="预约信息不存在"
        )
    
    archive = appointment.archive
    if not archive:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="接种档案不存在"
        )
    
    interval_days = vaccine.interval_days
    
    first_vaccination_date = vaccination_record.vaccinated_at.date()
    recommended_date = first_vaccination_date + timedelta(days=interval_days)
    
    new_schedule = SecondDoseSchedule(
        first_vaccination_id=vaccination_record_id,
        archive_id=archive.id,
        vaccine_id=vaccine.id,
        recommended_date=recommended_date,
        interval_days=interval_days,
        status="pending"
    )
    
    db.add(new_schedule)
    db.commit()
    db.refresh(new_schedule)
    
    return new_schedule

@router.get("/", response_model=PaginatedResponse[SecondDoseScheduleResponse])
def get_second_dose_schedules(
    skip: int = 0,
    limit: int = 100,
    status: Optional[str] = None,
    current_user: User = Depends(require_staff_or_admin),
    db: Session = Depends(get_db)
):
    query = db.query(SecondDoseSchedule)
    
    if status:
        query = query.filter(SecondDoseSchedule.status == status)
    
    total = query.count()
    schedules = query.offset(skip).limit(limit).all()
    
    return PaginatedResponse(
        total=total,
        skip=skip,
        limit=limit,
        data=schedules
    )

@router.get("/my", response_model=List[SecondDoseScheduleResponse])
def get_my_second_dose_schedules(
    status: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(SecondDoseSchedule).join(Archive).filter(
        Archive.creator_id == current_user.id
    )
    
    if status:
        query = query.filter(SecondDoseSchedule.status == status)
    
    schedules = query.order_by(SecondDoseSchedule.recommended_date).all()
    return schedules

@router.get("/{schedule_id}", response_model=SecondDoseScheduleResponse)
def get_second_dose_schedule(
    schedule_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    schedule = db.query(SecondDoseSchedule).filter(
        SecondDoseSchedule.id == schedule_id
    ).first()
    
    if not schedule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="第二针预约计划不存在"
        )
    
    if current_user.role not in ['admin', 'staff']:
        archive = db.query(Archive).filter(Archive.id == schedule.archive_id).first()
        if not archive or not _verify_archive_access(current_user, archive):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="权限不足"
            )
    
    return schedule

@router.post("/{schedule_id}/book", response_model=SecondDoseScheduleResponse)
def book_second_dose(
    schedule_id: int,
    time_slot_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    try:
        schedule = db.query(SecondDoseSchedule).filter(
            SecondDoseSchedule.id == schedule_id
        ).first()
        
        if not schedule:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="第二针预约计划不存在"
            )
        
        if schedule.status == "completed":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="该第二针已完成接种"
            )
        
        if schedule.status == "booked" and schedule.appointment_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="该第二针已预约"
            )
        
        archive = db.query(Archive).filter(Archive.id == schedule.archive_id).first()
        if not archive or not _verify_archive_access(current_user, archive):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="权限不足"
            )
        
        time_slot = db.query(TimeSlot).filter(
            TimeSlot.id == time_slot_id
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
        
        if time_slot.vaccine_id != schedule.vaccine_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="该时间段的疫苗与第二针疫苗不匹配"
            )
        
        if time_slot.current_count >= time_slot.max_capacity:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="该时间段已满"
            )
        
        existing_appointment = db.query(Appointment).filter(
            Appointment.archive_id == schedule.archive_id,
            Appointment.vaccine_id == schedule.vaccine_id,
            Appointment.status.in_([AppointmentStatus.PENDING, AppointmentStatus.CONFIRMED])
        ).first()
        
        if existing_appointment:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="该人员已有该疫苗的待处理预约"
            )
        
        from app.utils.qrcode_generator import generate_qr_code
        qr_code = generate_qr_code(current_user.id, schedule.archive_id)
        
        new_appointment = Appointment(
            user_id=current_user.id,
            archive_id=schedule.archive_id,
            vaccine_id=schedule.vaccine_id,
            point_id=time_slot.point_id,
            time_slot_id=time_slot.id,
            appointment_date=time_slot.date,
            qr_code=qr_code,
            status=AppointmentStatus.CONFIRMED
        )
        
        time_slot.current_count += 1
        time_slot.version += 1
        
        db.add(new_appointment)
        db.flush()
        
        schedule.appointment_id = new_appointment.id
        schedule.status = "booked"
        
        db.commit()
        db.refresh(schedule)
        
        return schedule
        
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"预约失败: {str(e)}"
        )

@router.post("/{schedule_id}/complete", response_model=SecondDoseScheduleResponse)
def complete_second_dose(
    schedule_id: int,
    vaccination_record_id: Optional[int] = None,
    current_user: User = Depends(require_staff_or_admin),
    db: Session = Depends(get_db)
):
    schedule = db.query(SecondDoseSchedule).filter(
        SecondDoseSchedule.id == schedule_id
    ).first()
    
    if not schedule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="第二针预约计划不存在"
        )
    
    if schedule.status == "completed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该第二针已完成接种"
        )
    
    if vaccination_record_id:
        vaccination_record = db.query(VaccinationRecord).filter(
            VaccinationRecord.id == vaccination_record_id
        ).first()
        
        if not vaccination_record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="接种记录不存在"
            )
        
        if vaccination_record.appointment_id != schedule.appointment_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="接种记录与预约不匹配"
            )
        
        schedule.second_vaccination_id = vaccination_record_id
        schedule.actual_date = vaccination_record.vaccinated_at.date()
    else:
        if schedule.appointment:
            schedule.actual_date = date.today()
    
    schedule.status = "completed"
    db.commit()
    db.refresh(schedule)
    
    return schedule

@router.post("/check-reminders")
def check_and_send_reminders(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    from app.services.notification_service import NotificationService
    
    results = NotificationService.run_all_reminder_tasks(db)
    
    return {"message": "提醒检查完成", "results": results}

@router.post("/run-task/{task_name}")
def run_task_manually(
    task_name: str,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    from app.services.notification_service import NotificationService
    
    valid_tasks = ['daily', 'appointment', 'second_dose', 'observation']
    if task_name not in valid_tasks:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"无效的任务名称，可选值: {valid_tasks}"
        )
    
    results = {}
    
    if task_name == 'daily':
        results = NotificationService.run_all_reminder_tasks(db)
    elif task_name == 'appointment':
        results = NotificationService.check_and_send_appointment_reminders(db)
    elif task_name == 'second_dose':
        results = NotificationService.check_and_send_second_dose_reminders(db)
    elif task_name == 'observation':
        results = NotificationService.check_and_send_observation_reminders(db)
    
    return {"message": f"任务 {task_name} 执行完成", "results": results}
