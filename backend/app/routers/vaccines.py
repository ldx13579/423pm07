from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, Vaccine
from app.schemas import VaccineCreate, VaccineResponse, VaccineUpdate, PaginatedResponse
from app.utils.security import get_current_user, require_admin, require_staff_or_admin

router = APIRouter()

@router.post("/", response_model=VaccineResponse, status_code=status.HTTP_201_CREATED)
def create_vaccine(
    vaccine_data: VaccineCreate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    new_vaccine = Vaccine(**vaccine_data.model_dump())
    db.add(new_vaccine)
    db.commit()
    db.refresh(new_vaccine)
    
    return new_vaccine

@router.get("/", response_model=PaginatedResponse[VaccineResponse])
def get_vaccines(
    skip: int = 0,
    limit: int = 100,
    is_active: Optional[bool] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(Vaccine)
    
    if is_active is not None:
        query = query.filter(Vaccine.is_active == is_active)
    
    total = query.count()
    vaccines = query.offset(skip).limit(limit).all()
    
    return PaginatedResponse(
        total=total,
        skip=skip,
        limit=limit,
        data=vaccines
    )

@router.get("/{vaccine_id}", response_model=VaccineResponse)
def get_vaccine(
    vaccine_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    vaccine = db.query(Vaccine).filter(Vaccine.id == vaccine_id).first()
    if not vaccine:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="疫苗不存在"
        )
    
    return vaccine

@router.put("/{vaccine_id}", response_model=VaccineResponse)
def update_vaccine(
    vaccine_id: int,
    vaccine_data: VaccineUpdate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    vaccine = db.query(Vaccine).filter(Vaccine.id == vaccine_id).first()
    if not vaccine:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="疫苗不存在"
        )
    
    update_data = vaccine_data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(vaccine, key, value)
    
    db.commit()
    db.refresh(vaccine)
    
    return vaccine

@router.delete("/{vaccine_id}", status_code=status.HTTP_204_NO_CONTENT)
def deactivate_vaccine(
    vaccine_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    vaccine = db.query(Vaccine).filter(Vaccine.id == vaccine_id).first()
    if not vaccine:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="疫苗不存在"
        )
    
    vaccine.is_active = False
    db.commit()
    
    return None

@router.post("/{vaccine_id}/add-stock", response_model=VaccineResponse)
def add_vaccine_stock(
    vaccine_id: int,
    quantity: int,
    current_user: User = Depends(require_staff_or_admin),
    db: Session = Depends(get_db)
):
    if quantity <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="添加数量必须大于0"
        )
    
    vaccine = db.query(Vaccine).filter(Vaccine.id == vaccine_id).first()
    if not vaccine:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="疫苗不存在"
        )
    
    vaccine.total_stock += quantity
    db.commit()
    db.refresh(vaccine)
    
    return vaccine
