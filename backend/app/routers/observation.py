from datetime import datetime, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    User,
    ObservationRecord,
    VaccinationRecord,
    Archive
)
from app.schemas import (
    ObservationRecordResponse,
    ObservationRecordBase
)
from app.utils.security import get_current_user, require_staff_or_admin, require_admin

router = APIRouter()

@router.post("/start", response_model=ObservationRecordResponse)
def start_observation(
    observation_data: ObservationRecordBase,
    current_user: User = Depends(require_staff_or_admin),
    db: Session = Depends(get_db)
):
    vaccination_record = db.query(VaccinationRecord).filter(
        VaccinationRecord.id == observation_data.vaccination_record_id
    ).first()
    
    if not vaccination_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="接种记录不存在"
        )
    
    existing_observation = db.query(ObservationRecord).filter(
        ObservationRecord.vaccination_record_id == observation_data.vaccination_record_id
    ).first()
    
    if existing_observation:
        if existing_observation.is_completed:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="该接种记录的留观已经完成"
            )
        return _enhance_observation_response(existing_observation)
    
    start_time = datetime.now()
    new_observation = ObservationRecord(
        vaccination_record_id=observation_data.vaccination_record_id,
        start_time=start_time,
        duration_minutes=observation_data.duration_minutes,
        is_completed=False,
        reminder_sent=False
    )
    
    db.add(new_observation)
    db.commit()
    db.refresh(new_observation)
    
    return _enhance_observation_response(new_observation)

@router.get("/{observation_id}", response_model=ObservationRecordResponse)
def get_observation(
    observation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    observation = db.query(ObservationRecord).filter(
        ObservationRecord.id == observation_id
    ).first()
    
    if not observation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="留观记录不存在"
        )
    
    return _enhance_observation_response(observation)

@router.get("/vaccination/{vaccination_record_id}", response_model=ObservationRecordResponse)
def get_observation_by_vaccination(
    vaccination_record_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    observation = db.query(ObservationRecord).filter(
        ObservationRecord.vaccination_record_id == vaccination_record_id
    ).first()
    
    if not observation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="该接种记录没有留观记录"
        )
    
    return _enhance_observation_response(observation)

@router.post("/{observation_id}/complete", response_model=ObservationRecordResponse)
def complete_observation(
    observation_id: int,
    notes: Optional[str] = None,
    current_user: User = Depends(require_staff_or_admin),
    db: Session = Depends(get_db)
):
    observation = db.query(ObservationRecord).filter(
        ObservationRecord.id == observation_id
    ).first()
    
    if not observation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="留观记录不存在"
        )
    
    if observation.is_completed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该留观记录已经完成"
        )
    
    now = datetime.now()
    expected_end = observation.start_time + timedelta(minutes=observation.duration_minutes)
    
    if now < expected_end:
        remaining = (expected_end - now).total_seconds()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"留观时间未满，还需等待 {int(remaining // 60)} 分钟"
        )
    
    observation.is_completed = True
    observation.end_time = now
    if notes:
        observation.notes = notes
    
    db.commit()
    db.refresh(observation)
    
    return _enhance_observation_response(observation)

@router.post("/{observation_id}/remind", response_model=ObservationRecordResponse)
def send_observation_reminder(
    observation_id: int,
    current_user: User = Depends(require_staff_or_admin),
    db: Session = Depends(get_db)
):
    observation = db.query(ObservationRecord).filter(
        ObservationRecord.id == observation_id
    ).first()
    
    if not observation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="留观记录不存在"
        )
    
    if observation.is_completed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该留观记录已经完成"
        )
    
    if observation.reminder_sent:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="提醒已发送"
        )
    
    vaccination_record = db.query(VaccinationRecord).filter(
        VaccinationRecord.id == observation.vaccination_record_id
    ).first()
    
    if vaccination_record:
        archive = db.query(Archive).filter(
            Archive.id == vaccination_record.appointment.archive_id
        ).first()
        
        if archive:
            print(f"{'='*60}")
            print(f"[留观结束提醒] 时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"接收人: {archive.real_name}")
            print(f"联系电话: {archive.phone or '未提供'}")
            print(f"消息内容:")
            print(f"""
尊敬的{archive.real_name}您好：

您的30分钟留观时间已结束，可以安全离开接种点了。

【注意事项】
1. 接种部位24小时内不要沾水
2. 如有不适请及时就医
3. 请按照预约时间完成后续接种

祝您身体健康！
""")
            print(f"{'='*60}\n")
    
    observation.reminder_sent = True
    db.commit()
    db.refresh(observation)
    
    return _enhance_observation_response(observation)

def _enhance_observation_response(observation: ObservationRecord) -> ObservationRecordResponse:
    response = ObservationRecordResponse(
        id=observation.id,
        vaccination_record_id=observation.vaccination_record_id,
        start_time=observation.start_time,
        end_time=observation.end_time,
        duration_minutes=observation.duration_minutes,
        is_completed=observation.is_completed,
        reminder_sent=observation.reminder_sent,
        notes=observation.notes,
        remaining_seconds=0,
        created_at=observation.created_at,
        updated_at=observation.updated_at
    )
    
    if not observation.is_completed:
        now = datetime.now()
        expected_end = observation.start_time + timedelta(minutes=observation.duration_minutes)
        remaining = (expected_end - now).total_seconds()
        response.remaining_seconds = max(0, int(remaining))
    
    return response
