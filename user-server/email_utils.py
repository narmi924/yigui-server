import os
import ssl
import smtplib
from email.mime.text import MIMEText

# 邮箱配置
SMTP_HOST = "smtp.qq.com"
SMTP_PORT = 465

def send_email_code(to_email: str, code: str) -> bool:
    sender = os.getenv("YIGUI_EMAIL_FROM", "").strip()
    auth_code = os.getenv("YIGUI_EMAIL_AUTH_CODE", "").strip()
    if not sender or not auth_code:
        return False

    subject = "Yigui 注册验证码"
    body = f"您的验证码是：{code}，5分钟内有效，请勿泄露。"

    msg = MIMEText(body, "plain", "utf-8")
    msg["From"] = sender
    msg["To"] = to_email
    msg["Subject"] = subject

    try:
        with smtplib.SMTP_SSL(
            SMTP_HOST, SMTP_PORT, timeout=10, context=ssl.create_default_context()
        ) as server:
            server.login(sender, auth_code)
            server.sendmail(sender, [to_email], msg.as_string())
        return True
    except OSError:
        return False
