# SupPack — MVP v6 (v6r1 with bubble step indicators)
Run locally:
  cd backend
  python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
  pip install -r requirements.txt
  cp .env.example .env
  flask --app app.py init-db
  python app.py   # http://127.0.0.1:5000/consumer/home.html
