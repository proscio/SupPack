from typing import Dict, Any, List, Tuple
from .models import db, Supplement, Inventory, Rule, QuizQuestion
from .logic import evaluate

def _coerce_numbers(answers: Dict[str, Any]) -> Dict[str, Any]:
    for k in ("age","weight_lb","workout_freq_per_week","water"):
        if k in answers:
            try: answers[k] = int(answers[k])
            except: pass
    return answers

def get_active_inventory_ids() -> List[int]:
    rows = Inventory.query.filter_by(is_active=True).all()
    if not rows:
        return [s.id for s in Supplement.query.filter_by(active=True).all()]
    return [r.supplement_id for r in rows if (r.on_hand_units or 0) > 0]

def next_questions(current_answers: Dict[str, Any]) -> List[QuizQuestion]:
    current_answers = _coerce_numbers(dict(current_answers))
    qs = QuizQuestion.query.order_by(QuizQuestion.order.asc()).all()
    out = []
    for q in qs:
        if q.key in current_answers:
            continue
        if q.visible_if and not evaluate(q.visible_if, current_answers):
            continue
        out.append(q)
    return out

def eligible_supplements(answers: Dict[str, Any]) -> List[Tuple[Supplement, int]]:
    answers = _coerce_numbers(dict(answers))
    active_ids = set(get_active_inventory_ids())
    candidates = Supplement.query.filter_by(active=True).all()
    results: List[Tuple[Supplement, int]] = []
    for supp in candidates:
        if supp.id not in active_ids:
            continue
        ok = True
        if supp.rules:
            ok = all(evaluate(rule.logic, answers) for rule in sorted(supp.rules, key=lambda r: r.priority))
        if ok:
            weight = int(supp.recommendation_weight or 0)
            results.append((supp, weight))
    results.sort(key=lambda t: (-t[1], t[0].name.lower()))
    return results

def craft_plan(answers: Dict[str, Any]) -> Dict[str, Any]:
    picks = eligible_supplements(answers)
    cat_map = {"base": [], "preworkout": [], "addins": [], "flavors": []}
    for supp, weight in picks:
        cat = (supp.category or "addins").lower()
        if cat not in cat_map:
            cat_map[cat] = []
        cat_map[cat].append({
            "sku": supp.sku, "name": supp.name, "brand": supp.brand,
            "subtype": supp.subtype, "weight": weight, "dosing": supp.dosing or {},
            "notes": ", ".join(supp.tags or [])
        })
    for k in list(cat_map.keys()):
        cat_map[k] = cat_map[k][:3]
    return cat_map
