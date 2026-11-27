from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from .auth import require
from .db import get_db, transaction
from .pets import get_pet
from .validation import ValidationError, calendar_date, option, value

bp = Blueprint("events", __name__)
TYPES = {"exam": "Осмотр", "vaccination": "Вакцинация"}


def get_event(pet_id, event_id):
    event = get_db().execute("SELECT * FROM Vet_Events WHERE id=? AND pet_id=?", (event_id, pet_id)).fetchone()
    if event is None:
        abort(404)
    return event


def editable(pet_id, event_id):
    pet = get_pet(pet_id)
    if pet["is_archived"]:
        abort(403)
    event = get_event(pet_id, event_id) if event_id is not None else None
    if event and event["vet_id"] != g.user["id"]:
        abort(403)
    return pet, event


def event_fields(form, pet):
    event_type = option(form, "event_type", TYPES, "Вид мероприятия")
    event_date = calendar_date(form, "event_date", "Дата проведения", required=True, past=True)
    next_date = calendar_date(form, "next_date", "Следующая дата")
    comment = value(form, "comment", "Результат")
    vaccine = value(form, "vaccine_name", "Название вакцины", required=event_type == "vaccination")
    if event_type == "exam" and vaccine:
        raise ValidationError("Название вакцины указывается только для вакцинации.")
    if pet["birth_date"] and event_date < pet["birth_date"]:
        raise ValidationError("Мероприятие не может быть проведено до рождения питомца.")
    if next_date and next_date < event_date:
        raise ValidationError("Следующая дата не может быть раньше проведённого мероприятия.")
    return event_type, event_date, comment, vaccine, next_date


@bp.route("/pets/<int:pet_id>/events/new", methods=("GET", "POST"), defaults={"event_id": None})
@bp.route("/pets/<int:pet_id>/events/<int:event_id>/edit", methods=("GET", "POST"))
@require("vet")
def edit(pet_id, event_id):
    if request.method == "POST":
        with transaction() as db:
            pet, event = editable(pet_id, event_id)
            fields = event_fields(request.form, pet)
            if event:
                previous = tuple(event[key] for key in ("event_type", "event_date", "comment", "vaccine_name", "next_date"))
                if fields != previous:
                    db.execute("UPDATE Vet_Events SET event_type=?,event_date=?,comment=?,vaccine_name=?,next_date=? WHERE id=?",
                               (*fields, event_id))
            else:
                db.execute("INSERT INTO Vet_Events(event_type,event_date,comment,vaccine_name,next_date,pet_id,vet_id) "
                           "VALUES(?,?,?,?,?,?,?)", (*fields, pet_id, g.user["id"]))
        flash("Мероприятие сохранено.", "success")
        return redirect(url_for("pets.detail", pet_id=pet_id), code=303)
    pet, event = editable(pet_id, event_id)
    return render_template("event_form.html", pet=pet, event=event)


@bp.get("/pets/<int:pet_id>/events/<int:event_id>/history")
@require("admin", "vet")
def history(pet_id, event_id):
    pet = get_pet(pet_id)
    event = get_event(pet_id, event_id)
    if g.user["role"] == "vet" and event["vet_id"] != g.user["id"]:
        abort(403)
    revisions = get_db().execute("SELECT * FROM Event_History WHERE event_id=? ORDER BY changed_at,id", (event_id,))
    return render_template("history.html", pet=pet, event=event, revisions=revisions.fetchall())
