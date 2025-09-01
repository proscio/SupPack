import smtplib, ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from .config import Config

def send_email(to_email: str, subject: str, html: str = "", text: str = "") -> bool:
    if not Config.SMTP_HOST or not Config.SMTP_USER or not Config.SMTP_PASSWORD:
        print(f"[DEV EMAIL] To: {to_email}\nSubject: {subject}\n{text}\n---HTML---\n{html}")
        return True
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject; msg["From"] = Config.SMTP_FROM; msg["To"] = to_email
    if text: msg.attach(MIMEText(text, "plain"))
    if html: msg.attach(MIMEText(html, "html"))
    ctx = ssl.create_default_context()
    with smtplib.SMTP(Config.SMTP_HOST, Config.SMTP_PORT) as server:
        server.starttls(context=ctx)
        server.login(Config.SMTP_USER, Config.SMTP_PASSWORD)
        server.sendmail(Config.SMTP_FROM, [to_email], msg.as_string())
    return True
