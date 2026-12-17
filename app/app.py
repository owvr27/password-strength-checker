"""Password Strength Checker service with Admin/User roles.

Evaluates a password's strength and returns a score, level and feedback.
The password itself is NEVER stored - only anonymised aggregate counters are
kept in the data store.
"""
import os
import re
import logging
import time
import secrets
from datetime import datetime, timedelta, timezone

from flask import Flask, request, jsonify, render_template, g
import psycopg
from psycopg_pool import ConnectionPool
import jwt
import bcrypt

# Never log request bodies (they may contain passwords).
logging.getLogger("werkzeug").setLevel(logging.WARNING)

app = Flask(__name__)

# Config
DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "localhost"),
    "port": int(os.environ.get("DB_PORT", "5432")),
    "dbname": os.environ.get("DB_NAME", "pwchecker"),
    "user": os.environ.get("DB_USER", "pwchecker"),
    "password": os.environ.get("DB_PASSWORD", "pwchecker"),
}

JWT_SECRET = os.environ.get("JWT_SECRET", secrets.token_urlsafe(32))
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
REFRESH_TOKEN_EXPIRE_DAYS = 7

POOL = None


def get_pool():
    global POOL
    if POOL is None:
        conninfo = (
            f"host={DB_CONFIG['host']} "
            f"port={DB_CONFIG['port']} "
            f"dbname={DB_CONFIG['dbname']} "
            f"user={DB_CONFIG['user']} "
            f"password={DB_CONFIG['password']}"
        )
        POOL = ConnectionPool(
            conninfo,
            min_size=1,
            max_size=10,
            open=True,
            timeout=10,
            max_waiting=100,
            max_idle=300,
            max_lifetime=3600,
        )
    return POOL


