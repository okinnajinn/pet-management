import os
import secrets
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

import click
from flask.cli import with_appcontext
from flask import Blueprint, current_app, flash, redirect, render_template, url_for

from .auth import require
from .db import connect, get_db, private_temp, verify
from .errors import record

bp = Blueprint("maintenance", __name__, url_prefix="/admin")


def backup_dir():
    path = Path(current_app.config["BACKUP_DIR"])
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    return path


def snapshot(source, destination):
    with closing(connect(destination)) as copy:
        source.backup(copy)
        verify(copy)


def create_backup(source):
    directory = backup_dir()
    stage = private_temp(directory)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f")
    name = f"pets-{stamp}-{secrets.token_hex(4)}.sqlite3"
    try:
        snapshot(source, stage)
        os.replace(stage, directory / name)
    finally:
        stage.unlink(missing_ok=True)
    return name


@bp.get("/errors")
@require("admin")
def errors():
    rows = get_db().execute("SELECT e.*,u.login FROM Error_Log e LEFT JOIN Users u ON u.id=e.user_id ORDER BY e.id DESC")
    return render_template("errors.html", errors=rows.fetchall())


@bp.get("/backups")
@require("admin")
def backups():
    copies = sorted(backup_dir().glob("pets-*.sqlite3"), reverse=True)
    return render_template("backups.html", copies=copies)


@bp.post("/backups")
@require("admin")
def backup():
    from .auth import current_user
    from flask import abort
    user = current_user()
    if user is None or user["role"] != "admin":
        abort(403)
    try:
        name = create_backup(get_db())
    except (OSError, ValueError, sqlite3.Error):
        record("maintenance", "Не удалось создать и проверить резервную копию.")
        flash("Не удалось создать и проверить резервную копию.", "error")
    else:
        flash(f"Создана копия {name}.", "success")
    return redirect(url_for("maintenance.backups"), code=303)


@click.command("restore-db")
@click.argument("source", type=click.Path(exists=True, dir_okay=False, path_type=Path))
@click.confirmation_option(prompt="Приложение остановлено. Восстановить базу из указанной копии?")
@with_appcontext
def restore_command(source):
    """Восстановить БД из проверенной резервной копии."""
    target = Path(current_app.config["DATABASE"])
    if source.resolve() == target.resolve():
        raise click.ClickException("Укажите файл резервной копии.")
    if any(Path(str(target) + suffix).exists() for suffix in ("-wal", "-shm", "-journal")):
        raise click.ClickException("Обнаружены служебные файлы SQLite. Завершите работу базы перед восстановлением.")
    stage = private_temp(target.parent)
    epoch = private_temp(target.parent)
    try:
        with closing(connect(source, mode="ro")) as db:
            snapshot(db, stage)
        if target.exists():
            with closing(connect(target, mode="ro")) as db:
                name = create_backup(db)
            click.echo(f"Предыдущее состояние сохранено в копии {name}.")
        epoch.write_text(secrets.token_hex(32), encoding="ascii")
        os.replace(epoch, current_app.config["SESSION_EPOCH"])
        os.replace(stage, target)
    except (OSError, ValueError, sqlite3.Error) as exc:
        raise click.ClickException("Восстановление отклонено. Проверьте доступ, структуру и целостность копии.") from exc
    finally:
        stage.unlink(missing_ok=True)
        epoch.unlink(missing_ok=True)
    click.echo("База данных восстановлена.")
