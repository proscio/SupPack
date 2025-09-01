from flask import Flask, jsonify
from flask_cors import CORS
from .config import Config
from .models import db
from .routes_quiz import quiz_bp

app = Flask(__name__)
app.config.from_object(Config)
CORS(app, resources={r"/api/*": {"origins": Config.CORS_ORIGINS}})

db.init_app(app)
with app.app_context():
    db.create_all()

app.register_blueprint(quiz_bp)

@app.get("/health")
def health():
    return jsonify({"ok": True})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
