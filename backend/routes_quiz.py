# backend/routes_quiz.py
from flask import Blueprint, request, jsonify
from .services_quiz import next_questions, craft_plan

quiz_bp = Blueprint("quiz", __name__, url_prefix="/api/quiz")

NUMERIC_KEYS = ("workout_freq_per_week", "age", "weight_lb")
REQUIRED_KEYS = ("goal", "diet", "lactose_intolerance", "workout_freq_per_week")

def _coerce_numbers(data: dict):
    for k in NUMERIC_KEYS:
        if k in data:
            try:
                data[k] = int(data[k])
            except Exception:
                # leave as-is; validator will catch bad types if needed
                pass
    return data

@quiz_bp.get("/schema")
def quiz_schema():
    answers = request.args.to_dict(flat=True)
    _coerce_numbers(answers)
    qs = next_questions(answers)
    payload = [{
        "key": q.key,
        "prompt": q.prompt,
        "kind": q.kind,
        "options": q.options or [],
        "required": q.required
    } for q in qs]
    return jsonify({"questions": payload})

@quiz_bp.post("/plan")
def quiz_plan():
    data = request.get_json(force=True) or {}
    _coerce_numbers(data)

    # Basic required field validation
    missing = [k for k in REQUIRED_KEYS if k not in data or data[k] in ("", None)]
    if missing:
        return jsonify({
            "error": "missing_required_fields",
            "missing": missing,
            "message": f"Please provide: {', '.join(missing)}"
        }), 400

    plan = craft_plan(data)
    return jsonify({"plan": plan})
