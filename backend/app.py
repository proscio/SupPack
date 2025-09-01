import os, json, datetime as dt, secrets
from flask import Flask, jsonify, request, send_from_directory, redirect, Blueprint
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, login_required, logout_user, current_user, UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
from flask_cors import CORS
from datetime import datetime, timedelta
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


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONSUMER_DIR = os.path.abspath(os.path.join(BASE_DIR, '..', 'consumer_site'))
ADMIN_DIR = os.path.abspath(os.path.join(BASE_DIR, '..', 'admin_site'))

load_dotenv(os.path.join(BASE_DIR, '.env'))

app = Flask(__name__, static_url_path='/')
app.config['SECRET_KEY'] = os.getenv('FLASK_SECRET','dev-secret')
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL','sqlite:///app.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
CORS(app, resources={r"/api/*": {"origins": "*"}})

db = SQLAlchemy(app)

app.register_blueprint(quiz_bp)
with app.app_context():
    db.create_all()

login_manager = LoginManager(app)
login_manager.login_view = '/consumer/login.html'

# ---------- Random things ----------
def _iso(dtobj):
    return dtobj.replace(microsecond=0).isoformat() + "Z"

# ---------- Models ----------
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    verified = db.Column(db.Boolean, default=True)
    is_admin = db.Column(db.Boolean, default=False)

class Plan(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=dt.datetime.utcnow)
    inputs = db.Column(db.JSON)
    results = db.Column(db.JSON)

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    tier = db.Column(db.String(10))
    addons = db.Column(db.JSON)
    consult = db.Column(db.Boolean, default=False)
    shipping = db.Column(db.JSON)
    payment = db.Column(db.JSON)
    created_at = db.Column(db.DateTime, default=dt.datetime.utcnow)

class ConsultingBooking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    status = db.Column(db.String(20), default='pending')  # pending, booked, completed, canceled
    notes = db.Column(db.Text)
    start_at = db.Column(db.DateTime, nullable=True)      # scheduled start (UTC)
    video_url = db.Column(db.String(512), nullable=True)  # e.g., Zoom/Meet/Twilio/LiveKit link


@login_manager.user_loader
def load_user(user_id): return User.query.get(int(user_id))

# ---------- Static ----------
@app.route('/consumer/<path:path>')
def consumer_static(path):
    full = os.path.join(CONSUMER_DIR, path)
    if os.path.exists(full): return send_from_directory(CONSUMER_DIR, path)
    return send_from_directory(CONSUMER_DIR, 'home.html')

@app.route('/admin/<path:path>')
def admin_static(path):
    full = os.path.join(ADMIN_DIR, path)
    if os.path.exists(full): return send_from_directory(ADMIN_DIR, path)
    return send_from_directory(ADMIN_DIR, 'index.html')

@app.route('/')
def root_redirect(): return redirect('/consumer/home.html')

# ---------- Auth ----------
@app.post('/api/auth/register')
def register():
    data = request.get_json() or {}
    email = (data.get('email') or '').strip().lower()
    pw = data.get('password') or ''
    if not email or not pw: return jsonify({'message':'Email and password required'}), 400
    if User.query.filter_by(email=email).first(): return jsonify({'message':'Email already registered'}), 400
    u = User(email=email, password_hash=generate_password_hash(pw), verified=True)  # auto-verified for demo
    db.session.add(u); db.session.commit(); login_user(u)
    return jsonify({'message':'Registered'})

@app.post('/api/auth/login')
def login():
    data = request.get_json() or {}
    u = User.query.filter_by(email=(data.get('email') or '').lower().strip()).first()
    if not u or not check_password_hash(u.password_hash, data.get('password') or ''):
        return jsonify({'message':'Invalid credentials'}), 401
    login_user(u); return jsonify({'message':'Logged in'})

@app.post('/api/auth/logout')
@login_required
def logout(): logout_user(); return jsonify({'message':'Logged out'})

@app.get('/api/auth/status')
def auth_status():
    return jsonify({'authenticated': bool(current_user.is_authenticated), 'verified': bool(getattr(current_user,'verified',False))})

# ---------- Plan ----------
from quiz_logic import compute_plan

@app.post('/api/plan')
@login_required
def create_plan():
    inputs = request.get_json() or {}
    results = compute_plan(inputs, type('cfg',(object,),dict(base_factor=1.6,muscle_factor=2.0,fatloss_factor=1.8,endurance_factor=1.6))())
    p = Plan(user_id=current_user.id, inputs=inputs, results=results)
    db.session.add(p); db.session.commit()
    return jsonify(results)

# ---------- Consult ----------

