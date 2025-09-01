# backend/scripts/seed_inventory.py
from backend.models_inventory import db, Supplement, Inventory, Rule, QuizQuestion
from backend.app import app

def upsert(model, match: dict, defaults: dict | None = None):
    inst = model.query.filter_by(**match).first()
    if inst:
        for k, v in (defaults or {}).items():
            setattr(inst, k, v)
    else:
        payload = {**match, **(defaults or {})}
        inst = model(**payload)
        db.session.add(inst)
    return inst

def upsert_rule(supplement_id: int, name: str, logic: dict, priority: int = 100):
    r = Rule.query.filter_by(supplement_id=supplement_id, name=name).first()
    if r:
        r.logic = logic
        r.priority = priority
    else:
        db.session.add(Rule(supplement_id=supplement_id, name=name, logic=logic, priority=priority))

with app.app_context():
    db.create_all()

    whey = upsert(Supplement,
        match={"sku": "WHEY-ISO-CHOC"},
        defaults=dict(
            name="Whey Isolate (Chocolate)",
            category="base", brand="SupPack", form="powder",
            is_vegan=False, is_dairy_free=False,
            protein_g_per_serv=25, calories_per_serv=120,
            dosing={"serving_unit":"scoop","serving_size":30,"max_daily_servings":2,"timing":"post"},
            tags=["protein","isolate"], active=True
        )
    )

    vegan = upsert(Supplement,
        match={"sku": "PLANT-PEA-VAN"},
        defaults=dict(
            name="Plant Protein (Vanilla)",
            category="base", brand="SupPack", form="powder",
            is_vegan=True, is_dairy_free=True,
            protein_g_per_serv=22, calories_per_serv=110,
            dosing={"serving_unit":"scoop","serving_size":30,"max_daily_servings":2,"timing":"post"},
            tags=["protein","vegan"], active=True
        )
    )

    creatine = upsert(Supplement,
        match={"sku": "CREA-MONO"},
        defaults=dict(
            name="Creatine Monohydrate",
            category="addins", brand="SupPack", form="powder",
            dosing={"serving_unit":"g","serving_size":5,"max_daily_servings":1,"timing":"post"},
            tags=["strength","muscle_gain"], active=True
        )
    )

    electrolytes = upsert(Supplement,
        match={"sku": "ELECTRO"},
        defaults=dict(
            name="Electrolyte Mix",
            category="addins", brand="SupPack", form="powder",
            dosing={"serving_unit":"g","serving_size":6,"max_daily_servings":2,"timing":"intra"},
            tags=["hydration","endurance"], active=True
        )
    )

    choc = upsert(Supplement,
        match={"sku": "FLAV-CHOC"},
        defaults=dict(
            name="Flavor Shot - Chocolate",
            category="flavors", brand="SupPack", form="powder",
            dosing={"serving_unit":"g","serving_size":3,"max_daily_servings":2,"timing":"any"},
            active=True
        )
    )

    straw = upsert(Supplement,
        match={"sku": "FLAV-STRAW"},
        defaults=dict(
            name="Flavor Shot - Strawberry",
            category="flavors", brand="SupPack", form="powder",
            dosing={"serving_unit":"g","serving_size":3,"max_daily_servings":2,"timing":"any"},
            active=True
        )
    )

    # Inventory (make available)
    for s in (whey, vegan, creatine, electrolytes, choc, straw):
        upsert(Inventory, match={"supplement_id": s.id}, defaults={"on_hand_units": 50, "is_active": True})

    # Rules
    upsert_rule(whey.id, "Non-vegan OK",
        {"and":[
            {"!=": [{"var":"diet"}, "vegan"]},
            {"!=": [{"var":"lactose_intolerance"}, "yes"]}
        ]}, priority=10
    )

    upsert_rule(vegan.id, "Vegan or lactose",
        {"or":[
            {"==":[{"var":"diet"},"vegan"]},
            {"==":[{"var":"lactose_intolerance"},"yes"]}
        ]}, priority=10
    )

    upsert_rule(creatine.id, "Muscle + frequency",
        {"and":[
            {"==":[{"var":"goal"},"muscle_gain"]},
            {">=":[{"var":"workout_freq_per_week"}, 3]}
        ]}, priority=10
    )

    upsert_rule(electrolytes.id, "Hydration need",
        {"or":[
            {"==":[{"var":"goal"},"endurance"]},
            {">=":[{"var":"workout_freq_per_week"}, 4]}
        ]}, priority=10
    )

    # Quiz bank
    upsert(QuizQuestion, match={"key":"goal"}, defaults=dict(
        prompt="What’s your primary goal?", kind="select",
        options=["muscle_gain","fat_loss","endurance","general_health"],
        order=10, required=True
    ))
    upsert(QuizQuestion, match={"key":"diet"}, defaults=dict(
        prompt="Do you follow a specific diet?", kind="select",
        options=["none","vegan","vegetarian","keto"],
        order=20, required=True
    ))
    upsert(QuizQuestion, match={"key":"lactose_intolerance"}, defaults=dict(
        prompt="Are you lactose intolerant?", kind="select",
        options=["no","yes"],
        order=30, required=True
    ))
    upsert(QuizQuestion, match={"key":"workout_freq_per_week"}, defaults=dict(
        prompt="How many workouts per week?", kind="number",
        order=40, required=True
    ))
    upsert(QuizQuestion, match={"key":"caffeine_sensitivity"}, defaults=dict(
        prompt="Caffeine sensitivity?", kind="select",
        options=["low","medium","high"],
        order=50, required=False
    ))

    db.session.commit()
    print("Seeded inventory, rules, and quiz questions (idempotent).")
