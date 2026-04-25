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
    recommended_date = date.today() + timedelta(days=interval_days)
    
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
        if not archive or archive.creator_id != current_user.id:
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
    if not archive or archive.creator_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足"
        )
    
    time_slot = db.query(TimeSlot).filter(TimeSlot.id == time_slot_id).first()
    if not time_slot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="时间段不存在"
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
    db.add(new_appointment)
    db.flush()
    
    schedule.appointment_id = new_appointment.id
    schedule.status = "booked"
    
    db.commit()
    db.refresh(schedule)
    
    return schedule

@router.post("/{schedule_id}/complete", response_model=SecondDoseScheduleResponse)
def complete_second_dose(
    schedule_id: int,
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
    
    schedule.status = "completed"
    db.commit()
    db.refresh(schedule)
    
    return schedule

@router.post("/check-reminders")
def check_and_send_reminders(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    today = date.today()
    seven_days_later = today + timedelta(days=7)
    three_days_later = today + timedelta(days=3)
    one_day_later = today + timedelta(days=1)
    
    reminder_count = 0
    
    schedules_7d = db.query(SecondDoseSchedule).filter(
        SecondDoseSchedule.recommended_date == seven_days_later,
        SecondDoseSchedule.reminder_sent_7d == False,
        SecondDoseSchedule.status == "pending"
    ).all()
    
    for schedule in schedules_7d:
        _send_reminder(schedule, "7天", db)
        schedule.reminder_sent_7d = True
        reminder_count += 1
    
    schedules_3d = db.query(SecondDoseSchedule).filter(
        SecondDoseSchedule.recommended_date == three_days_later,
        SecondDoseSchedule.reminder_sent_3d == False,
        SecondDoseSchedule.status == "pending"
    ).all()
    
    for schedule in schedules_3d:
        _send_reminder(schedule, "3天", db)
        schedule.reminder_sent_3d = True
        reminder_count += 1
    
    schedules_1d = db.query(SecondDoseSchedule).filter(
        SecondDoseSchedule.recommended_date == one_day_later,
        SecondDoseSchedule.reminder_sent_1d == False,
        SecondDoseSchedule.status == "pending"
    ).all()
    
    for schedule in schedules_1d:
        _send_reminder(schedule, "1天", db)
        schedule.reminder_sent_1d = True
        reminder_count += 1
    
    db.commit()
    
    return {"message": f"已发送 {reminder_count} 条提醒"}

def _send_reminder(schedule: SecondDoseSchedule, interval: str, db: Session):
    archive = db.query(Archive).filter(Archive.id == schedule.archive_id).first()
    vaccine = db.query(Vaccine).filter(Vaccine.id == schedule.vaccine_id).first()
    
    if archive and vaccine:
        print(f"{'='*60}")
        print(f"[第二针预约提醒] 时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"提醒类型: 接种前{interval}提醒")
        print(f"接收人: {archive.real_name}")
        print(f"联系电话: {archive.phone or '未提供'}")
        print(f"消息内容:")
        print(f"""
尊敬的{archive.real_name}您好：

您的第一针{vaccine.name}已接种完成，距离推荐的第二针接种时间还有{interval}。

【推荐接种日期】
{schedule.recommended_date.strftime('%Y-%m-%d')}

【注意事项】
1. 请提前预约第二针接种时间
2. 携带身份证前往接种点
3. 如有特殊情况请咨询医生

祝您身体健康！
""")
        print(f"{'='*60}\n")
