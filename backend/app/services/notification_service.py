import json
import urllib.request
import urllib.parse
import hmac
import hashlib
import base64
from datetime import date, datetime, timedelta
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session

from app.config import settings, NotificationProvider
from app.models import (
    Appointment, Archive, Vaccine, VaccinationPoint, TimeSlot,
    AppointmentStatus, SecondDoseSchedule, ObservationRecord
)

class NotificationService:
    @staticmethod
    def _get_time_str(time_slot: Optional[TimeSlot]) -> str:
        if time_slot:
            return f"{time_slot.start_time.strftime('%H:%M')} - {time_slot.end_time.strftime('%H:%M')}"
        return ""

    @staticmethod
    def _build_appointment_message(
        archive: Archive,
        vaccine: Vaccine,
        point: VaccinationPoint,
        appointment: Appointment,
        reminder_type: str
    ) -> Dict[str, str]:
        time_str = NotificationService._get_time_str(appointment.time_slot)
        
        template_data = {
            "name": archive.real_name,
            "vaccine_name": vaccine.name,
            "point_name": point.name,
            "address": point.address,
            "date": appointment.appointment_date.strftime('%Y-%m-%d'),
            "time": time_str,
            "qr_code": appointment.qr_code or "",
            "contact_phone": point.contact_phone or "暂无"
        }
        
        message = f"""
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
            message = f"【接种前1天提醒】{message}\n\n明天就是您的接种日期，请做好准备！"
        elif reminder_type == "day_of":
            message = f"【接种当天提醒】{message}\n\n今天是您的接种日期，请按时前往！"
        
        return {
            "message": message,
            "template_data": template_data
        }

    @staticmethod
    def _build_second_dose_message(
        schedule: SecondDoseSchedule,
        archive: Archive,
        vaccine: Vaccine,
        interval: str
    ) -> Dict[str, str]:
        template_data = {
            "name": archive.real_name,
            "vaccine_name": vaccine.name,
            "recommended_date": schedule.recommended_date.strftime('%Y-%m-%d'),
            "interval": interval
        }
        
        message = f"""
尊敬的{archive.real_name}您好：

您的第一针{vaccine.name}已接种完成，距离推荐的第二针接种时间还有{interval}。

【推荐接种日期】
{schedule.recommended_date.strftime('%Y-%m-%d')}

【注意事项】
1. 请提前预约第二针接种时间
2. 携带身份证前往接种点
3. 如有特殊情况请咨询医生

祝您身体健康！
"""
        
        return {
            "message": message,
            "template_data": template_data
        }

    @staticmethod
    def _build_observation_message(
        record: ObservationRecord,
        archive: Archive,
        vaccine: Optional[Vaccine]
    ) -> Dict[str, str]:
        vaccine_name = vaccine.name if vaccine else "疫苗"
        
        template_data = {
            "name": archive.real_name,
            "vaccine_name": vaccine_name,
            "start_time": record.start_time.strftime('%Y-%m-%d %H:%M')
        }
        
        message = f"""
尊敬的{archive.real_name}您好：

您的30分钟留观时间已结束，可以安全离开接种点了。

【注意事项】
1. 接种部位24小时内不要沾水
2. 如有不适请及时就医
3. 请按照预约时间完成后续接种

