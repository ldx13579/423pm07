from datetime import date, datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import and_

from app.models import Appointment, Archive, Vaccine, VaccinationPoint, AppointmentStatus

class NotificationService:
    @staticmethod
    def send_reminder(appointment: Appointment, reminder_type: str):
        archive = appointment.archive
        vaccine = appointment.vaccine
        point = appointment.point
        
        message = NotificationService._build_message(
            archive, vaccine, point, appointment, reminder_type
        )
        
        print(f"{'='*60}")
        print(f"[模拟通知推送] 时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"通知类型: {reminder_type}")
        print(f"接收人: {archive.real_name}")
        print(f"联系电话: {archive.phone or '未提供'}")
        print(f"消息内容:")
        print(message)
        print(f"{'='*60}\n")
        
        return True
    
    @staticmethod
    def _build_message(archive, vaccine, point, appointment, reminder_type):
        time_slot = appointment.time_slot
        time_str = ""
        if time_slot:
            time_str = f"{time_slot.start_time.strftime('%H:%M')} - {time_slot.end_time.strftime('%H:%M')}"
        
        base_message = f"""
尊敬的{archive.real_name}您好：

您预约的疫苗接种提醒：

📋 疫苗名称：{vaccine.name}
📍 接种地点：{point.name}
   详细地址：{point.address}
📅 接种日期：{appointment.appointment_date.strftime('%Y-%m-%d')}
⏰ 接种时间：{time_str}
🎫 预约码：{appointment.qr_code}

【注意事项】
1. 请携带本人有效身份证件
2. 接种前请保证充足睡眠，避免空腹
3. 接种后请留观30分钟
4. 如有特殊情况请提前取消预约

如有疑问，请咨询接种点电话：{point.contact_phone or '暂无'}
"""
        
        if reminder_type == "day_before":
            return f"【接种前1天提醒】{base_message}\n\n明天就是您的接种日期，请做好准备！"
        elif reminder_type == "day_of":
            return f"【接种当天提醒】{base_message}\n\n今天是您的接种日期，请按时前往！"
        else:
            return base_message
    
    @staticmethod
    def check_and_send_reminders(db: Session):
        today = date.today()
        tomorrow = today + timedelta(days=1)
        
        day_before_appointments = db.query(Appointment).filter(
            and_(
                Appointment.appointment_date == tomorrow,
                Appointment.status.in_([AppointmentStatus.PENDING, AppointmentStatus.CONFIRMED]),
                Appointment.reminder_sent_1d == False
            )
        ).all()
        
        for appointment in day_before_appointments:
            try:
                NotificationService.send_reminder(appointment, "day_before")
                appointment.reminder_sent_1d = True
                db.commit()
            except Exception as e:
                print(f"发送接种前1天提醒失败: {str(e)}")
        
        day_of_appointments = db.query(Appointment).filter(
            and_(
                Appointment.appointment_date == today,
                Appointment.status.in_([AppointmentStatus.PENDING, AppointmentStatus.CONFIRMED]),
                Appointment.reminder_sent_0d == False
            )
        ).all()
        
        for appointment in day_of_appointments:
            try:
                NotificationService.send_reminder(appointment, "day_of")
                appointment.reminder_sent_0d = True
                db.commit()
            except Exception as e:
                print(f"发送接种当天提醒失败: {str(e)}")
        
        return {
            "day_before_sent": len(day_before_appointments),
            "day_of_sent": len(day_of_appointments)
        }
