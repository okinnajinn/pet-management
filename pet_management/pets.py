from datetime import date

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from .auth import require
from .db import get_db, search_key, transaction
from .validation import ValidationError, calendar_date, identifier, option, today, value

bp = Blueprint("pets", __name__, url_prefix="/pets")
SEXES = {"male": "Самец", "female": "Самка", "unknown": "Не указан"}
CARD = """
SELECT p.*, s.name AS species, b.name AS breed, u.full_name AS owner,
       u.phone AS owner_phone, u.email AS owner_email
FROM Pets p JOIN Species s ON s.id=p.species_id
LEFT JOIN Breeds b ON b.id=p.breed_id JOIN Users u ON u.id=p.owner_id
"""


def scope():
    role, user_id = g.user["role"], g.user["id"]
    if role == "owner":
        return "p.owner_id=?", (user_id,)
    if role == "vet":
        return "EXISTS (SELECT 1 FROM Vet_Access WHERE pet_id=p.id AND vet_id=?)", (user_id,)
    return "1=1", ()


def get_pet(pet_id):
    condition, args = scope()
    pet = get_db().execute(CARD + f" WHERE p.id=? AND {condition}", (pet_id, *args)).fetchone()
    if pet is None:
        abort(404)
    return pet


def catalogs():
    db = get_db()
    return {
        "species": db.execute("SELECT * FROM Species ORDER BY search_key(name)").fetchall(),
        "breeds": db.execute("SELECT b.*,s.name AS species FROM Breeds b JOIN Species s ON s.id=b.species_id "
                             "ORDER BY search_key(b.name)").fetchall(),
    }


@bp.get("")
@require()
def list_pets():
    condition, args = scope()
    archived = request.args.get("archive") == "1"
    query = request.args.get("q", "").strip()
    filters = ["p.is_archived=?", condition]
    params = [int(archived), *args]
    if query:
        filters.append("instr(search_key(p.name),?)>0")
        params.append(search_key(query))
    selected_species = identifier(request.args, "species_id", "Вид", required=False)
    selected_breed = identifier(request.args, "breed_id", "Порода", required=False)
    for column, selected in (("species_id", selected_species), ("breed_id", selected_breed)):
        if selected is not None:
            filters.append(f"p.{column}=?")
            params.append(selected)
    rows = get_db().execute(CARD + " WHERE " + " AND ".join(filters) + " ORDER BY search_key(p.name),p.id", params)
    return render_template("pets.html", pets=rows.fetchall(), archived=archived, query=query,
                           selected_species=selected_species, selected_breed=selected_breed, **catalogs())


@bp.get("/<int:pet_id>")
@require()
def detail(pet_id):
    pet = get_pet(pet_id)
    db = get_db()
    events = db.execute(
        "SELECT e.*,u.full_name AS vet FROM Vet_Events e JOIN Users u ON u.id=e.vet_id "
        "WHERE e.pet_id=? ORDER BY e.event_date,e.id", (pet_id,)
    ).fetchall()
    upcoming = sorted((event for event in events if event["next_date"] and event["next_date"] >= today()),
                      key=lambda entry: (entry["next_date"], entry["id"]))
    grants, veterinarians = [], []
    if g.user["role"] == "admin":
        grants = db.execute(
            "SELECT u.id,u.full_name,u.is_active FROM Vet_Access a JOIN Users u ON u.id=a.vet_id "
            "WHERE a.pet_id=? ORDER BY search_key(u.full_name)", (pet_id,)
        ).fetchall()
        veterinarians = db.execute(
            "SELECT u.id,u.full_name FROM Users u WHERE u.role='vet' AND u.is_active=1 "
            "AND NOT EXISTS (SELECT 1 FROM Vet_Access a WHERE a.pet_id=? AND a.vet_id=u.id) "
            "ORDER BY search_key(u.full_name)", (pet_id,)
        ).fetchall()
    age = None
    if pet["birth_date"]:
        birth, now = date.fromisoformat(pet["birth_date"]), date.fromisoformat(today())
        age = now.year - birth.year - ((now.month, now.day) < (birth.month, birth.day))
    return render_template("pet.html", pet=pet, events=events, upcoming=upcoming,
                           grants=grants, veterinarians=veterinarians, age=age)


