import io
from datetime import date, datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    User,
    VaccinationRecord,
    Archive,
    Vaccine,
    UserRole,
    Gender
)
from app.schemas import ImportResult
from app.utils.security import get_current_user, require_admin

router = APIRouter()

try:
    import openpyxl
    HAS_OPENPYXL = True
except ImportError:
    HAS_OPENPYXL = False

try:
    import pandas as pd
    HAS_PANDAS = True
except ImportError:
    HAS_PANDAS = False

def _validate_required_fields(row: dict, required_fields: List[str]) -> List[str]:
    errors = []
    for field in required_fields:
        if field not in row or row.get(field) is None or str(row.get(field)).strip() == "":
            errors.append(f"缺少必填字段: {field}")
    return errors

def _parse_gender(value: any) -> Optional[Gender]:
    if value is None:
        return None
    value_str = str(value).strip().lower()
    if value_str in ["男", "male", "m", "1"]:
        return Gender.MALE
    if value_str in ["女", "female", "f", "2"]:
        return Gender.FEMALE
    return None

def _parse_date(value: any) -> Optional[date]:
    if value is None:
        return None
    if isinstance(value, date):
        return value
    if isinstance(value, datetime):
        return value.date()
    try:
        if isinstance(value, str):
            for fmt in ["%Y-%m-%d", "%Y/%m/%d", "%Y%m%d", "%d-%m-%Y", "%d/%m/%Y"]:
                try:
                    return datetime.strptime(value.strip(), fmt).date()
                except ValueError:
                    continue
    except:
        pass
    return None

@router.post("/import-excel", response_model=ImportResult)
async def import_vaccination_data(
    file: UploadFile = File(...),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    if not HAS_OPENPYXL and not HAS_PANDAS:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="服务器未安装Excel处理库，请联系管理员"
        )
    
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="请上传有效的Excel文件"
        )
    
    if not file.filename.endswith(('.xlsx', '.xls')):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="只支持.xlsx和.xls格式的Excel文件"
        )
    
    content = await file.read()
    
    try:
        if HAS_PANDAS:
            df = pd.read_excel(io.BytesIO(content))
            rows = df.to_dict('records')
        elif HAS_OPENPYXL:
            wb = openpyxl.load_workbook(io.BytesIO(content))
            ws = wb.active
            headers = [cell.value for cell in ws[1]]
            rows = []
            for row_idx in range(2, ws.max_row + 1):
                row = {}
                for col_idx, header in enumerate(headers):
                    if header:
                        cell_value = ws.cell(row=row_idx, column=col_idx + 1).value
                        row[header] = cell_value
                rows.append(row)
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="无法处理Excel文件"
            )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"解析Excel文件失败: {str(e)}"
        )
    
    if not rows:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Excel文件中没有数据"
        )
    
    total = len(rows)
    success = 0
    failed = 0
    errors = []
    imported_ids = []
    
    required_fields = [
        "姓名", "身份证号", "疫苗名称", "接种日期", "疫苗批号", "接种部位"
    ]
    
    for idx, row in enumerate(rows, start=2):
        try:
            row_errors = _validate_required_fields(row, required_fields)
            if row_errors:
                failed += 1
                errors.append(f"第{idx}行: " + "; ".join(row_errors))
                continue
            
            id_card = str(row.get("身份证号", "")).strip()
            if len(id_card) not in [15, 18]:
                failed += 1
                errors.append(f"第{idx}行: 身份证号格式不正确")
                continue
            
            real_name = str(row.get("姓名", "")).strip()
            vaccine_name = str(row.get("疫苗名称", "")).strip()
            vaccination_date = _parse_date(row.get("接种日期"))
            vaccine_batch = str(row.get("疫苗批号", "")).strip()
            vaccination_site = str(row.get("接种部位", "")).strip()
            
            if not vaccination_date:
                failed += 1
                errors.append(f"第{idx}行: 接种日期格式不正确")
                continue
            
            vaccine = db.query(Vaccine).filter(
                Vaccine.name.ilike(f"%{vaccine_name}%")
            ).first()
            
            if not vaccine:
                failed += 1
                errors.append(f"第{idx}行: 未找到疫苗 '{vaccine_name}'")
                continue
            
            archive = db.query(Archive).filter(
                Archive.id_card == id_card
            ).first()
            
            if not archive:
                gender = _parse_gender(row.get("性别"))
                birth_date = _parse_date(row.get("出生日期"))
                phone = str(row.get("联系电话", "") or "")[:20] if row.get("联系电话") else None
                address = str(row.get("地址", "") or "")[:200] if row.get("地址") else None
                
                existing_user = db.query(User).filter(
                    User.id_card == id_card
                ).first()
                
                if not existing_user:
                    from app.utils.security import get_password_hash
                    default_password = "123456"
                    
                    user_phone = phone if phone and len(phone) == 11 else f"T{id_card[-10:]}"
                    
                    new_user = User(
                        phone=user_phone,
                        password_hash=get_password_hash(default_password),
                        real_name=real_name,
                        id_card=id_card,
                        gender=gender or Gender.MALE,
                        birth_date=birth_date,
                        role=UserRole.RESIDENT,
                        is_active=True
                    )
                    db.add(new_user)
                    db.flush()
                    user_id = new_user.id
                else:
                    user_id = existing_user.id
                
                new_archive = Archive(
                    creator_id=user_id,
                    real_name=real_name,
                    id_card=id_card,
                    gender=gender or Gender.MALE,
                    birth_date=birth_date or date(1900, 1, 1),
                    phone=phone,
                    relation="本人",
                    address=address,
                    is_primary=True,
                    is_active=True
                )
                db.add(new_archive)
                db.flush()
                archive = new_archive
            
            notes = row.get("备注")
            if notes:
                notes = str(notes)
            
            new_record = VaccinationRecord(
                appointment_id=None,
                vaccine_id=vaccine.id,
                operator_id=current_user.id,
                vaccine_batch=vaccine_batch,
                vaccination_site=vaccination_site,
                notes=notes,
                vaccinated_at=datetime.combine(vaccination_date, datetime.min.time())
            )
            
            db.add(new_record)
            db.flush()
            
            if vaccine:
                vaccine.used_stock += 1
            
            imported_ids.append(new_record.id)
            success += 1
            
        except Exception as e:
            failed += 1
            errors.append(f"第{idx}行: 处理失败 - {str(e)}")
            continue
    
    try:
        db.commit()
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"保存数据失败: {str(e)}"
        )
    
    return ImportResult(
        total=total,
        success=success,
        failed=failed,
        errors=errors[:100],
        imported_ids=imported_ids
    )

