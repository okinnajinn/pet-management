import os
import sqlite3
import tempfile
import unicodedata
from contextlib import closing, contextmanager
from pathlib import Path

import click
from flask.cli import with_appcontext
from flask import current_app, g


def search_key(value):
    return unicodedata.normalize("NFC", value).casefold()


def connect(path, *, mode=None):
    target = Path(path).resolve().as_uri() + f"?mode={mode}" if mode else path
    db = sqlite3.connect(target, uri=mode is not None, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    db.create_function("search_key", 1, search_key, deterministic=True)
    return db


def get_db():
    if "db" not in g:
        g.db = connect(current_app.config["DATABASE"], mode="rw")
    return g.db


def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


@contextmanager
def transaction():
    db = get_db()
    db.execute("BEGIN IMMEDIATE")
    try:
        if g.get("user") is not None:
            from flask import abort
            from .auth import current_user
            active = current_user()
            if active is None or active["role"] != g.user["role"]:
                abort(403)
        yield db
        db.commit()
    except BaseException:
        db.rollback()
        raise


def schema_sql():
    return Path(current_app.config["SCHEMA"]).read_text(encoding="utf-8")


def schema_objects(db):
    return [
        tuple(row)
        for row in db.execute(
            "SELECT type, name, tbl_name, sql FROM sqlite_schema "
            "WHERE name NOT LIKE 'sqlite_%' ORDER BY type, name"
        )
    ]


def verify(db):
    with closing(connect(":memory:")) as reference:
        reference.executescript(schema_sql())
        expected = schema_objects(reference)
    if not expected or schema_objects(db) != expected:
        raise ValueError("Структура базы данных отличается от исходной SQL-схемы.")
    if [row[0] for row in db.execute("PRAGMA integrity_check")] != ["ok"]:
        raise ValueError("Проверка целостности базы данных завершилась ошибкой.")
    if db.execute("PRAGMA foreign_key_check").fetchone() is not None:
        raise ValueError("В базе данных обнаружены нарушенные связи.")


def private_temp(directory):
    descriptor, name = tempfile.mkstemp(prefix=".pets-", suffix=".sqlite3", dir=directory)
    os.close(descriptor)
    return Path(name)


@click.command("init-db")
@with_appcontext
def init_db():
    """Создать новую базу из исходной схемы."""
    target = Path(current_app.config["DATABASE"])
    stage = private_temp(target.parent)
    try:
        with closing(connect(stage)) as db:
            db.executescript("BEGIN;\n" + schema_sql() + "\nCOMMIT;")
            verify(db)
        os.link(stage, target)
    except FileExistsError as exc:
        raise click.ClickException("База данных уже существует.") from exc
    except (OSError, ValueError, sqlite3.Error) as exc:
        raise click.ClickException("Не удалось создать базу из исходной схемы.") from exc
    finally:
        stage.unlink(missing_ok=True)
    click.echo("База данных создана.")


@click.command("check-db")
@with_appcontext
def check_db():
    """Сверить структуру и проверить целостность."""
    try:
        with closing(connect(current_app.config["DATABASE"], mode="ro")) as db:
            verify(db)
    except (OSError, ValueError, sqlite3.Error) as exc:
        raise click.ClickException("Проверка базы не пройдена. Проверьте схему, связи и наличие файла.") from exc
    click.echo("Структура, внешние ключи и целостность проверены.")
