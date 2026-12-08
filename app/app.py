"""Password Strength Checker service.

Evaluates a password's strength and returns a score, level and feedback.
The password itself is NEVER stored - only anonymised aggregate counters are
kept in the data store.
"""
import os
import re
import logging

from flask import Flask, request, jsonify, render_template
import psycopg

# Never log request bodies (they may contain passwords).
logging.getLogger("werkzeug").setLevel(logging.WARNING)

app = Flask(__name__)

DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "localhost"),
    "port": int(os.environ.get("DB_PORT", "5432")),
    "dbname": os.environ.get("DB_NAME", "pwchecker"),
    "user": os.environ.get("DB_USER", "pwchecker"),
    "password": os.environ.get("DB_PASSWORD", "pwchecker"),
}

def get_conn():
    return psycopg.connect(
        host=DB_CONFIG["host"],
        port=DB_CONFIG["port"],
        dbname=DB_CONFIG["dbname"],
        user=DB_CONFIG["user"],
        password=DB_CONFIG["password"],
    )


def release_conn(conn):
    if conn is not None:
        try:
            conn.close()
        except Exception:
            pass


def init_db():
    """Create tables if they do not exist."""
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS common_passwords (
                    password TEXT PRIMARY KEY
                );
                """
            )
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS check_stats (
                    level TEXT PRIMARY KEY,
                    count INTEGER NOT NULL DEFAULT 0
                );
                """
            )
            for lvl in ("weak", "medium", "strong"):
                cur.execute(
                    "INSERT INTO check_stats (level, count) VALUES (%s, 0) "
                    "ON CONFLICT (level) DO NOTHING;",
                    (lvl,),
                )
        conn.commit()
    finally:
        release_conn(conn)


SEQUENTIAL_PATTERNS = (
    "012", "123", "234", "345", "456", "567", "678", "789", "890",
    "abc", "bcd", "cde", "def", "efg", "fgh", "ghi", "hij", "ijk",
    "jkl", "klm", "lmn", "mno", "nop", "opq", "pqr", "qrs", "rst",
    "stu", "tuv", "uvw", "vwx", "wxy", "xyz",
)

SPECIAL_RE = re.compile(r"[!@#$%^&*()_+\-=\[\]{};:'\",.<>?/\\|`~]")


def is_common(password):
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT 1 FROM common_passwords WHERE password = %s LIMIT 1;",
                (password.lower(),),
            )
            return cur.fetchone() is not None
    except Exception:
        return False
    finally:
        release_conn(conn)


def evaluate(password):
    if not password:
        return {"score": 0, "level": "none", "feedback": ["Enter a password to check."]}

    score = 0
    feedback = []

    length = len(password)
    if length < 8:
        feedback.append("Use at least 8 characters (12+ is better).")
    else:
        score += 25
    if length >= 12:
        score += 15
    if length >= 16:
        score += 10

    if re.search(r"[a-z]", password):
        score += 10
    else:
        feedback.append("Add lowercase letters.")
    if re.search(r"[A-Z]", password):
        score += 10
    else:
        feedback.append("Add uppercase letters.")
    if re.search(r"\d", password):
        score += 10
    else:
        feedback.append("Add numbers.")
    if SPECIAL_RE.search(password):
        score += 15
    else:
        feedback.append("Add special characters (e.g. !@#$%).")

    if re.search(r"(.)\1{2,}", password):
        score -= 10
        feedback.append("Avoid repeated characters (e.g. 'aaa').")
    low = password.lower()
    if any(p in low for p in SEQUENTIAL_PATTERNS):
        score -= 10
        feedback.append("Avoid sequential characters (e.g. '123', 'abc').")

    common = is_common(password)
    if common:
        score = min(score, 20)
        feedback.insert(0, "This is a very common password - avoid it.")

    score = max(0, min(100, score))

    if score < 40:
        level = "weak"
    elif score < 70:
        level = "medium"
    else:
        level = "strong"

    if not feedback:
        feedback.append("Strong password - good job!")

    return {"score": score, "level": level, "feedback": feedback, "common": common}


def record_stat(level):
    if level not in ("weak", "medium", "strong"):
        return
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE check_stats SET count = count + 1 WHERE level = %s;",
                (level,),
            )
        conn.commit()
    except Exception:
        conn.rollback()
    finally:
        release_conn(conn)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/check", methods=["POST"])
def api_check():
    data = request.get_json(silent=True) or {}
    password = data.get("password", "")
    if not isinstance(password, str):
        return jsonify({"error": "password must be a string"}), 400
    # Hard cap to avoid abuse; password is never stored.
    if len(password) > 128:
        return jsonify({"error": "password too long"}), 400

    result = evaluate(password)
    # Only record the aggregate counter when the user explicitly submits
    # (Enter button). Typing/preview never records anything.
    if data.get("record") is True and result["level"] in ("weak", "medium", "strong"):
        record_stat(result["level"])
    # Do not echo the password back.
    return jsonify(
        {
            "score": result["score"],
            "level": result["level"],
            "feedback": result["feedback"],
            "common": result["common"],
        }
    )


@app.route("/api/stats")
def api_stats():
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT level, count FROM check_stats;")
            rows = cur.fetchall()
        return jsonify({lvl: cnt for lvl, cnt in rows})
    finally:
        release_conn(conn)


@app.route("/health")
def health():
    return jsonify({"status": "ok"}), 200


@app.route("/ready")
def ready():
    try:
        conn = get_conn()
        release_conn(conn)
        return jsonify({"status": "ready"}), 200
    except Exception as e:
        return jsonify({"status": "not ready", "error": str(e)}), 503


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")), debug=False)
else:
    # When imported (e.g. by gunicorn), initialise DB on first import.
    try:
        init_db()
    except Exception as e:
        app.logger.warning("DB init deferred: %s", e)
