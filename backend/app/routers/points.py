from typing import List, Optional
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, VaccinationPoint, TimeSlot, Vaccine
from app.schemas import (
    VaccinationPointCreate,
    VaccinationPointResponse,
    VaccinationPointUpdate,
    TimeSlotCreate,
    TimeSlotResponse,
    TimeSlotDetailResponse,
    PaginatedResponse
)
from app.utils.security import get_current_user, require_admin, require_staff_or_admin

router = APIRouter()

@router.post("/", response_model=VaccinationPointResponse, status_code=status.HTTP_201_CREATED)
def create_point(
    point_data: VaccinationPointCreate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    new_point = VaccinationPoint(**point_data.model_dump())
    db.add(new_point)
    db.commit()
    db.refresh(new_point)
    
    return new_point

@router.get("/", response_model=PaginatedResponse[VaccinationPointResponse])
def get_points(
    skip: int = 0,
    limit: int = 100,
    is_active: Optional[bool] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(VaccinationPoint)
    
    if is_active is not None:
        query = query.filter(VaccinationPoint.is_active == is_active)
    
    total = query.count()
    points = query.offset(skip).limit(limit).all()
    
    return PaginatedResponse(
        total=total,
        skip=skip,
        limit=limit,
        data=points
    )

@router.get("/{point_id}", response_model=VaccinationPointResponse)
def get_point(
    point_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    point = db.query(VaccinationPoint).filter(VaccinationPoint.id == point_id).first()
    if not point:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="接种点不存在"
        )
    
    return point

@router.put("/{point_id}", response_model=VaccinationPointResponse)
def update_point(
    point_id: int,
    point_data: VaccinationPointUpdate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    point = db.query(VaccinationPoint).filter(VaccinationPoint.id == point_id).first()
    if not point:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="接种点不存在"
        )
    
    update_data = point_data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(point, key, value)
    
    db.commit()
    db.refresh(point)
    
    return point

@router.delete("/{point_id}", status_code=status.HTTP_204_NO_CONTENT)
def deactivate_point(
    point_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    point = db.query(VaccinationPoint).filter(VaccinationPoint.id == point_id).first()
    if not point:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="接种点不存在"
        )
    
    point.is_active = False
    
    db.query(TimeSlot).filter(
        TimeSlot.point_id == point_id,
        TimeSlot.is_active == True
    ).update(
        {"is_active": False},
        synchronize_session="fetch"
    )
    
    db.commit()
    
    return None

@router.post("/{point_id}/time-slots", response_model=TimeSlotResponse, status_code=status.HTTP_201_CREATED)
def create_time_slot(
    point_id: int,
    time_slot_data: TimeSlotCreate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    if time_slot_data.point_id != point_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="接种点ID不匹配"
        )
    
    point = db.query(VaccinationPoint).filter(VaccinationPoint.id == point_id).first()
    if not point:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="接种点不存在"
        )
    
    vaccine = db.query(Vaccine).filter(Vaccine.id == time_slot_data.vaccine_id).first()
    if not vaccine:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="疫苗不存在"
        )
    
    existing_slot = db.query(TimeSlot).filter(
        TimeSlot.point_id == point_id,
        TimeSlot.vaccine_id == time_slot_data.vaccine_id,
        TimeSlot.date == time_slot_data.date,
        TimeSlot.start_time == time_slot_data.start_time
    ).first()
    if existing_slot:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该时间段已存在"
        )
    
    new_slot = TimeSlot(**time_slot_data.model_dump())
    db.add(new_slot)
    db.commit()
    db.refresh(new_slot)
    
    return new_slot

@router.get("/{point_id}/time-slots", response_model=List[TimeSlotDetailResponse])
def get_time_slots(
    point_id: int,
    vaccine_id: Optional[int] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    is_active: Optional[bool] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(TimeSlot).filter(TimeSlot.point_id == point_id)
    
    if vaccine_id is not None:
        query = query.filter(TimeSlot.vaccine_id == vaccine_id)
    if start_date is not None:
        query = query.filter(TimeSlot.date >= start_date)
    if end_date is not None:
        query = query.filter(TimeSlot.date <= end_date)
    if is_active is not None:
        query = query.filter(TimeSlot.is_active == is_active)
    
    slots = query.order_by(TimeSlot.date, TimeSlot.start_time).all()
    return slots

@router.delete("/time-slots/{slot_id}", status_code=status.HTTP_204_NO_CONTENT)
def deactivate_time_slot(
    slot_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    slot = db.query(TimeSlot).filter(TimeSlot.id == slot_id).first()
    if not slot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="时间段不存在"
        )
    
    slot.is_active = False
    db.commit()
    
    return None
