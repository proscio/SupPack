# backend/models_inventory.py
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import Index, UniqueConstraint
from sqlalchemy.dialects.sqlite import JSON
db = SQLAlchemy()

class Supplement(db.Model):
    __tablename__ = "supplements"
    id = db.Column(db.Integer, primary_key=True)
    sku = db.Column(db.String(64), nullable=False, unique=True)
    name = db.Column(db.String(120), nullable=False)
    category = db.Column(db.String(32), nullable=False)  # base/addins/flavors
    brand = db.Column(db.String(64))
    form = db.Column(db.String(32))                      # powder/capsule/liquid
    is_vegan = db.Column(db.Boolean, default=False)
    is_dairy_free = db.Column(db.Boolean, default=False)
    has_caffeine = db.Column(db.Boolean, default=False)
    caffeine_mg_per_serv = db.Column(db.Integer, default=0)
    protein_g_per_serv = db.Column(db.Integer, default=0)
    calories_per_serv = db.Column(db.Integer, default=0)
    servings_per_unit = db.Column(db.Integer, default=30)
    allergens = db.Column(JSON, default=list)            # e.g., ["milk","soy"]
    tags = db.Column(JSON, default=list)                 # freeform tags
    dosing = db.Column(JSON, default=dict)               # {serving_unit, serving_size, max_daily_servings, timing}
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index("ix_supp_category", "category"),
    )

class Inventory(db.Model):
    """
    Optional per-SKU stock tracking. If you don’t need lot-level, keep a simple on_hand count.
    """
    __tablename__ = "inventory"
    id = db.Column(db.Integer, primary_key=True)
    supplement_id = db.Column(db.Integer, db.ForeignKey("supplements.id"), nullable=False)
    on_hand_units = db.Column(db.Integer, default=0)  # bottles/tubs/boxes on hand
    is_active = db.Column(db.Boolean, default=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    supplement = db.relationship("Supplement", backref="inventory_rows", lazy="joined")
    __table_args__ = (
        UniqueConstraint("supplement_id", name="uq_inventory_supplement"),
    )

class Rule(db.Model):
    """
    JSONLogic-like eligibility rules applied to a supplement.
    If rule evaluates True, the supplement is ELIGIBLE for that user profile.
    """
    __tablename__ = "rules"
    id = db.Column(db.Integer, primary_key=True)
    supplement_id = db.Column(db.Integer, db.ForeignKey("supplements.id"), nullable=False)
    name = db.Column(db.String(120), nullable=False)
    logic = db.Column(JSON, nullable=False)  # e.g., {"and":[{">=":["workout_freq_per_week",3]}, {"==":["goal","muscle_gain"]}]}
    priority = db.Column(db.Integer, default=100)  # lower runs first
    supplement = db.relationship("Supplement", backref="rules", lazy="joined")

class QuizQuestion(db.Model):
    """
    A small, editable bank of questions to tailor what we ask.
    Visibility can be tied to inventory (via 'visible_if').
    """
    __tablename__ = "quiz_questions"
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(64), nullable=False, unique=True)  # e.g., "goal"
    prompt = db.Column(db.String(500), nullable=False)
    kind = db.Column(db.String(16), nullable=False)              # text, number, select, multiselect, boolean
    options = db.Column(JSON, default=list)   # for select/multiselect
    required = db.Column(db.Boolean, default=True)
    order = db.Column(db.Integer, default=100)
    visible_if = db.Column(JSON, default=None)  # JSONLogic on current answers/inventory signals
