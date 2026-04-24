from datetime import date, time, datetime, timedelta
from sqlalchemy.orm import Session

from app.database import SessionLocal, engine
from app.models import (
    Base,
    User,
    Vaccine,
    VaccinationPoint,
    TimeSlot,
    UserRole,
    Gender
)
from app.utils.security import get_password_hash

def init_db():
    Base.metadata.create_all(bind=engine)
    
    db: Session = SessionLocal()
    
    try:
        admin_user = db.query(User).filter(User.phone == "13900139000").first()
        if not admin_user:
            admin = User(
                phone="13900139000",
                password_hash=get_password_hash("123456"),
                real_name="张管理员",
                id_card="110101199001011001",
                gender=Gender.MALE,
                birth_date=date(1990, 1, 1),
                role=UserRole.ADMIN,
                is_active=True
            )
            db.add(admin)
            print("已创建管理员账号: 13900139000 / 123456")
        
        resident_user = db.query(User).filter(User.phone == "13800138000").first()
        if not resident_user:
            resident = User(
                phone="13800138000",
                password_hash=get_password_hash("123456"),
                real_name="李居民",
                id_card="110101199202022002",
                gender=Gender.MALE,
                birth_date=date(1992, 2, 2),
                role=UserRole.RESIDENT,
                is_active=True
            )
            db.add(resident)
            print("已创建居民账号: 13800138000 / 123456")
        
        staff_user = db.query(User).filter(User.phone == "13700137000").first()
        if not staff_user:
            staff = User(
                phone="13700137000",
                password_hash=get_password_hash("123456"),
                real_name="王护士",
                id_card="110101199303033003",
                gender=Gender.FEMALE,
                birth_date=date(1993, 3, 3),
                role=UserRole.STAFF,
                is_active=True
            )
            db.add(staff)
            print("已创建工作人员账号: 13700137000 / 123456")
        
        vaccines = [
            {
                "name": "新冠疫苗（灭活）",
                "manufacturer": "北京生物",
                "dosage": "0.5ml/剂",
                "total_stock": 500,
                "min_age": 3,
                "description": "新型冠状病毒灭活疫苗，适用于3岁以上人群"
            },
            {
                "name": "流感疫苗",
                "manufacturer": "华兰生物",
                "dosage": "0.5ml/剂",
                "total_stock": 300,
                "min_age": 6,
                "description": "季节性流感疫苗，每年接种一次"
            },
            {
                "name": "乙肝疫苗",
                "manufacturer": "葛兰素史克",
                "dosage": "10μg/剂",
                "total_stock": 200,
                "min_age": 0,
                "description": "乙型肝炎疫苗，需接种3剂"
            },
            {
                "name": "HPV疫苗（九价）",
                "manufacturer": "默沙东",
                "dosage": "0.5ml/剂",
                "total_stock": 100,
                "min_age": 16,
                "max_age": 26,
                "applicable_gender": Gender.FEMALE,
                "description": "九价人乳头瘤病毒疫苗，适用于16-26岁女性"
            }
        ]
        
        for vac_data in vaccines:
            existing = db.query(Vaccine).filter(Vaccine.name == vac_data["name"]).first()
            if not existing:
                vaccine = Vaccine(**vac_data)
                db.add(vaccine)
                print(f"已创建疫苗: {vac_data['name']}")
        
        points = [
            {
                "name": "社区卫生服务中心（A点）",
                "address": "北京市朝阳区建国路88号",
                "contact_phone": "010-88888001",
                "description": "周一至周日 8:00-17:00"
            },
            {
                "name": "社区卫生服务中心（B点）",
                "address": "北京市海淀区中关村大街100号",
                "contact_phone": "010-88888002",
                "description": "周一至周五 8:30-17:30，周六 9:00-12:00"
            },
            {
                "name": "社区卫生服务中心（C点）",
                "address": "北京市西城区西单北大街50号",
                "contact_phone": "010-88888003",
                "description": "周一至周日 8:00-18:00"
            }
        ]
        
        for point_data in points:
            existing = db.query(VaccinationPoint).filter(VaccinationPoint.name == point_data["name"]).first()
            if not existing:
                point = VaccinationPoint(**point_data)
                db.add(point)
                print(f"已创建接种点: {point_data['name']}")
        
        db.commit()
        
        all_vaccines = db.query(Vaccine).all()
        all_points = db.query(VaccinationPoint).all()
        
        today = date.today()
        time_slots_created = 0
        
        for vaccine in all_vaccines:
            for point in all_points:
                for day_offset in range(7):
                    current_date = today + timedelta(days=day_offset)
                    
                    slot_times = [
                        (time(8, 0), time(8, 30)),
                        (time(8, 30), time(9, 0)),
                        (time(9, 0), time(9, 30)),
                        (time(9, 30), time(10, 0)),
                        (time(10, 0), time(10, 30)),
                        (time(10, 30), time(11, 0)),
                        (time(14, 0), time(14, 30)),
                        (time(14, 30), time(15, 0)),
                        (time(15, 0), time(15, 30)),
                        (time(15, 30), time(16, 0)),
                    ]
                    
                    for start_time, end_time in slot_times:
                        existing = db.query(TimeSlot).filter(
                            TimeSlot.vaccine_id == vaccine.id,
                            TimeSlot.point_id == point.id,
                            TimeSlot.date == current_date,
                            TimeSlot.start_time == start_time
                        ).first()
                        
                        if not existing:
                            slot = TimeSlot(
                                vaccine_id=vaccine.id,
                                point_id=point.id,
                                date=current_date,
                                start_time=start_time,
                                end_time=end_time,
                                max_capacity=15,
                                current_count=0
                            )
                            db.add(slot)
                            time_slots_created += 1
        
        if time_slots_created > 0:
            print(f"已创建 {time_slots_created} 个预约时间段")
        
        db.commit()
        print("\n数据初始化完成！")
        print("\n测试账号:")
        print("  管理员: 13900139000 / 123456")
        print("  居民:   13800138000 / 123456")
        print("  工作人员: 13700137000 / 123456")
        
    except Exception as e:
        print(f"初始化数据时出错: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    init_db()
