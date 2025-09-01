from flask import Flask, jsonify
from flask_cors import CORS
from .config import Config
from .models import db
from .routes_admin import admin_bp

admin_app = Flask(__name__)
admin_app.config.from_object(Config)
CORS(admin_app, resources={r"/admin/*": {"origins": Config.CORS_ORIGINS}})

db.init_app(admin_app)
with admin_app.app_context():
    db.create_all()

admin_app.register_blueprint(admin_bp)

@admin_app.get("/admin/health")
def health():
    return jsonify({"ok": True, "role": "admin"})

if __name__ == "__main__":
    admin_app.run(host="0.0.0.0", port=5001, debug=False)
