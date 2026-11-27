import sqlite3
from datetime import date, timedelta

import click
from flask.cli import with_appcontext

from .db import transaction
from .users import add_user
from .validation import today


@click.command("seed-demo")
@with_appcontext
def seed_demo():
    """Загрузить вымышленные данные в пустую БД."""
    try:
        with transaction() as db:
            tables = ("Users", "Pets", "Species", "Breeds", "Vet_Access", "Vet_Events", "Event_History")
            if any(db.execute(f"SELECT 1 FROM {table} LIMIT 1").fetchone() for table in tables):
                raise click.ClickException("Демонстрационные данные загружаются в пустую базу.")
            add_user(db, "demo_admin", "Paws-Admin-26!", "admin", "Анна Воронцова")
            owner = add_user(db, "demo_owner", "Paws-Owner-26!", "owner", "Мария Волкова",
                             "+7 900 000-00-01", "maria@example.test")
            vet = add_user(db, "demo_vet", "Paws-Vet-26!", "vet", "Илья Соколов")
            other = add_user(db, "demo_owner2", "Paws-Owner2-26!", "owner", "Софья Морозова")
            cat = db.execute("INSERT INTO Species(name) VALUES('Кошка')").lastrowid
            dog = db.execute("INSERT INTO Species(name) VALUES('Собака')").lastrowid
            breed = db.execute("INSERT INTO Breeds(species_id,name) VALUES(?, 'Британская короткошёрстная')", (cat,)).lastrowid
            db.execute("INSERT INTO Breeds(species_id,name) VALUES(?, 'Такса')", (dog,))
            pet = db.execute(
                "INSERT INTO Pets(owner_id,species_id,breed_id,name,sex,birth_date,microchip) "
                "VALUES(?,?,?,'Луна','female','2021-04-18','643000000000001')", (owner, cat, breed)
            ).lastrowid
            db.execute("INSERT INTO Pets(owner_id,species_id,name,sex) VALUES(?,?,'Бруно','male')", (owner, dog))
            db.execute("INSERT INTO Pets(owner_id,species_id,name,sex) VALUES(?,?,'Тиша','male')", (other, cat))
            db.execute("INSERT INTO Vet_Access(vet_id,pet_id) VALUES(?,?)", (vet, pet))
            now = date.fromisoformat(today())
            db.execute(
                "INSERT INTO Vet_Events(pet_id,vet_id,event_type,event_date,comment,next_date) VALUES(?,?,?,?,?,?)",
                (pet, vet, "exam", (now - timedelta(days=7)).isoformat(), "Плановый осмотр завершён.",
                 (now + timedelta(days=30)).isoformat())
            )
    except sqlite3.Error as exc:
        raise click.ClickException("Не удалось загрузить демонстрационные данные. Проверьте инициализацию базы.") from exc
    click.echo("Демонстрационные данные загружены.")