@app.get('/api/consult/slots')
@login_required
def consult_slots():
    """Generate demo availability: next 14 days, 3 slots/day (local noon, 3pm, 7pm ET-ish).
       Adjust to your TZ or wire a real calendar later."""
    base = datetime.utcnow().replace(hour=17, minute=0, second=0, microsecond=0)  # ~1pm ET
    out = []
    for d in range(1, 15):
        day = base + timedelta(days=d)
        for h in (0, 3, 6):  # ~1pm, 4pm, 7pm ET equivalent offsets
            slot = day + timedelta(hours=h)
            out.append(_iso(slot))
    return jsonify(out)

@app.get('/api/consult/mine')
@login_required
def consult_mine():
    rows = ConsultingBooking.query.filter_by(user_id=current_user.id)\
        .order_by(ConsultingBooking.start_at.desc().nullslast()).all()
    return jsonify([{
        'id': r.id, 'status': r.status, 'notes': r.notes,
        'start_at': _iso(r.start_at) if r.start_at else None,
        'video_url': r.video_url
    } for r in rows])

@app.post('/api/consult/book')
@login_required
def consult_book():
    data = request.get_json() or {}
    start_at = data.get('start_at')
    notes = data.get('notes')
    try:
        when = datetime.fromisoformat(start_at.replace('Z','')) if start_at else None
    except Exception:
        return jsonify({'message':'Invalid start_at'}), 400
    row = ConsultingBooking(user_id=current_user.id, status='booked', start_at=when, notes=notes)
    db.session.add(row); db.session.commit()
    return jsonify({'message':'Booked', 'id': row.id})

@app.post('/api/consult/cancel')
@login_required
def consult_cancel():
    data = request.get_json() or {}
    bid = data.get('id')
    row = ConsultingBooking.query.filter_by(id=bid, user_id=current_user.id).first()
    if not row: return jsonify({'message':'Not found'}), 404
    row.status = 'canceled'
    db.session.commit()
    return jsonify({'message':'Canceled'})

# ---------- Store Tiers & Add-ons ----------
TIERS = {
    'basic': dict(name='Basic', packs_per_week=7, price_cents=49_00, pitch='Essential recovery support: Protein + 2 add‑ons, weekly packs.', perks=['7 weekly packs','Protein + two targeted add‑ons','Post‑workout focus']),
    'plus':  dict(name='Plus', packs_per_week=14, price_cents=89_00, pitch='Pre & Post support for gym‑goers: energy + recovery dialed in.', perks=['7 pre + 7 post packs','Performance + recovery','3 supplements per pack']),
    'pro':   dict(name='Pro', packs_per_week=28, price_cents=149_00, pitch='Full‑spectrum daily coverage split across morning/pre/post/evening.', perks=['28 packs per week','Coverage across your day','Best adherence & results'])
}
ADDONS = [
    dict(id='flavor', name='Flavor variety pack', price_cents=600),
    dict(id='probiotic_plus', name='Probiotic boost', price_cents=900),
    dict(id='vit_boost', name='Vitamin boost', price_cents=700),
]

@app.get('/api/store/tiers')
def store_tiers():
    return jsonify(dict(basic=TIERS['basic'], plus=TIERS['plus'], pro=TIERS['pro'], addons=ADDONS))

# ---------- Pack Preview (based on latest plan + selected tier) ----------
from datetime import datetime

def _latest_plan_for(user_id):
    return Plan.query.filter_by(user_id=user_id).order_by(Plan.created_at.desc()).first()

def _short_label(name):
    # Breezy labels for pack slips
    mapping = {
        'Whey protein': 'Whey',
        'Whey isolate (low lactose)': 'Whey Iso',
        'Plant protein powder': 'Plant Protein',
        'Creatine monohydrate': 'Creatine',
        'Pre‑workout (caffeinated)': 'Pre (caf)',
        'Pre‑workout (stimulant‑free)': 'Pre (stim‑free)',
        'Electrolytes': 'Electrolytes',
        'Probiotic': 'Probiotic',
        'Multivitamin/mineral': 'Multivitamin',
        'Omega‑3 (EPA+DHA)': 'Omega‑3',
        'Vitamin D3': 'Vit D3',
        'Magnesium': 'Magnesium',
        'Protein powder (optional)': 'Protein (opt)'
    }
    return mapping.get(name, name)

def _goal_addons(goals):
    # Targeted add‑ons by goal (very simple rules for demo)
    g = set(goals or [])
    add = []
    if 'muscle' in g: add += ['Creatine monohydrate']
    if 'fatloss' in g or 'endurance' in g: add += ['Electrolytes']
    if 'focus' in g: add += ['Pre‑workout (caffeinated)']
    if 'wellness' in g: add += ['Probiotic']
    # dedupe preserve order
    seen = set(); out = []
    for x in add:
        if x not in seen: out.append(x); seen.add(x)
    return out[:3] or ['Multivitamin/mineral']