def init_db():
    """Create tables if they do not exist."""
    pool = get_pool()
    with pool.connection() as conn:
        with conn.cursor() as cur:
            # Users table
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id SERIAL PRIMARY KEY,
                    username TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL DEFAULT 'user',
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                    last_login TIMESTAMPTZ
                );
                """
            )
            # Create default admin if not exists
            cur.execute(
                """
                INSERT INTO users (username, password_hash, role)
                VALUES (%s, %s, 'admin')
                ON CONFLICT (username) DO NOTHING;
                """,
                ("admin", bcrypt.hashpw(b"admin123", bcrypt.gensalt()).decode()),
            )

            # Common passwords table
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS common_passwords (
                    password TEXT PRIMARY KEY
                );
                """
            )

            # Check stats table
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

            # User-specific check stats
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS user_check_stats (
                    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
                    level TEXT NOT NULL,
                    count INTEGER NOT NULL DEFAULT 0,
                    PRIMARY KEY (user_id, level)
                );
                """
            )
        conn.commit()


def wait_for_db(max_retries=30, delay=2):
    """Wait for database to be ready."""
    for attempt in range(max_retries):
        try:
            pool = get_pool()
            with pool.connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT 1;")
            app.logger.info("Database connection established")
            return True
        except Exception as e:
            app.logger.warning("DB not ready (attempt %d/%d): %s", attempt + 1, max_retries, e)
            time.sleep(delay)
    return False


# JWT helpers
def create_access_token(user_id, username, role):
    payload = {
        "sub": str(user_id),
        "username": username,
        "role": role,
        "type": "access",
        "exp": datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def create_refresh_token(user_id):
    payload = {
        "sub": str(user_id),
        "type": "refresh",
        "exp": datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS),
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_token(token):
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


def get_current_user():
    """Extract user from Authorization header."""
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        return None
    token = auth_header[7:]
    payload = decode_token(token)
    if not payload or payload.get("type") != "access":
        return None
    return payload


def require_auth(f):
    """Decorator to require authentication."""
    from functools import wraps

    @wraps(f)
    def decorated(*args, **kwargs):
        user = get_current_user()
        if not user:
            return jsonify({"error": "Authentication required"}), 401
        g.current_user = user
        return f(*args, **kwargs)

    return decorated


def require_admin(f):
    """Decorator to require admin role."""
    from functools import wraps

    @wraps(f)
    def decorated(*args, **kwargs):
        user = get_current_user()
        if not user:
            return jsonify({"error": "Authentication required"}), 401
        if user.get("role") != "admin":
            return jsonify({"error": "Admin access required"}), 403
        g.current_user = user
        return f(*args, **kwargs)

    return decorated


SEQUENTIAL_PATTERNS = (
    "012", "123", "234", "345", "456", "567", "678", "789", "890",
    "abc", "bcd", "cde", "def", "efg", "fgh", "ghi", "hij", "ijk",
    "jkl", "klm", "lmn", "mno", "nop", "opq", "pqr", "qrs", "rst",
    "stu", "tuv", "uvw", "vwx", "wxy", "xyz",
)

SPECIAL_RE = re.compile(r"[!@#$%^&*()_+\-=\[\]{};:'\",.<>?/\\|`~]")


def is_common(password):
    pool = get_pool()
    try:
        with pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT 1 FROM common_passwords WHERE password = %s LIMIT 1;",
                    (password.lower(),),
                )
                return cur.fetchone() is not None
    except Exception:
        return False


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


def record_stat(level, user_id=None):
    if level not in ("weak", "medium", "strong"):
        return
    pool = get_pool()
    try:
        with pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE check_stats SET count = count + 1 WHERE level = %s;",
                    (level,),
                )
                if user_id:
                    cur.execute(
                        """
                        INSERT INTO user_check_stats (user_id, level, count)
                        VALUES (%s, %s, 1)
                        ON CONFLICT (user_id, level) DO UPDATE SET count = user_check_stats.count + 1;
                        """,
                        (user_id, level),
                    )
            conn.commit()
    except Exception:
        conn.rollback()


# Initialize DB on first request (once)
_db_initialized = False


@app.before_request
def ensure_db_initialized():
    global _db_initialized
    if not _db_initialized:
        try:
            init_db()
            _db_initialized = True
        except Exception as e:
            app.logger.error("DB init failed: %s", e)


# Public routes
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/check", methods=["POST"])
@require_auth
def api_check():
    data = request.get_json(silent=True) or {}
    password = data.get("password", "")
    if not isinstance(password, str):
        return jsonify({"error": "password must be a string"}), 400
    if len(password) > 128:
        return jsonify({"error": "password too long"}), 400

    result = evaluate(password)
    user_id = int(g.current_user["sub"])
    if data.get("record") is True and result["level"] in ("weak", "medium", "strong"):
        record_stat(result["level"], user_id)
    return jsonify(
        {
            "score": result["score"],
            "level": result["level"],
            "feedback": result["feedback"],
            "common": result["common"],
        }
    )


# Auth routes
@app.route("/api/auth/register", methods=["POST"])
def api_register():
    data = request.get_json(silent=True) or {}
    username = data.get("username", "").strip()
    password = data.get("password", "")

    if not username or not password:
        return jsonify({"error": "username and password required"}), 400
    if len(username) > 50:
        return jsonify({"error": "username too long"}), 400
    if len(password) < 8:
        return jsonify({"error": "password must be at least 8 characters"}), 400

    pool = get_pool()
    try:
        with pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT id FROM users WHERE username = %s;", (username,))
                if cur.fetchone():
                    return jsonify({"error": "username already exists"}), 409

                password_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
                cur.execute(
                    "INSERT INTO users (username, password_hash, role) VALUES (%s, %s, 'user') RETURNING id;",
                    (username, password_hash),
                )
                user_id = cur.fetchone()[0]
            conn.commit()
    except Exception:
        return jsonify({"error": "registration failed"}), 500

    access_token = create_access_token(user_id, username, "user")
    refresh_token = create_refresh_token(user_id)
    return jsonify(
        {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "user": {"id": user_id, "username": username, "role": "user"},
        }
    ), 201


@app.route("/api/auth/login", methods=["POST"])
def api_login():
    data = request.get_json(silent=True) or {}
    username = data.get("username", "").strip()
    password = data.get("password", "")

    if not username or not password:
        return jsonify({"error": "username and password required"}), 400

    pool = get_pool()
    try:
        with pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT id, password_hash, role FROM users WHERE username = %s;",
                    (username,),
                )
                row = cur.fetchone()
                if not row:
                    return jsonify({"error": "invalid credentials"}), 401

                user_id, password_hash, role = row
                if not bcrypt.checkpw(password.encode(), password_hash.encode()):
                    return jsonify({"error": "invalid credentials"}), 401

                cur.execute(
                    "UPDATE users SET last_login = NOW() WHERE id = %s;", (user_id,)
                )
            conn.commit()
    except Exception:
        return jsonify({"error": "login failed"}), 500

    access_token = create_access_token(user_id, username, role)
    refresh_token = create_refresh_token(user_id)
    return jsonify(
        {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "user": {"id": user_id, "username": username, "role": role},
        }
    )


@app.route("/api/auth/refresh", methods=["POST"])
def api_refresh():
    data = request.get_json(silent=True) or {}
    refresh_token = data.get("refresh_token", "")

    if not refresh_token:
        return jsonify({"error": "refresh_token required"}), 400

    payload = decode_token(refresh_token)
    if not payload or payload.get("type") != "refresh":
        return jsonify({"error": "invalid refresh token"}), 401

    user_id = int(payload["sub"])
    pool = get_pool()
    try:
        with pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT username, role FROM users WHERE id = %s;", (user_id,)
                )
                row = cur.fetchone()
                if not row:
                    return jsonify({"error": "user not found"}), 404
                username, role = row
    except Exception:
        return jsonify({"error": "token refresh failed"}), 500

    access_token = create_access_token(user_id, username, role)
    new_refresh_token = create_refresh_token(user_id)
    return jsonify(
        {
            "access_token": access_token,
            "refresh_token": new_refresh_token,
            "token_type": "bearer",
        }
    )


@app.route("/api/auth/me", methods=["GET"])
@require_auth
def api_me():
    user_id = int(g.current_user["sub"])
    pool = get_pool()
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT username, role, created_at, last_login FROM users WHERE id = %s;",
                (user_id,),
            )
            row = cur.fetchone()
    if not row:
        return jsonify({"error": "user not found"}), 404
    username, role, created_at, last_login = row
    return jsonify(
        {
            "id": user_id,
            "username": username,
            "role": role,
            "created_at": created_at.isoformat() if created_at else None,
            "last_login": last_login.isoformat() if last_login else None,
        }
    )


# User stats
@app.route("/api/user/stats", methods=["GET"])
@require_auth
def api_user_stats():
    user_id = int(g.current_user["sub"])
    pool = get_pool()
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT level, count FROM user_check_stats WHERE user_id = %s;", (user_id,)
            )
            rows = cur.fetchall()
    return jsonify({lvl: cnt for lvl, cnt in rows})


# Admin routes
@app.route("/api/admin/users", methods=["GET"])
@require_admin
def api_admin_list_users():
    pool = get_pool()
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, username, role, created_at, last_login FROM users ORDER BY created_at DESC;"
            )
            rows = cur.fetchall()
    return jsonify(
        [
            {
                "id": r[0],
                "username": r[1],
                "role": r[2],
                "created_at": r[3].isoformat() if r[3] else None,
                "last_login": r[4].isoformat() if r[4] else None,
            }
            for r in rows
        ]
    )


@app.route("/api/admin/users", methods=["POST"])
@require_admin
def api_admin_create_user():
    data = request.get_json(silent=True) or {}
    username = data.get("username", "").strip()
    password = data.get("password", "")
    role = data.get("role", "user")

    if not username or not password:
        return jsonify({"error": "username and password required"}), 400
    if role not in ("user", "admin"):
        return jsonify({"error": "invalid role"}), 400
    if len(username) > 50:
        return jsonify({"error": "username too long"}), 400
    if len(password) < 8:
        return jsonify({"error": "password must be at least 8 characters"}), 400

    pool = get_pool()
    try:
        with pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT id FROM users WHERE username = %s;", (username,))
                if cur.fetchone():
                    return jsonify({"error": "username already exists"}), 409

                password_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
                cur.execute(
                    "INSERT INTO users (username, password_hash, role) VALUES (%s, %s, %s) RETURNING id;",
                    (username, password_hash, role),
                )
                user_id = cur.fetchone()[0]
            conn.commit()
    except Exception:
        return jsonify({"error": "creation failed"}), 500

    return jsonify({"id": user_id, "username": username, "role": role}), 201


@app.route("/api/admin/users/<int:user_id>", methods=["DELETE"])
@require_admin
def api_admin_delete_user(user_id):
    # Prevent self-deletion
    if user_id == int(g.current_user["sub"]):
        return jsonify({"error": "cannot delete yourself"}), 400

    pool = get_pool()
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM users WHERE id = %s;", (user_id,))
            if cur.rowcount == 0:
                return jsonify({"error": "user not found"}), 404
        conn.commit()
    return jsonify({"message": "user deleted"})


@app.route("/api/admin/stats", methods=["GET"])
@require_admin
def api_admin_stats():
    pool = get_pool()
    with pool.connection() as conn:
        with conn.cursor() as cur:
            # Global stats
            cur.execute("SELECT level, count FROM check_stats;")
            global_stats = {lvl: cnt for lvl, cnt in cur.fetchall()}

            # Per-user stats
            cur.execute(
                """
                SELECT u.username, u.role, ucs.level, ucs.count
                FROM user_check_stats ucs
                JOIN users u ON u.id = ucs.user_id
                ORDER BY u.username, ucs.level;
                """
            )
            user_stats = {}
            for username, role, level, count in cur.fetchall():
                if username not in user_stats:
                    user_stats[username] = {"role": role, "stats": {}}
                user_stats[username]["stats"][level] = count

    return jsonify({"global": global_stats, "users": user_stats})


@app.route("/api/admin/common-passwords", methods=["GET"])
@require_admin
def api_admin_list_common():
    pool = get_pool()
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT password FROM common_passwords ORDER BY password;")
            rows = cur.fetchall()
    return jsonify([r[0] for r in rows])


@app.route("/api/admin/common-passwords", methods=["POST"])
@require_admin
def api_admin_add_common():
    data = request.get_json(silent=True) or {}
    passwords = data.get("passwords", [])
    if not isinstance(passwords, list):
        return jsonify({"error": "passwords must be a list"}), 400

    pool = get_pool()
    added = 0
    with pool.connection() as conn:
        with conn.cursor() as cur:
            for pw in passwords:
                if not isinstance(pw, str) or not pw:
                    continue
                try:
                    cur.execute(
                        "INSERT INTO common_passwords (password) VALUES (%s) ON CONFLICT DO NOTHING;",
                        (pw.lower(),),
                    )
                    if cur.rowcount > 0:
                        added += 1
                except Exception:
                    pass
        conn.commit()
    return jsonify({"added": added})


@app.route("/api/admin/common-passwords/<path:password>", methods=["DELETE"])
@require_admin
def api_admin_remove_common(password):
    pool = get_pool()
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM common_passwords WHERE password = %s;", (password.lower(),))
            if cur.rowcount == 0:
                return jsonify({"error": "not found"}), 404
        conn.commit()
    return jsonify({"message": "removed"})


# Health/Ready
@app.route("/health")
def health():
    return jsonify({"status": "ok"}), 200


@app.route("/ready")
def ready():
    try:
        pool = get_pool()
        with pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1;")
        return jsonify({"status": "ready"}), 200
    except Exception as e:
        return jsonify({"status": "not ready", "error": str(e)}), 503


if __name__ == "__main__":
    if wait_for_db():
        init_db()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")), debug=False)
else:
    # When imported (e.g. by gunicorn), wait for DB but defer init to first request
    # to avoid issues with multiple workers trying to init simultaneously.
    if wait_for_db():
        app.logger.info("Database ready, init deferred to first request")
    else:
        app.logger.error("Failed to connect to database after retries")