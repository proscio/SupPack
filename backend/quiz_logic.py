from __future__ import annotations
from typing import Any, Dict, List
import math

# -------------------------------
# Helpers
# -------------------------------

def to_kg(weight: float, unit: str) -> float:
    """
    Convert weight to kilograms. Supported units: 'lb' (pounds) or 'kg' (passthrough).
    """
    unit = (unit or "lb").strip().lower()
    return weight * 0.45359237 if unit == "lb" else float(weight)

def _b(val: Any) -> bool:
    """
    Coerce truthy inputs from mixed sources (form fields, JSON) into bool.
    Accepts: True/False, '1', 'true', 'yes', 'y' (case-insensitive).
    """
    if isinstance(val, bool):
        return val
    return str(val).strip().lower() in {"1", "true", "yes", "y"}

# -------------------------------
# Core
# -------------------------------

def compute_plan(state: Dict[str, Any], cfg: Any) -> Dict[str, Any]:
    """
    Build a supplement plan from quiz 'state' and optional config 'cfg'.

    Inputs (from `state`, strings/numbers/booleans):
      - age, sex, weight, unit ('lb'|'kg'), days, time, water (glasses/day)
      - trainingTypes: list[str] e.g., ["weightlifting", "running"]
      - vegetarian, vegan, dairyFree, caffeineSensitive, onMeds (booleans)
      - goals: list[str] OR single 'goal' string (fallback)
      - proteinNow: current daily protein from food (grams)

    Config (from `cfg`, with sensible defaults if missing):
      - base_factor, muscle_factor, fatloss_factor, endurance_factor

    Returns:
      {
        "summary": {...},
        "protein_g": int,
        "protein_note": str,
        "recommendations": [ {name, dose, timing, notes}, ... ],
        "schedule": { "Morning": [...], "Preworkout": [...], "Postworkout": [...], "Evening": [...] },
        "advisories": [ ... ]
      }
    """
    # -------- Input normalization --------
    age = int(state.get("age") or 0)
    if age < 16:
        raise ValueError("Age must be 16+")

    sex = (state.get("sex") or "unspecified").strip().lower()

    weight = float(state.get("weight") or 0.0)
    unit = (state.get("unit") or "lb").strip().lower()
    kg = to_kg(weight, unit)

    days = int(state.get("days") or 0)
    time_of_day = (state.get("time") or "none").strip().lower()
    water = int(state.get("water") or 0)  # glasses/day (user-defined scale)

    # Training types (make a set for quick membership checks)
    training_list = state.get("trainingTypes") or []
    tset = set(x.strip().lower() for x in training_list if x)

    # Dietary/sensitivity flags
    vegetarian = _b(state.get("vegetarian"))
    vegan = _b(state.get("vegan"))
    dairy_free = _b(state.get("dairyFree"))
    caffeine_sensitive = _b(state.get("caffeineSensitive"))
    on_meds = _b(state.get("onMeds"))

    # Goals: accept either a list under 'goals' or a single value 'goal'
    goals = state.get("goals")
    if not goals:
        single_goal = state.get("goal")
        goals = [single_goal] if single_goal else []
    goals = [str(g).strip().lower() for g in goals]

    # Current protein intake (grams/day from diet)
    protein_now = float(state.get("proteinNow") or 0.0)

    # -------- Protein target (g/day) --------
    # Base factor and goal/training overrides
    factor = float(getattr(cfg, "base_factor", 1.6))

    if "muscle" in goals:
        factor = max(factor, float(getattr(cfg, "muscle_factor", 2.0)))
    if "fatloss" in goals:
        factor = max(factor, float(getattr(cfg, "fatloss_factor", 1.8)))
    if "endurance" in goals:
        factor = max(factor, float(getattr(cfg, "endurance_factor", 1.6)))

    # Training-type nudges
    if {"weightlifting", "powerlifting"} & tset:
        factor = max(factor, float(getattr(cfg, "muscle_factor", 2.0)))
    if {"running", "cycling", "team_sport", "crossfit"} & tset:
        factor = max(factor, 1.8)

    # Cap the factor at 2.2 g/kg/day (generally accepted upper, configurable if needed)
    protein_g = min(2.2, factor) * kg

    # Amount to supplement via powder (scoops)
    # Assume ~25 g protein per scoop (adjustable)
    scoop_g = 25.0
    powder_g = max(0.0, protein_g - (protein_now or 0.0))

    # Round to the nearest 0.5 scoop for simplicity
    raw_scoops = powder_g / scoop_g if scoop_g else 0.0
    scoops = max(0.0, round(raw_scoops * 2) / 2)

    # Plant-first if user is vegan, or vegetarian + dairy-free
    plant = bool(vegan or (vegetarian and dairy_free))

    # -------- Recommendations --------
    recs: List[Dict[str, Any]] = []
    protein_note = ""

    if scoops > 0:
        protein_name = "Plant protein powder" if plant else ("Whey isolate (low lactose)" if dairy_free else "Whey protein")
        recs.append({
            "name": protein_name,
            "dose": f"{powder_g:.0f} g protein/day (~{scoops:.1f} scoops)",
            "timing": "Split across meals; include 20–40 g within 2 hrs post-workout.",
            "notes": "One scoop ≈ 25 g protein."
        })
        protein_note = f"(≈ {scoops:.1f} scoops of {'plant' if plant else 'whey'} protein if food falls short)"
    else:
        recs.append({
            "name": "Protein powder (optional)",
            "dose": "Use only if dietary protein falls short of target.",
            "timing": "As needed.",
            "notes": "Aim ~1.6–2.2 g/kg/day total."
        })

    # Creatine (universal for strength/lean mass; safe across most goals)
    recs.append({
        "name": "Creatine monohydrate",
        "dose": "3–5 g daily",
        "timing": "Any time",
        "notes": "Strength & lean mass"
    })

    # Pre-workout (stim vs. stim-free)
    # Trigger if they train (days>0), seek focus, or listed training types.
    trains = days > 0 or bool(tset) or ("focus" in goals)
    if trains:
        if caffeine_sensitive:
            recs.append({
                "name": "Pre-workout (stimulant-free)",
                "dose": "L-citrulline 6–8 g, beta-alanine 3.2 g",
                "timing": "30–45 min before training",
                "notes": "No caffeine"
            })
        else:
            recs.append({
                "name": "Pre-workout (caffeinated)",
                "dose": "Caffeine 150–200 mg + L-citrulline 6–8 g + beta-alanine 3.2 g",
                "timing": "30–45 min before training",
                "notes": "Avoid late evening"
            })

    # Electrolytes for endurance, frequent training, or low water intake
    if ("endurance" in goals) or ({"running", "cycling", "team_sport", "crossfit"} & tset) or (water < 8):
        recs.append({
            "name": "Electrolytes",
            "dose": "Na 500–1,000 mg during long/intense sessions",
            "timing": "During training or hot days",
            "notes": "Add K & Mg as needed"
        })

    # Daily health staples
    recs.extend([
        {"name": "Probiotic", "dose": "≥10B CFU/day", "timing": "Morning or with a light meal", "notes": "Choose reputable brand"},
        {"name": "Multivitamin/mineral", "dose": "As directed", "timing": "With food", "notes": "Bridges routine gaps"},
        {"name": "Omega-3 (EPA+DHA)", "dose": "1,000–2,000 mg/day", "timing": "With meals", "notes": "Use algae oil if vegan"},
        {"name": "Vitamin D3", "dose": "1,000–2,000 IU/day", "timing": "Morning with fat", "notes": "Consider labs"},
        {"name": "Magnesium", "dose": "200–400 mg", "timing": "Evening", "notes": "May aid sleep & relaxation"},
    ])

    # -------- Schedule bucketing --------
    schedule = {"Morning": [], "Preworkout": [], "Postworkout": [], "Evening": []}
    for r in recs:
        t = (r.get("timing") or "").lower()
        if "morning" in t:
            schedule["Morning"].append(r)
        elif "before training" in t or "pre-workout" in t or "preworkout" in t:
            schedule["Preworkout"].append(r)
        elif "post" in t:
            schedule["Postworkout"].append(r)
        elif "evening" in t or "bed" in t:
            schedule["Evening"].append(r)
        else:
            # Default bucket: Morning (keeps schedule deterministic)
            schedule["Morning"].append(r)

    # -------- Advisories --------
    advisories: List[str] = []
    if on_meds:
        advisories.append("Review stimulants with a clinician")

    # -------- Output --------
    summary = {
        "age": age,
        "sex": sex,
        "weight_lb": round(weight if unit == "lb" else weight * 2.20462),
        "weight_kg": round(kg, 1),
        "goals": goals,
        "days": days,
        "time": time_of_day,
        "water": water,
        "training_types": sorted(tset),
    }

    return {
        "summary": summary,
        "protein_g": int(round(protein_g)),
        "protein_note": protein_note,
        "recommendations": recs,
        "schedule": schedule,
        "advisories": advisories,
    }
