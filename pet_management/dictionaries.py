from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from .auth import require
from .db import get_db, transaction
from .validation import ValidationError, identifier, value

bp = Blueprint("dictionaries", __name__, url_prefix="/admin/catalog")
TABLES = {"species": "Species", "breeds": "Breeds"}


@bp.get("")
@require("admin")
def catalog():
    db = get_db()
    return render_template("catalog.html", species=db.execute("SELECT * FROM Species ORDER BY search_key(name)").fetchall(),
                           breeds=db.execute("SELECT b.*,s.name AS species FROM Breeds b JOIN Species s ON s.id=b.species_id "
                                             "ORDER BY search_key(s.name), search_key(b.name)").fetchall())


@bp.route("/<kind>/new", methods=("GET", "POST"), defaults={"item_id": None})
@bp.route("/<kind>/<int:item_id>/edit", methods=("GET", "POST"))
@require("admin")
def edit(kind, item_id):
    table = TABLES.get(kind)
    if table is None:
        abort(404)
    db = get_db()
    item = None
    if item_id is not None:
        item = db.execute(f"SELECT * FROM {table} WHERE id=?", (item_id,)).fetchone()
        if item is None:
            abort(404)
    if request.method == "POST":
        name = value(request.form, "name", "Название")
        with transaction():
            if kind == "breeds":
                species_id = identifier(request.form, "species_id", "Вид")
                if db.execute("SELECT 1 FROM Species WHERE id=?", (species_id,)).fetchone() is None:
                    raise ValidationError("Выбранный вид отсутствует в справочнике.")
                if item:
                    db.execute("UPDATE Breeds SET name=?,species_id=? WHERE id=?", (name, species_id, item_id))
                else:
                    db.execute("INSERT INTO Breeds(name,species_id) VALUES(?,?)", (name, species_id))
            elif item:
                db.execute("UPDATE Species SET name=? WHERE id=?", (name, item_id))
            else:
                db.execute("INSERT INTO Species(name) VALUES(?)", (name,))
        flash("Справочник обновлён.", "success")
        return redirect(url_for("dictionaries.catalog"), code=303)
    species = db.execute("SELECT * FROM Species ORDER BY search_key(name)").fetchall()
    return render_template("catalog_form.html", item=item, kind=kind, species=species)


@bp.post("/<kind>/<int:item_id>/delete")
@require("admin")
def delete(kind, item_id):
    table = TABLES.get(kind)
    if table is None:
        abort(404)
    with transaction() as db:
        if not db.execute(f"DELETE FROM {table} WHERE id=?", (item_id,)).rowcount:
            abort(404)
    flash("Запись удалена из справочника.", "success")
    return redirect(url_for("dictionaries.catalog"), code=303)
