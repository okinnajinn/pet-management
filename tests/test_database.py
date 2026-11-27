import sqlite3
from collections import Counter
from contextlib import closing

import pytest

from pet_management.db import connect, schema_objects, schema_sql, verify


@pytest.fixture
def db(app):
    with closing(connect(app.config["DATABASE"])) as connection:
        yield connection


@pytest.mark.parametrize("sql", [
    "INSERT INTO Users(login,password_hash,role,full_name) VALUES('demo_admin','x','owner','А')",
    "UPDATE Users SET role='invalid' WHERE id=1",
    "UPDATE Pets SET species_id=99 WHERE id=2",
    "UPDATE Pets SET breed_id=1 WHERE id=2",
    "UPDATE Pets SET microchip='643000000000001' WHERE id=2",
    "UPDATE Pets SET owner_id=3 WHERE id=1",
    "UPDATE Pets SET birth_date='9999-12-31' WHERE id=1",
    "UPDATE Pets SET birth_date='2025-02-29' WHERE id=1",
    "UPDATE Vet_Events SET event_date='9999-12-31' WHERE id=1",
    "UPDATE Vet_Events SET event_type='vaccination' WHERE id=1",
    "UPDATE Vet_Events SET next_date='2020-01-01' WHERE id=1",
    "UPDATE Users SET role='vet' WHERE id=2",
    "INSERT INTO Vet_Access(vet_id,pet_id) VALUES(3,1)",
], ids=[
    "duplicate-login", "invalid-role", "missing-species", "different-species-breed", "duplicate-microchip",
    "wrong-owner-role", "future-birth", "invalid-calendar-date", "future-event", "vaccine-required",
    "next-date-too-early", "role-in-use", "duplicate-grant",
])
def test_sql_constraints(db, sql):
    with pytest.raises(sqlite3.IntegrityError):
        db.execute(sql)


def test_revision_revocation_and_archive(db):
    db.execute("UPDATE Vet_Events SET comment='Исправление' WHERE id=1")
    assert db.execute("SELECT old_comment FROM Event_History").fetchone()[0] == "Плановый осмотр завершён."
    db.execute("DELETE FROM Vet_Access WHERE vet_id=3 AND pet_id=1")
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("UPDATE Vet_Events SET comment='Запрещено' WHERE id=1")
    db.execute("INSERT INTO Vet_Access(vet_id,pet_id) VALUES(3,1)")
    db.execute("UPDATE Pets SET is_archived=1 WHERE id=1")
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("UPDATE Vet_Events SET comment='Архив' WHERE id=1")
    assert db.execute("SELECT comment FROM Vet_Events").fetchone()[0] == "Исправление"
    assert db.execute("SELECT count(*) FROM Event_History").fetchone()[0] == 1


def test_structure_integrity_and_backup(app, db, tmp_path):
    assert db.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    assert not db.execute("PRAGMA foreign_key_check").fetchall()
    assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    assert Counter(item[0] for item in schema_objects(db)) == {"table": 8, "trigger": 9, "index": 8}
    with app.app_context(), closing(connect(tmp_path / "clone.sqlite3")) as copy:
        db.backup(copy)
        verify(copy)
        assert copy.execute("SELECT name FROM Pets ORDER BY id").fetchone()[0] == "Луна"
        with closing(connect(":memory:")) as reference:
            reference.executescript(schema_sql())
            assert schema_objects(copy) == schema_objects(reference)
