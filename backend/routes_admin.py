from datetime import datetime
from flask import Blueprint, request, jsonify, abort
from .config import Config
from .models import db, User, Supplement, Inventory, Rule, QuizQuestion, EmailTemplate, EmailSubscriber, EmailCampaign, ConsultationSlot, ZoomLink
from .mailer import send_email

admin_bp = Blueprint("admin", __name__, url_prefix="/admin/api")

def require_admin():
    token = request.headers.get("X-Admin-Token")
    if token != Config.ADMIN_TOKEN:
        abort(401, description="Unauthorized")

def parse_json():
    return request.get_json(silent=True) or {}

@admin_bp.get("/users")
def list_users():
    require_admin()
    users = User.query.order_by(User.created_at.desc()).all()
    return jsonify([{"id":u.id,"email":u.email,"name":u.name,"is_admin":u.is_admin} for u in users])

@admin_bp.post("/users")
def create_user():
    require_admin()
    d = parse_json()
    u = User(email=d["email"], name=d.get("name"), password_hash=d.get("password_hash",""), is_admin=bool(d.get("is_admin",False)))
    db.session.add(u); db.session.commit()
    return jsonify({"id":u.id}), 201

@admin_bp.patch("/users/<int:uid>")
def update_user(uid):
    require_admin()
    u = User.query.get_or_404(uid); d = parse_json()
    for f in ("email","name","password_hash","is_admin"):
        if f in d: setattr(u, f, d[f])
    db.session.commit()
    return jsonify({"ok":True})

@admin_bp.delete("/users/<int:uid>")
def delete_user(uid):
    require_admin()
    u = User.query.get_or_404(uid); db.session.delete(u); db.session.commit()
    return jsonify({"ok":True})

@admin_bp.get("/supplements")
def list_supps():
    require_admin()
    ss = Supplement.query.order_by(Supplement.category.asc(), Supplement.name.asc()).all()
    out = []
    for s in ss:
        inv = s.inventory_rows[0].on_hand_units if s.inventory_rows else 0
        out.append({"id":s.id,"sku":s.sku,"name":s.name,"category":s.category,"subtype":s.subtype,
                    "recommendation_weight":s.recommendation_weight,"active":s.active,"on_hand_units":inv})
    return jsonify(out)

@admin_bp.post("/supplements")
def create_supp():
    require_admin()
    d = parse_json()
    s = Supplement(sku=d["sku"], name=d["name"], category=d.get("category","addins"), subtype=d.get("subtype"),
                   brand=d.get("brand"), form=d.get("form"), is_vegan=bool(d.get("is_vegan",False)),
                   is_dairy_free=bool(d.get("is_dairy_free",False)), has_caffeine=bool(d.get("has_caffeine",False)),
                   caffeine_mg_per_serv=int(d.get("caffeine_mg_per_serv",0)),
                   protein_g_per_serv=int(d.get("protein_g_per_serv",0)), calories_per_serv=int(d.get("calories_per_serv",0)),
                   servings_per_unit=int(d.get("servings_per_unit",30)), allergens=d.get("allergens",[]), tags=d.get("tags",[]),
                   dosing=d.get("dosing",{}), active=bool(d.get("active",True)),
                   recommendation_weight=int(d.get("recommendation_weight",100)))
    db.session.add(s); db.session.commit()
    if "on_hand_units" in d:
        inv = Inventory(supplement_id=s.id, on_hand_units=int(d.get("on_hand_units",0)), is_active=True)
        db.session.add(inv); db.session.commit()
    return jsonify({"id": s.id}), 201

@admin_bp.patch("/supplements/<int:sid>")
def update_supp(sid):
    require_admin()
    s = Supplement.query.get_or_404(sid); d = parse_json()
    for f in ("sku","name","category","subtype","brand","form","is_vegan","is_dairy_free","has_caffeine",
              "caffeine_mg_per_serv","protein_g_per_serv","calories_per_serv","servings_per_unit",
              "allergens","tags","dosing","active","recommendation_weight"):
        if f in d: setattr(s, f, d[f])
    db.session.commit()
    return jsonify({"ok":True})

