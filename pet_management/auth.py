import hashlib
import hmac
import secrets
from functools import wraps

from flask import Blueprint, abort, current_app, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

from .db import get_db

bp = Blueprint("auth", __name__)


def session_stamp(user):
    key = current_app.secret_key
    if isinstance(key, str):
        key = key.encode()
    epoch_path = current_app.config["SESSION_EPOCH"]
    try:
        epoch = epoch_path.read_bytes()
    except FileNotFoundError:
        epoch = b""
    payload = epoch + b":" + user["password_hash"].encode()
    return hmac.new(key, payload, hashlib.sha256).hexdigest()


def current_user():
    if "user_id" not in session:
        return None
    user = get_db().execute("SELECT * FROM Users WHERE id=? AND is_active=1", (session["user_id"],)).fetchone()
    if user and hmac.compare_digest(session.get("stamp", ""), session_stamp(user)):
        return user
    return None


def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(32)
    return session["csrf"]


def init_app(app):
    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.before_request
    def protect():
        g.user = None
        if request.endpoint == "static":
            return
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            received = request.form.get("csrf", "").encode()
            expected = session.get("csrf", "").encode()
            if not expected or not hmac.compare_digest(expected, received):
                abort(400, "Форма устарела. Откройте страницу заново и повторите действие.")
        g.user = current_user()
        if not g.user and "user_id" in session:
            session.clear()


def require(*roles):
    def decorate(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if g.user is None:
                return redirect(url_for("auth.login"))
            if roles and g.user["role"] not in roles:
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorate


@bp.route("/login", methods=("GET", "POST"))
def login():
    if g.user:
        return redirect(url_for("index"))
    if request.method == "POST":
        from .errors import record
        login_name = request.form.get("login", "").strip()
        password = request.form.get("password", "")
        user = get_db().execute("SELECT * FROM Users WHERE login=?", (login_name,)).fetchone()
        if user and user["is_active"] and check_password_hash(user["password_hash"], password):
            session.clear()
            session.update(user_id=user["id"], stamp=session_stamp(user))
            flash("Вы вошли в систему.", "success")
            return redirect(url_for("index"), code=303)
        record("auth", "Неудачная попытка входа.")
        return render_template("login.html", error="Неверный логин или пароль либо учётная запись заблокирована."), 401
    return render_template("login.html")


@bp.post("/logout")
@require()
def logout():
    session.clear()
    flash("Вы вышли из системы.", "success")
    return redirect(url_for("auth.login"), code=303)
