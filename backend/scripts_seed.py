from .app import app
from .models import db, Supplement, Inventory, Rule, QuizQuestion

def upsert(model, match, defaults=None):
    inst = model.query.filter_by(**match).first()
    if inst:
        for k,v in (defaults or {}).items():
            setattr(inst, k, v)
    else:
        inst = model(**{**match, **(defaults or {})})
        db.session.add(inst)
    return inst

with app.app_context():
    db.create_all()

    pwo_a = upsert(Supplement, {"sku":"PWO-A"}, {"name":"Preworkout A","category":"preworkout","subtype":"stim",
        "brand":"SupPack","form":"powder","has_caffeine":True,"caffeine_mg_per_serv":200,
        "dosing":{"serving_unit":"scoop","serving_size":12,"max_daily_servings":1,"timing":"pre"},
        "tags":["focus","pump"],"recommendation_weight":95})
    pwo_b = upsert(Supplement, {"sku":"PWO-B"}, {"name":"Preworkout B","category":"preworkout","subtype":"stim",
        "brand":"SupPack","form":"powder","has_caffeine":True,"caffeine_mg_per_serv":175,
        "dosing":{"serving_unit":"scoop","serving_size":10,"max_daily_servings":1,"timing":"pre"},
        "tags":["energy"],"recommendation_weight":80})
    whey = upsert(Supplement, {"sku":"WHEY-ISO"}, {"name":"Whey Isolate","category":"base","brand":"SupPack","form":"powder",
        "protein_g_per_serv":25,"dosing":{"serving_unit":"scoop","serving_size":30,"max_daily_servings":2,"timing":"post"},"tags":["protein"],"recommendation_weight":90})
    plant = upsert(Supplement, {"sku":"PLANT-PRO"}, {"name":"Plant Protein","category":"base","brand":"SupPack","form":"powder",
        "is_vegan":True,"is_dairy_free":True,"protein_g_per_serv":22,
        "dosing":{"serving_unit":"scoop","serving_size":30,"max_daily_servings":2,"timing":"post"},"tags":["protein","vegan"],"recommendation_weight":85})
    crea = upsert(Supplement, {"sku":"CREA-MONO"}, {"name":"Creatine Monohydrate","category":"addins","brand":"SupPack","form":"powder",
        "dosing":{"serving_unit":"g","serving_size":5,"max_daily_servings":1,"timing":"any"},"tags":["strength"],"recommendation_weight":100})
    electrolytes = upsert(Supplement, {"sku":"ELECTRO"}, {"name":"Electrolyte Mix","category":"addins","brand":"SupPack","form":"powder",
        "dosing":{"serving_unit":"g","serving_size":6,"max_daily_servings":2,"timing":"intra"},"tags":["hydration"],"recommendation_weight":88})

    for s in (pwo_a,pwo_b,whey,plant,crea,electrolytes):
        upsert(Inventory, {"supplement_id":s.id}, {"on_hand_units":50,"is_active":True})

    # simple rules for vegan/lactose
    from .logic import evaluate
    db.session.add(Rule(supplement_id=plant.id, name="VeganOrLactose", priority=10,
        logic={"or":[ {"==":[{"var":"diet"},"vegan"]}, {"==":[{"var":"lactose_intolerance"},"yes"]} ]}))
    db.session.add(Rule(supplement_id=whey.id, name="NotVeganOrLactose", priority=10,
        logic={"and":[ {"!=":[{"var":"diet"},"vegan"]}, {"!=":[{"var":"lactose_intolerance"},"yes"]} ]}))

    upsert(QuizQuestion, {"key":"goal"}, {"prompt":"Primary goal?","kind":"select",
        "options":["muscle_gain","fat_loss","endurance","general_health"],"order":10,"required":True})
    upsert(QuizQuestion, {"key":"diet"}, {"prompt":"Diet type?","kind":"select",
        "options":["none","vegan","vegetarian","keto"],"order":20,"required":True})
    upsert(QuizQuestion, {"key":"lactose_intolerance"}, {"prompt":"Lactose intolerant?","kind":"select",
        "options":["no","yes"],"order":30,"required":True})
    upsert(QuizQuestion, {"key":"workout_freq_per_week"}, {"prompt":"Workouts per week?","kind":"number",
        "order":40,"required":True})

    db.session.commit()
    print("Seeded Rev-7 minimal demo data.")
