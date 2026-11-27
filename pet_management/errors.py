import sqlite3

from flask import g, render_template, request
from werkzeug.exceptions import BadRequest, Forbidden, NotFound, RequestEntityTooLarge, MethodNotAllowed

from .db import get_db
from .validation import ValidationError

KNOWN = {
    "Users.login": "Такой логин уже используется.",
    "Species.name": "Такой вид уже есть в справочнике.",
    "Breeds.species_id, Breeds.name": "Такая порода уже есть у выбранного вида.",
    "Pets.microchip": "Такой микрочип уже указан в другой карточке.",
    "Vet_Access.vet_id, Vet_Access.pet_id": "Доступ уже предоставлен.",
    "Role is in use": "Роль связана с карточками, разрешениями или мероприятиями.",
    "Birth date conflicts with history": "Дата рождения позже даты уже проведённого мероприятия.",
    "FOREIGN KEY constraint failed": "Выбранная запись используется или недоступна.",
    "Invalid event or access": "Проверьте дату, разрешение ветеринара и статус карточки.",
    "Invalid owner or birth date": "Проверьте владельца и дату рождения.",
}


def record(module, message):
    user = g.get("user")
    try:
        get_db().execute("INSERT INTO Error_Log(user_id,module,message) VALUES(?,?,?)",
                         (user["id"] if user else None, module, message))
    except sqlite3.Error:
        # The primary storage may be unavailable. Do not forward request contents.
        from flask import current_app
        current_app.logger.warning("Журнал ошибок недоступен.")


def failure(exc):
    return KNOWN.get(str(exc).removeprefix("UNIQUE constraint failed: "),
                     "Изменение отклонено. Проверьте введённые данные и связанные записи.")


def init_app(app):
    messages = {
        400: "Запрос не удалось обработать.",
        403: "У вас нет доступа к этому действию.",
        404: "Страница или запись не найдена.",
        405: "Этот способ обращения к странице не поддерживается.",
        413: "Слишком большой объём данных.",
    }

    def http_error(exc):
        message = exc.description if exc.code == 400 and exc.description.startswith("Форма устарела.") else messages[exc.code]
        record(request.blueprint or "web", message)
        return render_template("error.html", status=exc.code, message=message), exc.code

    for error in (BadRequest, Forbidden, NotFound, MethodNotAllowed, RequestEntityTooLarge):
        app.register_error_handler(error, http_error)

    @app.errorhandler(ValidationError)
    @app.errorhandler(sqlite3.IntegrityError)
    def invalid(exc):
        message = str(exc) if isinstance(exc, ValidationError) else failure(exc)
        record(request.blueprint or "web", message)
        return render_template("error.html", status=422, message=message), 422

    @app.errorhandler(500)
    def internal_error(_exc):
        message = "Операцию не удалось выполнить. Повторите попытку позже."
        record(request.blueprint or "web", message)
        return render_template("error.html", status=500, message=message), 500
