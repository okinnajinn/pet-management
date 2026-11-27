import sqlite3

import click
from flask.cli import with_appcontext
from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for
from werkzeug.security import generate_password_hash

from .auth import require
from .db import get_db, transaction
from .errors import failure
from .validation import ValidationError, contacts, option, value

bp = Blueprint("users", __name__)
ROLES = {"admin": "Администратор", "owner": "Владелец", "vet": "Ветеринар"}


def add_user(db, login, password, role, full_name, phone=None, email=None, active=1):
    return db.execute(
        "INSERT INTO Users(login,password_hash,role,full_name,phone,email,is_active) VALUES(?,?,?,?,?,?,?)",
        (login, generate_password_hash(password), role, full_name, phone, email, active),
    ).lastrowid


def obtain(user_id):
    user = get_db().execute("SELECT * FROM Users WHERE id=?", (user_id,)).fetchone()
    if user is None:
        abort(404)
    return user


@bp.get("/admin/users")
@require("admin")
def list_users():
    rows = get_db().execute("SELECT * FROM Users ORDER BY id").fetchall()
    return render_template("users.html", users=rows)


@bp.route("/admin/users/new", methods=("GET", "POST"), defaults={"user_id": None})
@bp.route("/admin/users/<int:user_id>/edit", methods=("GET", "POST"))
@require("admin")
def edit_user(user_id):
    user = obtain(user_id) if user_id is not None else None
    if request.method == "POST":
        form = request.form
        login = value(form, "login", "Логин")
        full_name = value(form, "full_name", "ФИО")
        role = option(form, "role", ROLES, "Роль")
        phone, email = contacts(form)
        active = int(option(form, "is_active", ("0", "1"), "Статус"))
        password = form.get("password", "")
        if not user and not password.strip():
            raise ValidationError("Укажите пароль для новой учётной записи.")
        if password and not password.strip():
            raise ValidationError("Пароль не может состоять только из пробелов.")
        with transaction() as db:
            if user:
                user = obtain(user_id)
                other_admin = db.execute(
                    "SELECT id FROM Users WHERE role='admin' AND is_active=1 AND id<>?", (user_id,)
                ).fetchone()
                if user["role"] == "admin" and user["is_active"] and not other_admin and (not active or role != "admin"):
                    raise ValidationError("В системе должен остаться активный администратор.")
                db.execute(
                    "UPDATE Users SET login=?,full_name=?,role=?,phone=?,email=?,is_active=? WHERE id=?",
                    (login, full_name, role, phone, email, active, user_id),
                )
                if password:
                    db.execute("UPDATE Users SET password_hash=? WHERE id=?", (generate_password_hash(password), user_id))
            else:
                add_user(db, login, password, role, full_name, phone, email, active)
        flash("Учётная запись сохранена.", "success")
        return redirect(url_for("users.list_users"), code=303)
    return render_template("user_form.html", account=user)


@bp.route("/profile", methods=("GET", "POST"))
@require("owner")
def profile():
    if request.method == "POST":
        phone, email = contacts(request.form)
        with transaction() as db:
            db.execute("UPDATE Users SET phone=?,email=? WHERE id=?", (phone, email, g.user["id"]))
        flash("Контакты сохранены.", "success")
        return redirect(url_for("users.profile"), code=303)
    return render_template("profile.html")


@click.command("create-admin")
@click.option("--login", prompt="Логин")
@click.option("--name", prompt="ФИО")
@click.password_option(prompt="Пароль", confirmation_prompt="Повторите пароль")
@with_appcontext
def create_admin(login, name, password):
    """Создать администратора из локальной консоли."""
    if not all(field.strip() for field in (login, name, password)):
        raise click.ClickException("Укажите логин, ФИО и пароль.")
    try:
        with transaction() as db:
            add_user(db, login.strip(), password, "admin", name.strip())
    except sqlite3.IntegrityError as exc:
        raise click.ClickException(failure(exc)) from exc
    except sqlite3.Error as exc:
        raise click.ClickException("Сначала создайте базу командой init-db.") from exc
    click.echo("Администратор создан.")