def _protein_name_from_results(res):
    # Respect vegan/vegetarian/dairy‑free choice reflected in plan recommendations
    names = [r['name'] for r in (res.get('recommendations') or [])]
    for n in ['Plant protein powder', 'Whey isolate (low lactose)', 'Whey protein', 'Protein powder (optional)']:
        if n in names: return n
    return 'Protein powder (optional)'

def build_preview(plan_results, tier_key='plus'):
    """
    Returns: { tier, packs_per_week, days: [{day:'Mon', packs:[{time:'Pre', items:[{label,dose},...]}, ...]}] }
    """
    schedule = plan_results.get('schedule') or {}
    goals = (plan_results.get('summary') or {}).get('goals') or []
    packs = {'basic':7, 'plus':14, 'pro':28}.get(tier_key, 14)
    protein_name = _protein_name_from_results(plan_results)
    goal_adds = _goal_addons(goals)

    # Choose pack templates by tier
    if tier_key == 'basic':
        # 7 x Post only: Protein + two targeted add‑ons
        tpl = [{'time':'Post', 'items':[protein_name] + goal_adds[:2]}]
    elif tier_key == 'plus':
        # 14 total: 7 Pre (Creatine + Pre + optional Electrolytes), 7 Post (Protein + Magnesium or Omega‑3)
        tpl = [
            {'time':'Pre',  'items':['Creatine monohydrate', 'Pre‑workout (caffeinated)' if 'focus' in goals else 'Pre‑workout (stimulant‑free)', 'Electrolytes']},
            {'time':'Post', 'items':[protein_name, 'Magnesium', 'Omega‑3 (EPA+DHA)']},
        ]
    else:
        # pro: 28 total across Morning / Pre / Post / Evening with broader coverage
        tpl = [
            {'time':'Morning', 'items':['Multivitamin/mineral', 'Probiotic', 'Vitamin D3']},
            {'time':'Pre',     'items':['Creatine monohydrate', 'Pre‑workout (caffeinated)' if 'focus' in goals else 'Pre‑workout (stimulant‑free)', 'Electrolytes']},
            {'time':'Post',    'items':[protein_name, 'Magnesium', 'Omega‑3 (EPA+DHA)']},
            {'time':'Evening', 'items':['Magnesium', 'Omega‑3 (EPA+DHA)', 'Probiotic']},
        ]

    # Build a 7‑day schedule rotating the template
    days = ['Mon','Tue','Wed','Thu','Fri','Sat','Sun']
    out_days = []
    ti = 0
    for i, day in enumerate(days):
        day_packs = []
        slots = {'basic':1, 'plus':2, 'pro':4}.get(tier_key, 2)
        for _ in range(slots):
            t = tpl[ti % len(tpl)]
            day_packs.append({
                'time': t['time'],
                'items': [{'label': _short_label(n)} for n in t['items']]
            })
            ti += 1
        out_days.append({'day': day, 'packs': day_packs})

    return {
        'tier': tier_key,
        'packs_per_week': packs,
        'days': out_days
    }

@app.get('/api/packs/preview')
@login_required
def packs_preview():
    tier = (request.args.get('tier') or 'plus').lower()
    plan = _latest_plan_for(current_user.id)
    if not plan:
        # Fallback: pretend a default plan if user skipped results (demo‑friendly)
        fake = {'summary': {'goals':['muscle','wellness']},
                'recommendations': [{'name':'Whey protein'}, {'name':'Creatine monohydrate'}],
                'schedule': {}}
        preview = build_preview(fake, tier)
    else:
        preview = build_preview(plan.results or {}, tier)
    return jsonify(preview)

# ---------- Checkout Placeholders ----------
@app.post('/api/checkout/create-session')
@login_required
def create_checkout():
    data = request.get_json() or {}
    tier = data.get('tier','plus')
    addons = data.get('addons',[])
    consult = bool(data.get('consult'))
    shipping = data.get('shipping') or {}

    # Save a simulated order
    o = Order(user_id=current_user.id, tier=tier, addons=addons, consult=consult, shipping=shipping, payment={'provider':'stripe','status':'created'})
    db.session.add(o); db.session.commit()

    secret = os.getenv('STRIPE_SECRET_KEY','').strip()
    price_env = dict(basic='STRIPE_PRICE_BASIC', plus='STRIPE_PRICE_PLUS', pro='STRIPE_PRICE_PRO')
    price_id = os.getenv(price_env[tier],'').strip()

    success_url = f"{request.host_url.rstrip('/')}/consumer/thankyou.html"
    cancel_url  = f"{request.host_url.rstrip('/')}/consumer/store.html?tier={tier}&canceled=1"

    if secret and price_id:
        try:
            import stripe
            stripe.api_key = secret
            session = stripe.checkout.Session.create(
                mode='subscription',
                line_items=[{'price': price_id, 'quantity': 1}],
                success_url=success_url, cancel_url=cancel_url,
                client_reference_id=str(current_user.id),
                metadata={'tier': tier, 'addons': json.dumps(addons), 'consult': str(consult)}
            )
            return jsonify({'url': session.url})
        except Exception as e:
            print('[STRIPE ERROR]', e)

    # Fallback simulation
    return jsonify({'url': success_url})