@bp.route("/new", methods=("GET", "POST"), defaults={"pet_id": None})
@bp.route("/<int:pet_id>/edit", methods=("GET", "POST"))
@require("admin")
def edit(pet_id):
    pet = get_pet(pet_id) if pet_id is not None else None
    db = get_db()
    if request.method == "POST":
        form = request.form
        owner_id = identifier(form, "owner_id", "Владелец")
        species_id = identifier(form, "species_id", "Вид")
        breed_id = identifier(form, "breed_id", "Порода", required=False)
        name = value(form, "name", "Кличка")
        sex = option(form, "sex", SEXES, "Пол")
        birth = calendar_date(form, "birth_date", "Дата рождения", past=True)
        chip = value(form, "microchip", "Микрочип", required=False)
        fields = (owner_id, species_id, breed_id, name, sex, birth, chip)
        with transaction():
            if db.execute("SELECT 1 FROM Users WHERE id=? AND role='owner'", (owner_id,)).fetchone() is None:
                raise ValidationError("Выберите учётную запись владельца.")
            if db.execute("SELECT 1 FROM Species WHERE id=?", (species_id,)).fetchone() is None:
                raise ValidationError("Выберите существующий вид.")
            if breed_id is not None and db.execute(
                "SELECT 1 FROM Breeds WHERE id=? AND species_id=?", (breed_id, species_id)
            ).fetchone() is None:
                raise ValidationError("Порода не соответствует выбранному виду.")
            if pet:
                db.execute("UPDATE Pets SET owner_id=?,species_id=?,breed_id=?,name=?,sex=?,birth_date=?,microchip=? WHERE id=?",
                           (*fields, pet_id))
            else:
                pet_id = db.execute(
                    "INSERT INTO Pets(owner_id,species_id,breed_id,name,sex,birth_date,microchip) VALUES(?,?,?,?,?,?,?)",
                    fields,
                ).lastrowid
        flash("Карточка сохранена.", "success")
        return redirect(url_for("pets.detail", pet_id=pet_id), code=303)
    owners = db.execute("SELECT id,full_name FROM Users WHERE role='owner' ORDER BY search_key(full_name)").fetchall()
    return render_template("pet_form.html", pet=pet, owners=owners, **catalogs())


@bp.post("/<int:pet_id>/archive")
@require("admin")
def archive(pet_id):
    with transaction() as db:
        get_pet(pet_id)
        db.execute("UPDATE Pets SET is_archived=1 WHERE id=?", (pet_id,))
    flash("Карточка перенесена в архив.", "success")
    return redirect(url_for("pets.detail", pet_id=pet_id), code=303)


@bp.post("/<int:pet_id>/access")
@require("admin")
def grant(pet_id):
    vet_id = identifier(request.form, "vet_id", "Ветеринар")
    with transaction() as db:
        get_pet(pet_id)
        if db.execute("SELECT 1 FROM Users WHERE id=? AND role='vet' AND is_active=1", (vet_id,)).fetchone() is None:
            raise ValidationError("Выберите активного ветеринара.")
        db.execute("INSERT INTO Vet_Access(pet_id,vet_id) VALUES(?,?)", (pet_id, vet_id))
    flash("Доступ предоставлен.", "success")
    return redirect(url_for("pets.detail", pet_id=pet_id), code=303)


@bp.post("/<int:pet_id>/access/<int:vet_id>/revoke")
@require("admin")
def revoke(pet_id, vet_id):
    with transaction() as db:
        get_pet(pet_id)
        if not db.execute("DELETE FROM Vet_Access WHERE pet_id=? AND vet_id=?", (pet_id, vet_id)).rowcount:
            abort(404)
    flash("Доступ отозван.", "success")
    return redirect(url_for("pets.detail", pet_id=pet_id), code=303)
