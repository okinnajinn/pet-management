from contextlib import closing
import sqlite3

import pytest

from conftest import post, sign_in

from pet_management.db import connect, transaction


def test_admin_backup_and_restore(app):
    admin, owner = sign_in(app, "admin"), sign_in(app, "owner")
    assert owner.get("/admin/backups").status_code == 403
    assert admin.get("/admin/backups").status_code == 200
    assert post(admin, "/admin/backups", follow=True).status_code == 200
    copies = list(app.config["BACKUP_DIR"].glob("*.sqlite3"))
    assert len(copies) == 1
    assert copies[0].stat().st_mode & 0o777 == 0o600
    assert post(owner, "/profile", {"email": "changed@example.test"}).status_code == 303
    runner = app.test_cli_runner()
    result = runner.invoke(args=["restore-db", "--yes", str(copies[0])])
    assert result.exit_code == 0, result.output
    assert owner.get("/pets").status_code == 302
    assert "maria@example.test" in sign_in(app, "owner").get("/profile").get_data(as_text=True)
    assert len(list(app.config["BACKUP_DIR"].glob("*.sqlite3"))) == 2
    assert runner.invoke(args=["check-db"]).exit_code == 0


def test_reject_invalid_backup_without_replacement(app, tmp_path):
    target = app.config["DATABASE"]
    original = target.read_bytes()
    invalid = tmp_path / "invalid.sqlite3"
    with closing(connect(invalid)) as db:
        db.execute("CREATE TABLE invalid(id INTEGER)")
    result = app.test_cli_runner().invoke(args=["restore-db", "--yes", str(invalid)])
    assert result.exit_code == 1
    assert target.read_bytes() == original
    assert not app.config["SESSION_EPOCH"].exists()


def test_atomic_rollback(app):
    with app.app_context():
        with pytest.raises(sqlite3.IntegrityError):
            with transaction() as db:
                db.execute("INSERT INTO Species(name) VALUES('Кролик')")
                db.execute("INSERT INTO Species(name) VALUES('Кошка')")
    with closing(connect(app.config["DATABASE"])) as db:
        assert db.execute("SELECT name FROM Species ORDER BY id").fetchall()[0][0] == "Кошка"
        assert db.execute("SELECT count(*) FROM Species").fetchone()[0] == 2


def test_initialization_and_demo_do_not_overwrite(app):
    runner = app.test_cli_runner()
    assert runner.invoke(args=["init-db"]).exit_code == 1
    assert runner.invoke(args=["seed-demo"]).exit_code == 1
    assert runner.invoke(args=["check-db"]).exit_code == 0
