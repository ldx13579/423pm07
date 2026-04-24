from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, Archive
from app.schemas import ArchiveCreate, ArchiveResponse, ArchiveUpdate
from app.utils.security import get_current_user

router = APIRouter()

@router.post("/", response_model=ArchiveResponse, status_code=status.HTTP_201_CREATED)
def create_archive(
    archive_data: ArchiveCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if archive_data.is_primary:
        existing_primary = db.query(Archive).filter(
            Archive.creator_id == current_user.id,
            Archive.is_primary == True
        ).first()
        if existing_primary:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="已存在主档案，请先取消原有主档案或设置新档案为非主档案"
            )
    
    existing_id_card = db.query(Archive).filter(
        Archive.creator_id == current_user.id,
        Archive.id_card == archive_data.id_card
    ).first()
    if existing_id_card:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该身份证号已存在档案"
        )
    
    new_archive = Archive(
        creator_id=current_user.id,
        **archive_data.model_dump()
    )
    
    db.add(new_archive)
    db.commit()
    db.refresh(new_archive)
    
    return new_archive

@router.get("/", response_model=List[ArchiveResponse])
def get_user_archives(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    archives = db.query(Archive).filter(
        Archive.creator_id == current_user.id,
        Archive.is_active == True
    ).all()
    return archives

@router.get("/{archive_id}", response_model=ArchiveResponse)
def get_archive(
    archive_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    archive = db.query(Archive).filter(Archive.id == archive_id).first()
    if not archive:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="档案不存在"
        )
    
    if not archive.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="档案不存在"
        )
    
    if archive.creator_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足"
        )
    
    return archive

@router.put("/{archive_id}", response_model=ArchiveResponse)
def update_archive(
    archive_id: int,
    archive_data: ArchiveUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    archive = db.query(Archive).filter(Archive.id == archive_id).first()
    if not archive:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="档案不存在"
        )
    
    if archive.creator_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足"
        )
    
    update_data = archive_data.model_dump(exclude_unset=True)
    
    if update_data.get("is_primary") and not archive.is_primary:
        existing_primary = db.query(Archive).filter(
            Archive.creator_id == current_user.id,
            Archive.is_primary == True,
            Archive.id != archive_id
        ).first()
        if existing_primary:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="已存在主档案，请先取消原有主档案"
            )
    
    if "id_card" in update_data and update_data["id_card"] != archive.id_card:
        existing_id_card = db.query(Archive).filter(
            Archive.creator_id == current_user.id,
            Archive.id_card == update_data["id_card"],
            Archive.id != archive_id
        ).first()
        if existing_id_card:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="该身份证号已存在其他档案"
            )
    
    for key, value in update_data.items():
        setattr(archive, key, value)
    
    db.commit()
    db.refresh(archive)
    
    return archive

@router.delete("/{archive_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_archive(
    archive_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    archive = db.query(Archive).filter(Archive.id == archive_id).first()
    if not archive:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="档案不存在"
        )
    
    if archive.creator_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足"
        )
    
    archive.is_active = False
    db.commit()
    
    return None
