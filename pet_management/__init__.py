import os
import secrets
import tempfile
from pathlib import Path

from flask import Flask, redirect, request, url_for

from . import db

VERSION = "1.0.0"


def private_token(path):
    try:
        return path.read_text(encoding="ascii").strip()
    except FileNotFoundError:
        descriptor, name = tempfile.mkstemp(dir=path.parent)
        stage = Path(name)
        try:
            with os.fdopen(descriptor, "w", encoding="ascii") as file:
                file.write(secrets.token_hex(32))
            try:
                os.link(stage, path)
            except FileExistsError:
                pass
            return path.read_text(encoding="ascii").strip()
        finally:
            stage.unlink(missing_ok=True)


def create_app(config=None):
    location = os.environ.get("PETS_INSTANCE")
    app = Flask(__name__, instance_path=str(Path(location).resolve()) if location else None)
    instance = Path(app.instance_path)
    app.config.from_mapping(
        DATABASE=instance / "pets.sqlite3",
        BACKUP_DIR=instance / "backups",
        SCHEMA=Path(__file__).resolve().parents[1] / "database" / "schema.sql",
        SESSION_EPOCH=instance / "session_epoch",
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("PETS_HTTPS") == "1",
        MAX_CONTENT_LENGTH=1024 * 1024,
    )
    if config:
        app.config.update(config)
    Path(app.config["DATABASE"]).parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    app.config["SECRET_KEY"] = app.config["SECRET_KEY"] or private_token(instance / "secret_key")

    app.teardown_appcontext(db.close_db)
    app.cli.add_command(db.init_db)
    app.cli.add_command(db.check_db)

    @app.after_request
    def response_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'"
        )
        if request.endpoint != "static":
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/")
    def index():
        return redirect(url_for("pets.list_pets"))

    from . import auth, errors, pets, users, dictionaries, events, maintenance, demo
    for module in (auth, pets, users, dictionaries, events, maintenance):
        app.register_blueprint(module.bp)
    auth.init_app(app)
    errors.init_app(app)
    app.cli.add_command(maintenance.restore_command)
    app.cli.add_command(demo.seed_demo)
    app.cli.add_command(users.create_admin)

    @app.context_processor
    def context():
        return {"version": VERSION, "roles": users.ROLES, "sexes": pets.SEXES,
                "event_types": events.TYPES}

    return app