祝您身体健康！
"""
        
        return {
            "message": message,
            "template_data": template_data
        }

    @staticmethod
    def _send_console(phone: str, message: str, notification_type: str):
        print(f"{'='*60}")
        print(f"[通知服务 - 控制台] 时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"通知类型: {notification_type}")
        print(f"接收人电话: {phone}")
        print(f"消息内容:")
        print(message)
        print(f"{'='*60}\n")
        return True

    @staticmethod
    def _send_sms_aliyun(
        phone: str,
        template_code: str,
        template_params: Dict[str, Any]
    ) -> bool:
        if not settings.SMS_ACCESS_KEY_ID or not settings.SMS_ACCESS_KEY_SECRET:
            print("短信服务未配置，使用控制台输出")
            return True
        
        try:
            import hashlib
            import hmac
            import urllib.parse
            import urllib.request
            import uuid
            import time
            
            params = {
                'AccessKeyId': settings.SMS_ACCESS_KEY_ID,
                'Action': 'SendSms',
                'Format': 'JSON',
                'PhoneNumbers': phone,
                'RegionId': 'cn-hangzhou',
                'SignName': settings.SMS_SIGN_NAME or '疫苗预约',
                'SignatureMethod': 'HMAC-SHA1',
                'SignatureNonce': str(uuid.uuid4()),
                'SignatureVersion': '1.0',
                'TemplateCode': template_code,
                'TemplateParam': json.dumps(template_params, ensure_ascii=False),
                'Timestamp': datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'),
                'Version': '2017-05-25',
            }
            
            sorted_params = sorted(params.items(), key=lambda x: x[0])
            
            canonical_query_string = urllib.parse.urlencode(sorted_params)
            
            string_to_sign = f'GET&{urllib.parse.quote("/", safe="")}&{urllib.parse.quote(canonical_query_string, safe="")}'
            
            key = f'{settings.SMS_ACCESS_KEY_SECRET}&'.encode('utf-8')
            h = hmac.new(key, string_to_sign.encode('utf-8'), hashlib.sha1)
            signature = base64.b64encode(h.digest()).decode('utf-8')
            
            params['Signature'] = signature
            
            url = f'http://dysmsapi.aliyuncs.com/?{urllib.parse.urlencode(params)}'
            
            req = urllib.request.Request(url)
            response = urllib.request.urlopen(req, timeout=10)
            result = json.loads(response.read().decode('utf-8'))
            
            if result.get('Code') == 'OK':
                print(f"短信发送成功: {phone}")
                return True
            else:
                print(f"短信发送失败: {result.get('Message', '未知错误')}")
                return False
                
        except Exception as e:
            print(f"短信发送异常: {str(e)}")
            return False

    @staticmethod
    def _send_wechat_template(
        openid: str,
        template_id: str,
        data: Dict[str, Any],
        page: Optional[str] = None
    ) -> bool:
        if not settings.WECHAT_APP_ID or not settings.WECHAT_APP_SECRET:
            print("微信服务未配置，使用控制台输出")
            return True
        
        try:
            token_url = f"https://api.weixin.qq.com/cgi-bin/token?grant_type=client_credential&appid={settings.WECHAT_APP_ID}&secret={settings.WECHAT_APP_SECRET}"
            req = urllib.request.Request(token_url)
            response = urllib.request.urlopen(req, timeout=10)
            token_result = json.loads(response.read().decode('utf-8'))
            access_token = token_result.get('access_token')
            
            if not access_token:
                print(f"获取微信access_token失败: {token_result}")
                return False
            
            template_url = f"https://api.weixin.qq.com/cgi-bin/message/subscribe/send?access_token={access_token}"
            
            template_data = {}
            for key, value in data.items():
                template_data[key] = {'value': str(value)}
            
            send_data = {
                'touser': openid,
                'template_id': template_id,
                'page': page,
                'data': template_data
            }
            
            req = urllib.request.Request(
                template_url,
                data=json.dumps(send_data, ensure_ascii=False).encode('utf-8'),
                headers={'Content-Type': 'application/json'},
                method='POST'
            )
            
            response = urllib.request.urlopen(req, timeout=10)
            result = json.loads(response.read().decode('utf-8'))
            
            if result.get('errcode') == 0:
                print(f"微信模板消息发送成功: {openid}")
                return True
            else:
                print(f"微信模板消息发送失败: {result.get('errmsg', '未知错误')}")
                return False
                
        except Exception as e:
            print(f"微信模板消息发送异常: {str(e)}")
            return False

    @staticmethod
    def send_notification(
        phone: str,
        message: str,
        notification_type: str,
        template_code: Optional[str] = None,
        template_params: Optional[Dict[str, Any]] = None,
        wechat_openid: Optional[str] = None
    ) -> bool:
        success = False
        
        if settings.NOTIFICATION_PROVIDER in [NotificationProvider.CONSOLE, NotificationProvider.BOTH]:
            NotificationService._send_console(phone, message, notification_type)
            success = True
        
        if settings.NOTIFICATION_PROVIDER in [NotificationProvider.SMS, NotificationProvider.BOTH]:
            if template_code and template_params:
                sms_success = NotificationService._send_sms_aliyun(
                    phone, template_code, template_params
                )
                success = success or sms_success
        
        if settings.NOTIFICATION_PROVIDER in [NotificationProvider.WECHAT, NotificationProvider.BOTH]:
            if wechat_openid and template_code:
                wechat_success = NotificationService._send_wechat_template(
                    wechat_openid, template_code, template_params or {}
                )
                success = success or wechat_success
        
        return success

    @staticmethod
    def send_appointment_reminder(
        appointment: Appointment,
        reminder_type: str
    ) -> bool:
        archive = appointment.archive
        vaccine = appointment.vaccine
        point = appointment.point
        
        if not archive or not vaccine or not point:
            return False
        
        result = NotificationService._build_appointment_message(
            archive, vaccine, point, appointment, reminder_type
        )
        
        phone = archive.phone or ""
        if not phone:
            print(f"用户 {archive.real_name} 没有联系电话，跳过通知")
            return False
        
        template_code = None
        if reminder_type == "day_before":
            template_code = settings.SMS_TEMPLATE_CODE_APPOINTMENT
        elif reminder_type == "day_of":
            template_code = settings.SMS_TEMPLATE_CODE_APPOINTMENT
        
        return NotificationService.send_notification(
            phone=phone,
            message=result['message'],
            notification_type=f"预约提醒_{reminder_type}",
            template_code=template_code,
            template_params=result['template_data']
        )

    @staticmethod
    def send_second_dose_reminder(
        schedule: SecondDoseSchedule,
        interval: str
    ) -> bool:
        archive = schedule.archive
        vaccine = schedule.vaccine
        
        if not archive or not vaccine:
            return False
        
        result = NotificationService._build_second_dose_message(
            schedule, archive, vaccine, interval
        )
        
        phone = archive.phone or ""
        if not phone:
            print(f"用户 {archive.real_name} 没有联系电话，跳过通知")
            return False
        
        return NotificationService.send_notification(
            phone=phone,
            message=result['message'],
            notification_type=f"第二针提醒_{interval}",
            template_code=settings.SMS_TEMPLATE_CODE_SECOND_DOSE,
            template_params=result['template_data']
        )

    @staticmethod
    def send_observation_reminder(
        record: ObservationRecord
    ) -> bool:
        vaccination_record = record.vaccination_record
        if not vaccination_record:
            return False
        
        appointment = vaccination_record.appointment
        archive = appointment.archive if appointment else None
        vaccine = vaccination_record.vaccine
        
        if not archive:
            return False
        
        result = NotificationService._build_observation_message(
            record, archive, vaccine
        )
        
        phone = archive.phone or ""
        if not phone:
            print(f"用户 {archive.real_name} 没有联系电话，跳过通知")
            return False
        
        return NotificationService.send_notification(
            phone=phone,
            message=result['message'],
            notification_type="留观结束提醒",
            template_code=settings.SMS_TEMPLATE_CODE_OBSERVATION,
            template_params=result['template_data']
        )

    @staticmethod
    def check_and_send_appointment_reminders(db: Session):
        today = date.today()
        tomorrow = today + timedelta(days=1)
        
        from sqlalchemy import and_
        
        day_before_appointments = db.query(Appointment).filter(
            and_(
                Appointment.appointment_date == tomorrow,
                Appointment.status.in_([AppointmentStatus.PENDING, AppointmentStatus.CONFIRMED]),
                Appointment.reminder_sent_1d == False
            )
        ).all()
        
        for appointment in day_before_appointments:
            try:
                NotificationService.send_appointment_reminder(appointment, "day_before")
                appointment.reminder_sent_1d = True
                db.commit()
            except Exception as e:
                print(f"发送接种前1天提醒失败: {str(e)}")
                db.rollback()
        
        day_of_appointments = db.query(Appointment).filter(
            and_(
                Appointment.appointment_date == today,
                Appointment.status.in_([AppointmentStatus.PENDING, AppointmentStatus.CONFIRMED]),
                Appointment.reminder_sent_0d == False
            )
        ).all()
        
        for appointment in day_of_appointments:
            try:
                NotificationService.send_appointment_reminder(appointment, "day_of")
                appointment.reminder_sent_0d = True
                db.commit()
            except Exception as e:
                print(f"发送接种当天提醒失败: {str(e)}")
                db.rollback()
        
        return {
            "day_before_sent": len(day_before_appointments),
            "day_of_sent": len(day_of_appointments)
        }

    @staticmethod
    def check_and_send_second_dose_reminders(db: Session):
        today = date.today()
        seven_days_later = today + timedelta(days=7)
        three_days_later = today + timedelta(days=3)
        one_day_later = today + timedelta(days=1)
        
        reminder_count = 0
        
        from sqlalchemy import and_
        
        schedules_7d = db.query(SecondDoseSchedule).filter(
            and_(
                SecondDoseSchedule.recommended_date == seven_days_later,
                SecondDoseSchedule.reminder_sent_7d == False,
                SecondDoseSchedule.status == "pending"
            )
        ).all()
        
        for schedule in schedules_7d:
            try:
                NotificationService.send_second_dose_reminder(schedule, "7天")
                schedule.reminder_sent_7d = True
                db.commit()
                reminder_count += 1
            except Exception as e:
                print(f"发送第二针7天前提醒失败: {str(e)}")
                db.rollback()
        
        schedules_3d = db.query(SecondDoseSchedule).filter(
            and_(
                SecondDoseSchedule.recommended_date == three_days_later,
                SecondDoseSchedule.reminder_sent_3d == False,
                SecondDoseSchedule.status == "pending"
            )
        ).all()
        
        for schedule in schedules_3d:
            try:
                NotificationService.send_second_dose_reminder(schedule, "3天")
                schedule.reminder_sent_3d = True
                db.commit()
                reminder_count += 1
            except Exception as e:
                print(f"发送第二针3天前提醒失败: {str(e)}")
                db.rollback()
        
        schedules_1d = db.query(SecondDoseSchedule).filter(
            and_(
                SecondDoseSchedule.recommended_date == one_day_later,
                SecondDoseSchedule.reminder_sent_1d == False,
                SecondDoseSchedule.status == "pending"
            )
        ).all()
        
        for schedule in schedules_1d:
            try:
                NotificationService.send_second_dose_reminder(schedule, "1天")
                schedule.reminder_sent_1d = True
                db.commit()
                reminder_count += 1
            except Exception as e:
                print(f"发送第二针1天前提醒失败: {str(e)}")
                db.rollback()
        
        db.commit()
        return {"second_dose_reminders_sent": reminder_count}

    @staticmethod
    def check_and_send_observation_reminders(db: Session):
        from sqlalchemy import and_
        from datetime import timedelta
        
        now = datetime.now()
        thirty_minutes_ago = now - timedelta(minutes=30)
        
        records = db.query(ObservationRecord).filter(
            and_(
                ObservationRecord.start_time <= thirty_minutes_ago,
                ObservationRecord.is_completed == False,
                ObservationRecord.reminder_sent == False
            )
        ).all()
        
        reminder_count = 0
        for record in records:
            try:
                NotificationService.send_observation_reminder(record)
                record.reminder_sent = True
                db.commit()
                reminder_count += 1
            except Exception as e:
                print(f"发送留观结束提醒失败: {str(e)}")
                db.rollback()
        
        return {"observation_reminders_sent": reminder_count}

    @staticmethod
    def run_all_reminder_tasks(db: Session):
        results = {}
        
        results['appointment'] = NotificationService.check_and_send_appointment_reminders(db)
        results['second_dose'] = NotificationService.check_and_send_second_dose_reminders(db)
        results['observation'] = NotificationService.check_and_send_observation_reminders(db)
        
        return results
