# backend/routes_quiz.py
from flask import Blueprint, request, jsonify
from .services_quiz import next_questions, craft_plan

quiz_bp = Blueprint("quiz", __name__, url_prefix="/api/quiz")

@quiz_bp.get("/schema")
def quiz_schema():
    answers = request.args.to_dict(flat=True)
    # coerce some ints where expected, left simple for brevity
    qs = next_questions(answers)
    payload = []
    for q in qs:
        payload.append({
            "key": q.key,
            "prompt": q.prompt,
            "kind": q.kind,
            "options": q.options or [],
            "required": q.required
        })
    return jsonify({"questions": payload})

@quiz_bp.post("/plan")
def quiz_plan():
    data = request.get_json(force=True) or {}
    plan = craft_plan(data)
    return jsonify({"plan": plan})
