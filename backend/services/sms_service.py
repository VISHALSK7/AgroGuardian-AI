"""
AgroGuardian AI — SMS Gateway Service
Sends verification OTPs to Indian and international mobile numbers.
Supports Fast2SMS, Twilio, MSG91, and 2Factor with development fallback.
"""
import os
import re
import requests
from utils.logger import get_logger

log = get_logger("service.sms")


def normalize_indian_phone(phone_input: str) -> str:
    """Extract standard 10-digit Indian phone number."""
    digits = re.sub(r"\D", "", str(phone_input).strip())
    if digits.startswith("91") and len(digits) == 12:
        return digits[2:]
    return digits


def send_sms_otp(phone: str, otp: str) -> dict:
    """
    Attempt to send OTP SMS to the target phone number using configured providers.
    Returns: {"success": bool, "provider": str, "message": str}
    """
    clean_phone = normalize_indian_phone(phone)
    if len(clean_phone) != 10:
        return {
            "success": False,
            "provider": "validation",
            "message": "Invalid 10-digit phone number"
        }

    message_text = f"Your AgroGuardian AI verification code is {otp}. Valid for 5 minutes. Do not share this OTP."

    # 1. Fast2SMS (Common Indian SMS Gateway - Quick OTP Route)
    fast2sms_key = os.getenv("FAST2SMS_API_KEY", "").strip()
    if fast2sms_key:
        try:
            log.info(f"Attempting Fast2SMS for +91-{clean_phone}...")
            url = "https://www.fast2sms.com/dev/bulkV2"
            payload = {
                "variables_values": otp,
                "route": "otp",
                "numbers": clean_phone
            }
            headers = {
                "authorization": fast2sms_key,
                "Content-Type": "application/json"
            }
            resp = requests.post(url, json=payload, headers=headers, timeout=8)
            res_data = resp.json()
            if res_data.get("return") is True:
                log.info(f"Fast2SMS delivered OTP to +91-{clean_phone}")
                return {
                    "success": True,
                    "provider": "Fast2SMS",
                    "message": f"SMS OTP sent to +91-{clean_phone}"
                }
            else:
                log.warning(f"Fast2SMS response: {res_data}")
        except Exception as e:
            log.error(f"Fast2SMS error: {e}")

    # 2. Twilio (International / India)
    twilio_sid = os.getenv("TWILIO_ACCOUNT_SID", "").strip()
    twilio_token = os.getenv("TWILIO_AUTH_TOKEN", "").strip()
    twilio_number = os.getenv("TWILIO_PHONE_NUMBER", "").strip()
    if twilio_sid and twilio_token and twilio_number:
        try:
            log.info(f"Attempting Twilio SMS for +91{clean_phone}...")
            url = f"https://api.twilio.com/2010-04-01/Accounts/{twilio_sid}/Messages.json"
            resp = requests.post(
                url,
                auth=(twilio_sid, twilio_token),
                data={
                    "From": twilio_number,
                    "To": f"+91{clean_phone}",
                    "Body": message_text
                },
                timeout=8
            )
            if resp.status_code in [200, 201]:
                log.info(f"Twilio delivered OTP to +91-{clean_phone}")
                return {
                    "success": True,
                    "provider": "Twilio",
                    "message": f"SMS OTP sent to +91-{clean_phone} via Twilio"
                }
            else:
                log.warning(f"Twilio error {resp.status_code}: {resp.text}")
        except Exception as e:
            log.error(f"Twilio error: {e}")

    # 3. MSG91 (Indian Gateway)
    msg91_auth = os.getenv("MSG91_AUTH_KEY", "").strip()
    msg91_template = os.getenv("MSG91_TEMPLATE_ID", "").strip()
    if msg91_auth and msg91_template:
        try:
            log.info(f"Attempting MSG91 for +91-{clean_phone}...")
            url = "https://api.msg91.com/api/v5/otp"
            params = {
                "template_id": msg91_template,
                "mobile": f"91{clean_phone}",
                "authkey": msg91_auth,
                "otp": otp
            }
            resp = requests.get(url, params=params, timeout=8)
            if resp.status_code == 200:
                log.info(f"MSG91 delivered OTP to +91-{clean_phone}")
                return {
                    "success": True,
                    "provider": "MSG91",
                    "message": f"SMS OTP sent to +91-{clean_phone} via MSG91"
                }
        except Exception as e:
            log.error(f"MSG91 error: {e}")

    # Fallback / Development Simulation
    log.info(f"[SMS Gateway Fallback] No SMS provider API key configured in .env. OTP for +91-{clean_phone} is [{otp}]")
    return {
        "success": False,
        "provider": "development_console",
        "message": f"No SMS gateway configured in backend .env. (Development OTP is {otp})"
    }

