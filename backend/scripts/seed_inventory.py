# scripts/seed_inventory.py
from models_inventory import db, Supplement, Inventory, Rule, QuizQuestion
from app import app  # assumes app initializes db

def upsert(model, defaults=None, **kwargs):
    inst = model.query.filter_by(**kwargs).first()
    if inst:
        for k, v in (defaults or {}).items():
            setattr(inst, k, v)
    else:
        payload = {**kwargs, **(defaults or {})}
        inst = model(**payload)
        db.session.add(inst)
    return inst

with app.app_context():
    db.create_all()

    whey = upsert(Supplement,
        sku="WHEY-ISO-CHOC",
        defaults=dict(
            name="Whey Isolate (Chocolate)",
            category="base", brand="SupPack", form="powder",
            is_vegan=False, is_dairy_free=False,
            protein_g_per_serv=25, calories_per_serv=120,
            dosing={"serving_unit":"scoop","serving_size":30,"max_daily_servings":2,"timing":"post"},
            tags=["protein","isolate"]
        )
    )
    vegan = upsert(Supplement,
        sku="PLANT-PEA-VAN",
        defaults=dict(
            name="Plant Protein (Vanilla)",
            category="base", brand="SupPack", form="powder",
            is_vegan=True, is_dairy_free=True,
            protein_g_per_serv=22, calories_per_serv=110,
            dosing={"serving_unit":"scoop","serving_size":30,"max_daily_servings":2,"timing":"post"},
            tags=["protein","vegan"]
        )
    )
    creatine = upsert(Supplement,
        sku="CREA-MONO",
        defaults=dict(
            name="Creatine Monohydrate",
            category="addins", brand="SupPack", form="powder",
            dosing={"serving_unit":"g","serving_size":5,"max_daily_servings":1,"timing":"post"},
            tags=["strength","muscle_gain"]
        )
    )
    electrolytes = upsert(Supplement,
        sku="ELECTRO",
        defaults=dict(
            name="Electrolyte Mix",
            category="addins", brand="SupPack", form="powder",
            dosing={"serving_unit":"g","serving_size":6,"max_daily_servings":2,"timing":"intra"},
            tags=["hydration","endurance"]
        )
    )
    choc = upsert(Supplement,
        sku="FLAV-CHOC",
        defaults=dict(
            name="Flavor Shot - Chocolate",
            category="flavors", brand="SupPack", form="powder",
            dosing={"serving_unit":"g","serving_size":3,"max_daily_servings":2,"timing":"any"}
        )
    )
    straw = upsert(Supplement,
        sku="FLAV-STRAW",
        defaults=dict(
            name="Flavor Shot - Strawberry",
            category="flavors", brand="SupPack", form="powder",
            dosing={"serving_unit":"g","serving_size":3,"max_daily_servings":2,"timing":"any"}
        )
    )

    # Inventory → make them available
    for s in (whey, vegan, creatine, electrolytes, choc, straw):
        upsert(Inventory, supplement_id=s.id, defaults=dict(on_hand_units=50, is_active=True))

    # Rules (JSONLogic-style)
    # Whey: exclude vegans or lactose intolerance
    db.session.add(Rule(supplement_id=whey.id, name="Non-vegan OK", priority=10,
        logic={"and":[
            {"!=": [{"var":"diet"}, "vegan"]},
            {"!=": [{"var":"lactose_intolerance"}, "yes"]}
        ]}
    ))
    # Plant protein: require vegan OR lactose intolerance
    db.session.add(Rule(supplement_id=vegan.id, name="Vegan or lactose", priority=10,
        logic={"or":[
            {"==":[{"var":"diet"},"vegan"]},
            {"==":[{"var":"lactose_intolerance"},"yes"]}
        ]}
    ))
    # Creatine: muscle_gain and >=3 workouts/week
    db.session.add(Rule(supplement_id=creatine.id, name="Muscle + frequency", priority=10,
        logic={"and":[
            {"==":[{"var":"goal"},"muscle_gain"]},
            {">=":[{"var":"workout_freq_per_week"}, 3]}
        ]}
    ))
    # Electrolytes: endurance or workouts >=4/week
    db.session.add(Rule(supplement_id=electrolytes.id, name="Hydration need", priority=10,
        logic={"or":[
            {"==":[{"var":"goal"},"endurance"]},
            {">=":[{"var":"workout_freq_per_week"}, 4]}
        ]}
    ))

    # Quiz bank
    upsert(QuizQuestion, key="goal", defaults=dict(
        prompt="What’s your primary goal?", kind="select",
        options=["muscle_gain","fat_loss","endurance","general_health"],
        order=10, required=True
    ))
    upsert(QuizQuestion, key="diet", defaults=dict(
        prompt="Do you follow a specific diet?", kind="select",
        options=["none","vegan","vegetarian","keto"],
        order=20, required=True
    ))
    upsert(QuizQuestion, key="lactose_intolerance", defaults=dict(
        prompt="Are you lactose intolerant?", kind="select",
        options=["no","yes"],
        order=30, required=True
    ))
    upsert(QuizQuestion, key="workout_freq_per_week", defaults=dict(
        prompt="How many workouts per week?", kind="number",
        order=40, required=True
    ))
    upsert(QuizQuestion, key="caffeine_sensitivity", defaults=dict(
        prompt="Caffeine sensitivity?", kind="select",
        options=["low","medium","high"],
        order=50, required=False
    ))

    db.session.commit()
    print("Seeded inventory, rules, and quiz questions.")
