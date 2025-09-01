# backend/platform_constants.py
from enum import Enum

class Category(str, Enum):
    BASE = "base"       # e.g., proteins
    ADDIN = "addins"    # e.g., creatine, electrolytes, greens
    FLAVOR = "flavors"  # flavor powders

# Allowed attributes on a supplement record (DB), used by quiz + rules
CANON_ATTRS = {
    "sku", "name", "category", "brand", "form",         # 'powder', 'capsule', 'liquid'
    "is_vegan", "is_dairy_free", "has_caffeine",
    "caffeine_mg_per_serv", "protein_g_per_serv",
    "calories_per_serv", "servings_per_unit",
    "allergens", "tags"  # list-of-str in JSON
}

# Default dosing keys (DB 'dosing' JSON uses these keys unless overridden)
DEFAULT_DOSING_KEYS = {
    "serving_unit",     # "scoop", "g", "capsule"
    "serving_size",     # numeric
    "max_daily_servings",
    "timing"            # "pre", "intra", "post", "am", "pm"
}

# Quiz canonical signals we’ll collect from users (drives the rules engine)
QUIZ_SIGNALS = {
    "age", "sex", "weight_lb", "goal",          # goal: "muscle_gain", "fat_loss", "endurance", etc.
    "diet": {"vegan", "vegetarian", "keto", "none"},
    "caffeine_sensitivity": {"low", "medium", "high"},
    "medications": {"yes", "no"},
    "lactose_intolerance": {"yes", "no"},
    "workout_freq_per_week", "water_intake_oz",
    "current_supps": []          # list of strings
}