@admin_bp.post("/inventory/<int:sid>")
def set_inventory(sid):
    require_admin()
    s = Supplement.query.get_or_404(sid); d = parse_json()
    inv = (s.inventory_rows[0] if s.inventory_rows else Inventory(supplement_id=s.id))
    inv.on_hand_units = int(d.get("on_hand_units",0))
    inv.is_active = bool(d.get("is_active",True))
    db.session.add(inv); db.session.commit()
    return jsonify({"ok":True})

@admin_bp.get("/rules/<int:supplement_id>")
def list_rules(supplement_id):
    require_admin()
    rules = Rule.query.filter_by(supplement_id=supplement_id).order_by(Rule.priority.asc()).all()
    return jsonify([{"id":r.id,"name":r.name,"logic":r.logic,"priority":r.priority} for r in rules])

@admin_bp.post("/rules/<int:supplement_id>")
def create_rule(supplement_id):
    require_admin()
    d = parse_json()
    r = Rule(supplement_id=supplement_id, name=d["name"], logic=d.get("logic",{}), priority=int(d.get("priority",100)))
    db.session.add(r); db.session.commit()
    return jsonify({"id": r.id}), 201

@admin_bp.patch("/rules/<int:rid>")
def update_rule(rid):
    require_admin()
    r = Rule.query.get_or_404(rid); d = parse_json()
    if "name" in d: r.name = d["name"]
    if "logic" in d: r.logic = d["logic"]
    if "priority" in d: r.priority = int(d["priority"])
    db.session.commit()
    return jsonify({"ok":True})

@admin_bp.delete("/rules/<int:rid>")
def delete_rule(rid):
    require_admin()
    r = Rule.query.get_or_404(rid); db.session.delete(r); db.session.commit()
    return jsonify({"ok":True})

@admin_bp.get("/questions")
def list_questions():
    require_admin()
    qs = QuizQuestion.query.order_by(QuizQuestion.order.asc()).all()
    return jsonify([{"id":q.id,"key":q.key,"prompt":q.prompt,"kind":q.kind,"options":q.options,
                     "required":q.required,"order":q.order,"visible_if":q.visible_if} for q in qs])

@admin_bp.post("/questions")
def create_question():
    require_admin()
    d = parse_json()
    q = QuizQuestion(key=d["key"], prompt=d["prompt"], kind=d.get("kind","text"),
                     options=d.get("options",[]), required=bool(d.get("required",True)),
                     order=int(d.get("order",100)), visible_if=d.get("visible_if"))
    db.session.add(q); db.session.commit()
    return jsonify({"id": q.id}), 201

@admin_bp.patch("/questions/<int:qid>")
def update_question(qid):
    require_admin()
    q = QuizQuestion.query.get_or_404(qid); d = parse_json()
    for f in ("key","prompt","kind","options","required","order","visible_if"):
        if f in d: setattr(q, f, d[f])
    db.session.commit()
    return jsonify({"ok":True})

@admin_bp.delete("/questions/<int:qid>")
def delete_question(qid):
    require_admin()
    q = QuizQuestion.query.get_or_404(qid); db.session.delete(q); db.session.commit()
    return jsonify({"ok":True})

@admin_bp.post("/email/templates")
def create_template():
    require_admin()
    d = parse_json()
    t = EmailTemplate(name=d["name"], subject=d.get("subject",""), html=d.get("html",""), text=d.get("text",""))
    db.session.add(t); db.session.commit()
    return jsonify({"id": t.id}), 201

@admin_bp.get("/email/templates")
def list_templates():
    require_admin()
    ts = EmailTemplate.query.order_by(EmailTemplate.created_at.desc()).all()
    return jsonify([{"id":t.id,"name":t.name,"subject":t.subject} for t in ts])

