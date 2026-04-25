import json
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
from sqlalchemy.orm import joinedload

from app.database import get_db
from app.models import (
    User,
    Questionnaire,
    Question,
    QuestionnaireResponse as QuestionnaireResponseModel,
    QuestionAnswer,
    Archive,
    Vaccine,
    QuestionnaireStatus,
    QuestionType,
    RiskLevel
)
from app.schemas import (
    QuestionnaireCreate,
    QuestionnaireUpdate,
    QuestionnaireResponse as QuestionnaireResponseSchema,
    QuestionnaireResponseCreate,
    QuestionnaireResponseResponse,
    PaginatedResponse
)
from app.utils.security import get_current_user, require_admin, require_staff_or_admin

router = APIRouter()

@router.post("/", response_model=QuestionnaireResponseSchema, status_code=status.HTTP_201_CREATED)
def create_questionnaire(
    questionnaire_data: QuestionnaireCreate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    if questionnaire_data.vaccine_id:
        vaccine = db.query(Vaccine).filter(Vaccine.id == questionnaire_data.vaccine_id).first()
        if not vaccine:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="疫苗不存在"
            )
    
    new_questionnaire = Questionnaire(
        name=questionnaire_data.name,
        description=questionnaire_data.description,
        vaccine_id=questionnaire_data.vaccine_id,
        status=questionnaire_data.status,
        version=questionnaire_data.version
    )
    db.add(new_questionnaire)
    db.flush()
    
    for question_data in questionnaire_data.questions:
        options_json = json.dumps(question_data.options) if question_data.options else None
        new_question = Question(
            questionnaire_id=new_questionnaire.id,
            question_text=question_data.question_text,
            question_type=question_data.question_type,
            options=options_json,
            is_contraindication=question_data.is_contraindication,
            risk_level=question_data.risk_level,
            contraindication_note=question_data.contraindication_note,
            order=question_data.order,
            is_required=question_data.is_required
        )
        db.add(new_question)
    
    db.commit()
    db.refresh(new_questionnaire)
    
    return new_questionnaire

@router.get("/", response_model=PaginatedResponse[QuestionnaireResponseSchema])
def get_questionnaires(
    skip: int = 0,
    limit: int = 100,
    vaccine_id: Optional[int] = None,
    status: Optional[QuestionnaireStatus] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(Questionnaire)
    
    if vaccine_id is not None:
        query = query.filter(Questionnaire.vaccine_id == vaccine_id)
    if status is not None:
        query = query.filter(Questionnaire.status == status)
    
    total = query.count()
    questionnaires = query.offset(skip).limit(limit).all()
    
    return PaginatedResponse(
        total=total,
        skip=skip,
        limit=limit,
        data=questionnaires
    )

@router.get("/{questionnaire_id}", response_model=QuestionnaireResponseSchema)
def get_questionnaire(
    questionnaire_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    questionnaire = db.query(Questionnaire).filter(
        Questionnaire.id == questionnaire_id
    ).first()
    
    if not questionnaire:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="问卷不存在"
        )
    
    return questionnaire

@router.get("/vaccine/{vaccine_id}/active", response_model=QuestionnaireResponseSchema)
def get_active_questionnaire_for_vaccine(
    vaccine_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    questionnaire = db.query(Questionnaire).filter(
        Questionnaire.vaccine_id == vaccine_id,
        Questionnaire.status == QuestionnaireStatus.ACTIVE
    ).order_by(Questionnaire.version.desc()).first()
    
    if not questionnaire:
        questionnaire = db.query(Questionnaire).filter(
            Questionnaire.vaccine_id.is_(None),
            Questionnaire.status == QuestionnaireStatus.ACTIVE
        ).order_by(Questionnaire.version.desc()).first()
    
    if not questionnaire:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="该疫苗没有可用的问卷"
        )
    
    return questionnaire

@router.post("/submit", response_model=QuestionnaireResponseResponse)
def submit_questionnaire_response(
    response_data: QuestionnaireResponseCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    archive = db.query(Archive).filter(Archive.id == response_data.archive_id).first()
    if not archive:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="接种档案不存在"
        )
    
    if archive.creator_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足"
        )
    
    questionnaire = db.query(Questionnaire).filter(
        Questionnaire.id == response_data.questionnaire_id
    ).first()
    
    if not questionnaire:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="问卷不存在"
        )
    
    questions = db.query(Question).filter(
        Question.questionnaire_id == questionnaire.id
    ).order_by(Question.order).all()
    
    overall_risk = RiskLevel.LOW
    is_eligible = True
    contraindication_notes = []
    
    response = QuestionnaireResponseModel(
        questionnaire_id=response_data.questionnaire_id,
        archive_id=response_data.archive_id,
        user_id=current_user.id,
        appointment_id=response_data.appointment_id,
        overall_risk=RiskLevel.LOW,
        is_eligible=True
    )
    db.add(response)
    db.flush()
    
    answer_map = {a.question_id: a for a in response_data.answers}
    
    for question in questions:
        if question.is_required and question.id not in answer_map:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"问题 '{question.question_text}' 是必填项"
            )
        
        if question.id in answer_map:
            answer = answer_map[question.id]
            
            is_contraindication = False
            risk_level = question.risk_level if question.is_contraindication else RiskLevel.LOW
            
            if question.is_contraindication:
                if question.question_type == QuestionType.BOOLEAN:
                    if answer.answer_text.lower() in ['yes', 'true', '是', '1']:
                        is_contraindication = True
                elif question.question_type == QuestionType.SINGLE_CHOICE:
                    if question.options:
                        options = json.loads(question.options) if isinstance(question.options, str) else question.options
                        correct_answer = question.correct_answer
                        if correct_answer and answer.answer_text == correct_answer:
                            is_contraindication = True
                
                if is_contraindication:
                    if risk_level == RiskLevel.HIGH:
                        is_eligible = False
                    if risk_level.value > overall_risk.value:
                        overall_risk = risk_level
                    if question.contraindication_note:
                        contraindication_notes.append(question.contraindication_note)
            
            new_answer = QuestionAnswer(
                response_id=response.id,
                question_id=question.id,
                answer_text=answer.answer_text,
                is_contraindication=is_contraindication,
                risk_level=risk_level
            )
            db.add(new_answer)
    
    response.overall_risk = overall_risk
    response.is_eligible = is_eligible
    
    if contraindication_notes:
        response.recommendation = "注意事项：\n" + "\n".join(contraindication_notes)
    
    db.commit()
    db.refresh(response)
    
    return response

@router.get("/response/{response_id}", response_model=QuestionnaireResponseResponse)
def get_questionnaire_response(
    response_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    response = db.query(QuestionnaireResponseModel).filter(
        QuestionnaireResponseModel.id == response_id
    ).first()
    
    if not response:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="问卷回答不存在"
        )
    
    if response.user_id != current_user.id and current_user.role not in ['admin', 'staff']:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足"
        )
    
    return response

@router.get("/archive/{archive_id}/latest", response_model=QuestionnaireResponseResponse)
def get_latest_response_for_archive(
    archive_id: int,
    vaccine_id: Optional[int] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(QuestionnaireResponseModel).filter(
        QuestionnaireResponseModel.archive_id == archive_id
    )
    
    if vaccine_id:
        query = query.join(Questionnaire).filter(
            Questionnaire.vaccine_id == vaccine_id
        )
    
    response = query.order_by(QuestionnaireResponseModel.created_at.desc()).first()
    
    if not response:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="该档案没有问卷记录"
        )
    
    return response
