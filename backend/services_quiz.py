# backend/services_quiz.py
from typing import Dict, Any, List
from .models_inventory import db, Supplement, Inventory, Rule, QuizQuestion
from .logic import evaluate

def get_active_inventory_ids() -> List[int]:
    rows = Inventory.query.filter_by(is_active=True).all()
    # if no inventory rows exist, assume everything active in catalog is “available”
    if not rows:
        return [s.id for s in Supplement.query.filter_by(active=True).all()]
    return [r.supplement_id for r in rows if r.on_hand_units and r.on_hand_units > 0]

def next_questions(current_answers: Dict[str, Any]) -> List[QuizQuestion]:
    """
    Return the (remaining) questions ordered, filtered by visible_if.
    """
    qs = QuizQuestion.query.order_by(QuizQuestion.order.asc()).all()
    out = []
    for q in qs:
        if q.key in current_answers:
            continue
        if q.visible_if:
            if not evaluate(q.visible_if, current_answers):
                continue
        out.append(q)
    return out

def eligible_supplements(answers: Dict[str, Any]) -> List[Supplement]:
    active_ids = set(get_active_inventory_ids())
    candidates = Supplement.query.filter_by(active=True).all()
    eligible = []
    for supp in candidates:
        if supp.id not in active_ids:
            continue
        if not supp.rules:  # if no rules, treat as globally eligible
            eligible.append(supp)
            continue
        # All rules are ANDed by default; you can switch to OR by priority groups if desired
        ok = all(evaluate(rule.logic, answers) for rule in sorted(supp.rules, key=lambda r: r.priority))
        if ok:
            eligible.append(supp)
    return eligible

def craft_plan(answers: Dict[str, Any]) -> Dict[str, Any]:
    """
    Returns a structured plan:
    {
      "base": [ {supplement, dose} ],
      "addins": [...],
      "flavors": [...]
    }
    """
    picks = eligible_supplements(answers)
    plan = {"base": [], "addins": [], "flavors": []}

    # Simple policy examples; you can later externalize to config
    # - Choose exactly 1 base protein, prefer dairy-free if lactose intolerance
    bases = [s for s in picks if s.category == "base"]
    # prioritize constraints first to avoid falling back to an ineligible first item
    if answers.get("diet") == "vegan":
        bases = [s for s in bases if s.is_vegan]
    if answers.get("lactose_intolerance") == "yes":
        bases = [s for s in bases if s.is_dairy_free]
    base_choice = bases[:1]
    for s in base_choice:
        plan["base"].append({
            "sku": s.sku, "name": s.name, "dosing": s.dosing or {},
            "notes": "Primary protein"
        })

    # - Add creatine for muscle_gain and >=3 workouts/week
    addins = [s for s in picks if s.category == "addins"]
    addins_out = []
    for s in addins:
        addins_out.append({"sku": s.sku, "name": s.name, "dosing": s.dosing or {}})
    plan["addins"] = addins_out

    # - Flavors are optional; offer up to 2
    flavors = [s for s in picks if s.category == "flavors"][:2]
    plan["flavors"] = [{"sku": s.sku, "name": s.name, "dosing": s.dosing or {}} for s in flavors]

    return plan