@admin_bp.post("/email/subscribers")
def add_subscriber():
    require_admin()
    d = parse_json()
    sub = EmailSubscriber(email=d["email"], name=d.get("name"), tags=d.get("tags",[]), active=bool(d.get("active",True)))
    db.session.add(sub); db.session.commit()
    return jsonify({"id": sub.id}), 201

@admin_bp.get("/email/subscribers")
def list_subscribers():
    require_admin()
    ss = EmailSubscriber.query.order_by(EmailSubscriber.created_at.desc()).all()
    return jsonify([{"id":s.id,"email":s.email,"name":s.name,"active":s.active,"tags":s.tags} for s in ss])

@admin_bp.post("/email/campaigns")
def create_campaign():
    require_admin()
    d = parse_json()
    camp = EmailCampaign(name=d["name"], template_id=int(d["template_id"]), status="draft")
    db.session.add(camp); db.session.commit()
    return jsonify({"id": camp.id}), 201

@admin_bp.post("/email/send/<int:campaign_id>")
def send_campaign(campaign_id):
    require_admin()
    camp = EmailCampaign.query.get_or_404(campaign_id); tmpl = camp.template
    subs = EmailSubscriber.query.filter_by(active=True).all()
    sent = 0
    for s in subs:
        if send_email(s.email, tmpl.subject, tmpl.html, tmpl.text):
            sent += 1
    camp.status = "sent"; db.session.commit()
    return jsonify({"sent":sent,"status":camp.status})

@admin_bp.post("/consultations/slots")
def create_slot():
    require_admin()
    d = parse_json()
    slot = ConsultationSlot(consultant_name=d.get("consultant_name","Consultant"),
                            start_time=datetime.fromisoformat(d["start_time"]),
                            end_time=datetime.fromisoformat(d["end_time"]),
                            status=d.get("status","open"), zoom_url=d.get("zoom_url",""), notes=d.get("notes",""))
    db.session.add(slot); db.session.commit()
    return jsonify({"id": slot.id}), 201

@admin_bp.get("/consultations/slots")
def list_slots():
    require_admin()
    slots = ConsultationSlot.query.order_by(ConsultationSlot.start_time.asc()).all()
    return jsonify([{"id":s.id,"consultant_name":s.consultant_name,"start_time":s.start_time.isoformat(),
                     "end_time":s.end_time.isoformat(),"status":s.status,"zoom_url":s.zoom_url,"notes":s.notes} for s in slots])

@admin_bp.patch("/consultations/slots/<int:sid>")
def update_slot(sid):
    require_admin()
    s = ConsultationSlot.query.get_or_404(sid); d = parse_json()
    for f in ("consultant_name","status","zoom_url","notes"):
        if f in d: setattr(s, f, d[f])
    if "start_time" in d: s.start_time = datetime.fromisoformat(d["start_time"])
    if "end_time" in d: s.end_time = datetime.fromisoformat(d["end_time"])
    db.session.commit(); return jsonify({"ok":True})

@admin_bp.delete("/consultations/slots/<int:sid>")
def delete_slot(sid):
    require_admin()
    s = ConsultationSlot.query.get_or_404(sid); db.session.delete(s); db.session.commit()
    return jsonify({"ok":True})

@admin_bp.post("/zoom/links")
def create_zoom_link():
    require_admin()
    d = parse_json()
    z = ZoomLink(title=d["title"], url=d["url"], description=d.get("description",""))
    db.session.add(z); db.session.commit()
    return jsonify({"id": z.id}), 201

@admin_bp.get("/zoom/links")
def list_zoom_links():
    require_admin()
    zs = ZoomLink.query.order_by(ZoomLink.created_at.desc()).all()
    return jsonify([{"id":z.id,"title":z.title,"url":z.url,"description":z.description} for z in zs])