@app.post('/api/checkout/paypal/create-order')
@login_required
def paypal_create_order():
    data = request.get_json() or {}
    tier = data.get('tier','plus')
    addons = data.get('addons',[])
    consult = bool(data.get('consult'))
    shipping = data.get('shipping') or {}

    o = Order(user_id=current_user.id, tier=tier, addons=addons, consult=consult, shipping=shipping, payment={'provider':'paypal','status':'created'})
    db.session.add(o); db.session.commit()

    # Placeholder approval URL (would be PayPal approval url in real integration)
    approval_url = f"{request.host_url.rstrip('/')}/consumer/thankyou.html?paypal=1"
    return jsonify({'approval_url': approval_url})

# ---------- Admin API (read-only for MVP) ----------
def admin_required(fn):
    from functools import wraps
    @wraps(fn)
    def wrap(*a, **k):
        if not current_user.is_authenticated or not current_user.is_admin:
            return jsonify({'message':'Admin only'}), 401
        return fn(*a, **k)
    return wrap

@app.get('/api/admin/users')
@admin_required
def admin_users():
    users = User.query.order_by(User.id.asc()).all()
    return jsonify([{'id':u.id,'email':u.email,'verified':u.verified,'is_admin':u.is_admin} for u in users])

@app.get('/api/admin/orders')
@admin_required
def admin_orders():
    rows = Order.query.order_by(Order.created_at.desc()).all()
    return jsonify([{'id':o.id,'user_id':o.user_id,'tier':o.tier,'addons':o.addons,'consult':o.consult,'shipping':o.shipping,'payment':o.payment,'created_at':o.created_at.isoformat()} for o in rows])

@app.get('/api/admin/consult')
@admin_required
def admin_consult():
    rows = ConsultingBooking.query.order_by(ConsultingBooking.id.desc()).all()
    return jsonify([{'id':c.id,'user_id':c.user_id,'status':c.status,'notes':c.notes} for c in rows])

@app.post('/api/admin/users/create')
@admin_required
def admin_users_create():
    data = request.get_json() or {}
    email = (data.get('email') or '').strip().lower()
    pw = data.get('password') or ''
    is_admin = bool(data.get('is_admin'))
    if not email or not pw:
        return jsonify({'message':'Email and password required'}), 400
    if User.query.filter_by(email=email).first():
        return jsonify({'message':'Email already exists'}), 400
    u = User(email=email, password_hash=generate_password_hash(pw), verified=True, is_admin=is_admin)
    db.session.add(u); db.session.commit()
    return jsonify({'message':'Created', 'id': u.id})

@app.post('/api/admin/users/reset-password')
@admin_required
def admin_users_reset():
    data = request.get_json() or {}
    uid = data.get('user_id'); new_pw = data.get('new_password') or ''
    u = User.query.get(uid)
    if not u: return jsonify({'message':'User not found'}), 404
    if not new_pw: return jsonify({'message':'New password required'}), 400
    u.password_hash = generate_password_hash(new_pw)
    db.session.commit()
    return jsonify({'message':'Password updated'})

@app.post('/api/admin/consult/update')
@admin_required
def admin_consult_update():
    data = request.get_json() or {}
    cid = data.get('id')
    row = ConsultingBooking.query.get(cid)
    if not row: return jsonify({'message':'Not found'}), 404
    if 'status' in data: row.status = data['status']
    if 'video_url' in data: row.video_url = data['video_url']
    if 'notes' in data: row.notes = data['notes']
    if 'start_at' in data and data['start_at']:
        try:
            row.start_at = datetime.fromisoformat(data['start_at'].replace('Z',''))
        except Exception:
            return jsonify({'message':'Invalid start_at'}), 400
    db.session.commit()
    return jsonify({'message':'Updated'})

# ---------- CLI ----------
@app.cli.command('init-db')
def init_db():
    db.create_all()
    # default admin
    email=os.getenv('ADMIN_EMAIL','admin@suppack.local'); pwd=os.getenv('ADMIN_PASSWORD','admin123')
    from werkzeug.security import generate_password_hash
    if not User.query.filter_by(email=email).first():
        u=User(email=email,password_hash=generate_password_hash(pwd),verified=True,is_admin=True)
        db.session.add(u)
    db.session.commit()
    print('DB ready. Admin:', email)

if __name__=='__main__':
    with app.app_context(): db.create_all()
    app.run(host='0.0.0.0', port=5000, debug=False)
