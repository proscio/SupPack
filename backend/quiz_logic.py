def to_kg(w,u): return w*0.45359237 if u=='lb' else w
def _b(v):
    if isinstance(v,bool): return v
    return str(v).strip().lower() in ('1','true','yes','y')
def compute_plan(state,cfg):
    age=int(state.get('age') or 0);
    if age<16: raise ValueError('Age must be 16+')
    sex=state.get('sex') or 'unspecified'
    weight=float(state.get('weight') or 0.0); unit=state.get('unit') or 'lb'; kg=to_kg(weight,unit)
    days=int(state.get('days') or 0); time=state.get('time') or 'none'; water=int(state.get('water') or 0)
    training=state.get('trainingTypes') or []
    vegetarian=_b(state.get('vegetarian')); vegan=_b(state.get('vegan')); dairy_free=_b(state.get('dairyFree'))
    caffeine=_b(state.get('caffeineSensitive')); on_meds=_b(state.get('onMeds'))
    goals=state.get('goals') or ([] if not state.get('goal') else [state.get('goal')])
    protein_now=float(state.get('proteinNow') or 0.0)

    factor=getattr(cfg,'base_factor',1.6)
    if 'muscle' in goals: factor=max(factor, getattr(cfg,'muscle_factor',2.0))
    if 'fatloss' in goals: factor=max(factor, getattr(cfg,'fatloss_factor',1.8))
    if 'endurance' in goals: factor=max(factor, getattr(cfg,'endurance_factor',1.6))
    tset=set(training)
    if {'weightlifting','powerlifting'} & tset: factor=max(factor, getattr(cfg,'muscle_factor',2.0))
    if {'running','cycling','team_sport','crossfit'} & tset: factor=max(factor, 1.8)
    protein_g=min(2.2,factor)*kg
    scoop_g=25.0; powder_g=max(0.0, protein_g-(protein_now or 0.0)); import math; scoops=max(0.0, round(powder_g/scoop_g*2)/2)
    plant= vegan or (vegetarian and dairy_free)

    recs=[]
    if scoops>0:
        recs.append({'name':'Plant protein powder' if plant else ('Whey isolate (low lactose)' if dairy_free else 'Whey protein'),
                     'dose':f"{powder_g:.0f} g protein/day (~{scoops:.1f} scoops)",
                     'timing':'Split across meals; include 20–40 g within 2 hrs post‑workout.','notes':'One scoop ≈ 25 g protein.'})
        note=f"(≈ {scoops:.1f} scoops of {'plant' if plant else 'whey'} protein if food falls short)"
    else:
        recs.append({'name':'Protein powder (optional)','dose':'Use only if dietary protein falls short of target.','timing':'As needed.','notes':'Aim ~1.6–2.2 g/kg/day total.'}); note=''
    recs.append({'name':'Creatine monohydrate','dose':'3–5 g daily','timing':'Any time','notes':'Strength & lean mass'})
    if days>0 or 'focus' in goals or tset:
        if caffeine: recs.append({'name':'Pre‑workout (stimulant‑free)','dose':'L‑citrulline 6–8 g, beta‑alanine 3.2 g','timing':'30–45 min before training','notes':'No caffeine'})
        else: recs.append({'name':'Pre‑workout (caffeinated)','dose':'Caffeine 150–200 mg + L‑citrulline 6–8 g + beta‑alanine 3.2 g','timing':'30–45 min before training','notes':'Avoid late evening'})
    if 'endurance' in goals or {'running','cycling','team_sport','crossfit'} & tset or water<8:
        recs.append({'name':'Electrolytes','dose':'Na 500–1,000 mg during long/intense sessions','timing':'During training or hot days','notes':'Add K & Mg as needed'})
    recs+= [
        {'name':'Probiotic','dose':'≥10B CFU/day','timing':'Morning or with a light meal','notes':'Choose reputable brand'},
        {'name':'Multivitamin/mineral','dose':'As directed','timing':'With food','notes':'Bridges routine gaps'},
        {'name':'Omega‑3 (EPA+DHA)','dose':'1,000–2,000 mg/day','timing':'With meals','notes':'Use algae oil if vegan'},
        {'name':'Vitamin D3','dose':'1,000–2,000 IU/day','timing':'Morning with fat','notes':'Consider labs'},
        {'name':'Magnesium','dose':'200–400 mg','timing':'Evening','notes':'May aid sleep & relaxation'}
    ]
    schedule={'Morning':[],'Preworkout':[],'Postworkout':[],'Evening':[]}
    for r in recs:
        t=(r['timing'] or '').lower()
        if 'morning' in t: schedule['Morning'].append(r)
        elif 'before training' in t or 'pre‑workout' in t or 'preworkout' in t: schedule['Preworkout'].append(r)
        elif 'post' in t: schedule['Postworkout'].append(r)
        elif 'evening' in t or 'bed' in t: schedule['Evening'].append(r)
        else: schedule['Morning'].append(r)
    return {'summary':{'age':age,'sex':sex,'weight_lb':round(weight if unit=='lb' else weight*2.20462),'weight_kg':round(kg,1),'goals':goals,'days':days,'time':time,'water':water,'training_types':list(tset)},
            'protein_g':int(round(protein_g)),'protein_note':note,'recommendations':recs,'schedule':schedule,'advisories':(['Review stimulants with a clinician' if on_meds else ''] if on_meds else [])}
