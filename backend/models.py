from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.dialects.sqlite import JSON
from sqlalchemy import Index, UniqueConstraint

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False, default="")
    name = db.Column(db.String(120))
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Supplement(db.Model):
    __tablename__ = "supplements"
    id = db.Column(db.Integer, primary_key=True)
    sku = db.Column(db.String(64), unique=True, nullable=False)
    name = db.Column(db.String(120), nullable=False)
    category = db.Column(db.String(32), nullable=False)
    subtype = db.Column(db.String(32))
    brand = db.Column(db.String(64))
    form = db.Column(db.String(32))
    is_vegan = db.Column(db.Boolean, default=False)
    is_dairy_free = db.Column(db.Boolean, default=False)
    has_caffeine = db.Column(db.Boolean, default=False)
    caffeine_mg_per_serv = db.Column(db.Integer, default=0)
    protein_g_per_serv = db.Column(db.Integer, default=0)
    calories_per_serv = db.Column(db.Integer, default=0)
    servings_per_unit = db.Column(db.Integer, default=30)
    allergens = db.Column(JSON, default=list)
    tags = db.Column(JSON, default=list)
    dosing = db.Column(JSON, default=dict)
    active = db.Column(db.Boolean, default=True)
    recommendation_weight = db.Column(db.Integer, default=100)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    __table_args__ = (Index("ix_supp_category","category"),)

class Inventory(db.Model):
    __tablename__ = "inventory"
    id = db.Column(db.Integer, primary_key=True)
    supplement_id = db.Column(db.Integer, db.ForeignKey("supplements.id"), nullable=False)
    on_hand_units = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    supplement = db.relationship("Supplement", backref="inventory_rows", lazy="joined")
    __table_args__ = (UniqueConstraint("supplement_id", name="uq_inventory_supplement"),)

class Rule(db.Model):
    __tablename__ = "rules"
    id = db.Column(db.Integer, primary_key=True)
    supplement_id = db.Column(db.Integer, db.ForeignKey("supplements.id"), nullable=False)
    name = db.Column(db.String(120), nullable=False)
    logic = db.Column(JSON, nullable=False)
    priority = db.Column(db.Integer, default=100)
    supplement = db.relationship("Supplement", backref="rules", lazy="joined")

class QuizQuestion(db.Model):
    __tablename__ = "quiz_questions"
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(64), unique=True, nullable=False)
    prompt = db.Column(db.String(500), nullable=False)
    kind = db.Column(db.String(16), nullable=False)
    options = db.Column(JSON, default=list)
    required = db.Column(db.Boolean, default=True)
    order = db.Column(db.Integer, default=100)
    visible_if = db.Column(db.JSON, default=None)

class EmailTemplate(db.Model):
    __tablename__ = "email_templates"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), unique=True, nullable=False)
    subject = db.Column(db.String(255), nullable=False)
    html = db.Column(db.Text, default="")
    text = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class EmailSubscriber(db.Model):
    __tablename__ = "email_subscribers"
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    name = db.Column(db.String(120))
    tags = db.Column(JSON, default=list)
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class EmailCampaign(db.Model):
    __tablename__ = "email_campaigns"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), unique=True, nullable=False)
    template_id = db.Column(db.Integer, db.ForeignKey("email_templates.id"))
    status = db.Column(db.String(32), default="draft")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    template = db.relationship("EmailTemplate", lazy="joined")

class ConsultationSlot(db.Model):
    __tablename__ = "consultation_slots"
    id = db.Column(db.Integer, primary_key=True)
    consultant_name = db.Column(db.String(120), nullable=False)
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(32), default="open")
    zoom_url = db.Column(db.String(500), default="")
    notes = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class ZoomLink(db.Model):
    __tablename__ = "zoom_links"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    url = db.Column(db.String(500), nullable=False)
    description = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
