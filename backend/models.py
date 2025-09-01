from sqlalchemy.orm import declarative_base
from sqlalchemy import Column, Integer, String, Float, Boolean, Text, ForeignKey

Base = declarative_base()

class Supplement(Base):
    __tablename__ = "supplements"
    id = Column(String, primary_key=True)
    display_name = Column(String, nullable=False)
    category = Column(String, nullable=False)
    unit = Column(String)
    default_dose = Column(Float)
    flavorable = Column(Boolean, default=False)

class Flavor(Base):
    __tablename__ = "flavors"
    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)

class SupplementFlavor(Base):
    __tablename__ = "supplement_flavors"
    supplement_id = Column(String, ForeignKey("supplements.id"), primary_key=True)
    flavor_id = Column(String, ForeignKey("flavors.id"), primary_key=True)

class SupplementRule(Base):
    __tablename__ = "supplement_rules"
    id = Column(Integer, primary_key=True, autoincrement=True)
    supplement_id = Column(String, ForeignKey("supplements.id"), nullable=False)
    priority = Column(Integer, default=100)
    predicate_json = Column(Text, nullable=False)
    slots_json = Column(Text)
    score = Column(Integer, default=10)

class DosingRule(Base):
    __tablename__ = "dosing_rules"
    id = Column(Integer, primary_key=True, autoincrement=True)
    supplement_id = Column(String, ForeignKey("supplements.id"), nullable=False)
    formula_json = Column(Text, nullable=False)
    min_dose = Column(Float)
    max_dose = Column(Float)

class Plan(Base):
    __tablename__ = "plans"
    id = Column(Integer, primary_key=True, autoincrement=True)
    snapshot_json = Column(Text, nullable=False)

class PlanPack(Base):
    __tablename__ = "plan_packs"
    id = Column(Integer, primary_key=True, autoincrement=True)
    plan_id = Column(Integer, ForeignKey("plans.id"))
    day_of_week = Column(Integer, nullable=False)
    time_slot = Column(String, nullable=False)
    tier = Column(String, nullable=False)

class PlanPackItem(Base):
    __tablename__ = "plan_pack_items"
    id = Column(Integer, primary_key=True, autoincrement=True)
    plan_pack_id = Column(Integer, ForeignKey("plan_packs.id"))
    supplement_id = Column(String)
    dose = Column(Float)
    unit = Column(String)
