import os
class Config:
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL","sqlite:///app.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = os.getenv("SECRET_KEY","dev-secret")
    CORS_ORIGINS = os.getenv("CORS_ORIGINS","*")
    ADMIN_TOKEN = os.getenv("ADMIN_TOKEN","changeme-admin-token")
    SMTP_HOST = os.getenv("SMTP_HOST","")
    SMTP_PORT = int(os.getenv("SMTP_PORT","587"))
    SMTP_USER = os.getenv("SMTP_USER","")
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD","")
    SMTP_FROM = os.getenv("SMTP_FROM","no-reply@suppack.local")
