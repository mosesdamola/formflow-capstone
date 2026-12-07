import os
import time
import psycopg2
from flask import Flask, jsonify, request

app = Flask(__name__)

# Everything configurable comes from environment variables (nothing hardcoded)
DB_HOST = os.environ.get("DB_HOST", "db")
DB_NAME = os.environ["DB_NAME"]
DB_USER = os.environ["DB_USER"]
DB_PASSWORD = os.environ["DB_PASSWORD"]

# Baked into the image at build time (the git commit SHA)
APP_VERSION = os.environ.get("APP_VERSION", "unknown")


def get_conn():
    return psycopg2.connect(
        host=DB_HOST, dbname=DB_NAME, user=DB_USER, password=DB_PASSWORD
    )


def init_db():
    # The DB container may take a few seconds to be ready, so retry
    for _ in range(15):
        try:
            with get_conn() as conn, conn.cursor() as cur:
                cur.execute(
                    """CREATE TABLE IF NOT EXISTS submissions (
                        id SERIAL PRIMARY KEY,
                        name TEXT NOT NULL,
                        email TEXT NOT NULL,
                        message TEXT NOT NULL,
                        created_at TIMESTAMP DEFAULT NOW()
                    )"""
                )
            return
        except psycopg2.OperationalError:
            time.sleep(2)
    raise RuntimeError("Database never became reachable")


init_db()


@app.route("/api/version")
def version():
    return jsonify(version=APP_VERSION)


@app.route("/api/health")
def health():
    try:
        with get_conn() as conn, conn.cursor() as cur:
            cur.execute("SELECT 1")
        return jsonify(status="ok", version=APP_VERSION)
    except Exception as e:
        return jsonify(status="error", detail=str(e)), 500


@app.route("/api/submit", methods=["POST"])
def submit():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip()
    message = (data.get("message") or "").strip()
    if not (name and email and message):
        return jsonify(error="name, email and message are required"), 400
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(
            "INSERT INTO submissions (name, email, message) VALUES (%s, %s, %s)",
            (name, email, message),
        )
    return jsonify(status="saved"), 201


@app.route("/api/submissions")
def submissions():
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT id, name, email, message, created_at FROM submissions "
            "ORDER BY id DESC LIMIT 20"
        )
        rows = cur.fetchall()
    return jsonify(
        [
            dict(id=r[0], name=r[1], email=r[2], message=r[3], created_at=str(r[4]))
            for r in rows
        ]
    )
