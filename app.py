from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from datetime import datetime

app = Flask(__name__)
# allow all origins (dev). For production set origins explicitly.
CORS(app)

# DB config (encoded password)

app.config["SQLALCHEMY_DATABASE_URI"] = (
    "mysql+pymysql://root:Vivek%4042143%2E@localhost/training_portal"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

# MODELS to create columns

class Register(db.Model):
    __tablename__ = "register"
    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), nullable=False)
    contact = db.Column(db.String(30))
    course = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class FreeCourse(db.Model):
    __tablename__ = "freecourse"
    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(100))
    last_name = db.Column(db.String(100))
    email = db.Column(db.String(150))
    contact = db.Column(db.String(30))
    course = db.Column(db.String(200))
    payment = db.Column(db.String(20), default="Free")  # kept as you requested
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Contact(db.Model):
    __tablename__ = "contact"
    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(100))
    last_name = db.Column(db.String(100))
    email = db.Column(db.String(150))
    contact = db.Column(db.String(30))
    message = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


# create tables (safe to call; it won't drop existing data)
with app.app_context():
    db.create_all()

# Helpers


def to_dict(row):
    """Convert SQLAlchemy row to dict with formatted datetime."""
    result = {}
    for col in row.__table__.columns:
        val = getattr(row, col.name)
        if isinstance(val, datetime):
            val = val.strftime("%Y-%m-%d %H:%M")
        result[col.name] = val
    return result


def filter_payload_for_model(model, payload: dict):
    """Return a new dict containing only keys that exist as columns on model."""
    allowed = {c.name for c in model.__table__.columns}
    return {k: v for k, v in payload.items() if k in allowed}


# Admin login

ADMIN_EMAIL = "admin@nuhvin.com"
ADMIN_PASSWORD = "123456"


@app.route("/api/login", methods=["POST"])
def admin_login():
    data = request.get_json(force=True, silent=True) or {}
    if data.get("email") == ADMIN_EMAIL and data.get("password") == ADMIN_PASSWORD:
        return jsonify({"success": True})
    return jsonify({"success": False}), 401


# Create record

MODEL_MAP = {
    "register": Register,
    "freecourse": FreeCourse,
    "contact": Contact,
}


@app.route("/api/<table>", methods=["POST"])
def create_record(table):
    model = MODEL_MAP.get(table)
    if not model:
        return jsonify({"success": False, "error": "Invalid table"}), 400

    data = request.get_json(force=True, silent=True) or {}

    # filter only allowed fields to avoid __init__ errors
    filtered = filter_payload_for_model(model, data)

    try:
        record = model(**filtered)
        db.session.add(record)
        db.session.commit()
        return jsonify({"success": True, "id": record.id})
    except Exception as e:
        db.session.rollback()
        # return error for debugging; hide details in production
        return jsonify({"success": False, "error": str(e)}), 400


# Get all records (ordered by created_at desc)


@app.route("/api/get/<table>", methods=["GET"])
def get_records(table):
    model = MODEL_MAP.get(table)
    if not model:
        return jsonify({"error": "Invalid table"}), 400

    try:
        rows = model.query.order_by(model.created_at.desc()).all()
        return jsonify([to_dict(r) for r in rows])
    except Exception as e:
        return jsonify({"error": str(e)}), 500



# Edit record (PUT)


@app.route("/api/edit/<table>/<int:rec_id>", methods=["PUT"])
def edit_record(table, rec_id):
    model = MODEL_MAP.get(table)
    if not model:
        return jsonify({"success": False, "error": "Invalid table"}), 400

    data = request.get_json(force=True, silent=True) or {}
    filtered = filter_payload_for_model(model, data)

    row = model.query.get(rec_id)
    if not row:
        return jsonify({"success": False, "error": "Not found"}), 404

    try:
        for k, v in filtered.items():
            setattr(row, k, v)
        db.session.commit()
        return jsonify({"success": True})
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 400



# Delete record (DELETE)

@app.route("/api/delete/<table>/<int:rec_id>", methods=["DELETE"])
def delete_record(table, rec_id):
    model = MODEL_MAP.get(table)
    if not model:
        return jsonify({"success": False, "error": "Invalid table"}), 400

    row = model.query.get(rec_id)
    if not row:
        return jsonify({"success": False, "error": "Not found"}), 404

    try:
        db.session.delete(row)
        db.session.commit()
        return jsonify({"success": True})
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 400



# Run 

if __name__ == "__main__":
    app.run(debug=True)