@router.post("/import-template")
def get_import_template(
    current_user: User = Depends(require_admin)
):
    template_columns = [
        {"name": "姓名", "required": True, "description": "接种人姓名"},
        {"name": "身份证号", "required": True, "description": "15或18位身份证号"},
        {"name": "性别", "required": False, "description": "男/女 或 male/female"},
        {"name": "出生日期", "required": False, "description": "YYYY-MM-DD格式"},
        {"name": "联系电话", "required": False, "description": "11位手机号"},
        {"name": "地址", "required": False, "description": "居住地址"},
        {"name": "疫苗名称", "required": True, "description": "疫苗名称（需与系统中匹配）"},
        {"name": "接种日期", "required": True, "description": "YYYY-MM-DD格式"},
        {"name": "疫苗批号", "required": True, "description": "疫苗生产批号"},
        {"name": "接种部位", "required": True, "description": "如：左上臂、右上臂等"},
        {"name": "备注", "required": False, "description": "其他说明"}
    ]
    
    return {
        "template_columns": template_columns,
        "example_row": {
            "姓名": "张三",
            "身份证号": "110101199001011234",
            "性别": "男",
            "出生日期": "1990-01-01",
            "联系电话": "13800138000",
            "地址": "北京市朝阳区XX街道",
            "疫苗名称": "新冠疫苗（灭活）",
            "接种日期": "2024-01-15",
            "疫苗批号": "202401001",
            "接种部位": "左上臂",
            "备注": "无不良反应"
        },
        "notes": [
            "1. 必填字段不能为空",
            "2. 日期格式推荐使用 YYYY-MM-DD",
            "3. 疫苗名称需与系统中已有的疫苗名称匹配",
            "4. 如身份证号不存在，系统会自动创建用户和接种档案",
            "5. 自动创建的用户默认密码为 123456"
        ]
    }
