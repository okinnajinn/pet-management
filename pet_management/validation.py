import re
from datetime import date, datetime, timezone


class ValidationError(ValueError):
    pass


def today():
    return datetime.now(timezone.utc).date().isoformat()


def value(form, key, label, *, required=True):
    data = form.get(key, "").strip()
    if not data and required:
        raise ValidationError(f"Заполните поле «{label}».")
    return data or None


def option(form, key, options, label):
    data = form.get(key)
    if data not in options:
        raise ValidationError(f"Выберите допустимое значение поля «{label}».")
    return data


def identifier(form, key, label, *, required=True):
    data = value(form, key, label, required=required)
    if data is None:
        return None
    if not re.fullmatch(r"[0-9]{1,19}", data) or not 0 < int(data) <= 2**63 - 1:
        raise ValidationError(f"Выберите допустимое значение поля «{label}».")
    return int(data)


def calendar_date(form, key, label, *, required=False, past=False):
    data = value(form, key, label, required=required)
    if data is None:
        return None
    try:
        if date.fromisoformat(data).isoformat() != data:
            raise ValueError
    except ValueError as exc:
        raise ValidationError(f"Укажите корректную дату в поле «{label}».") from exc
    if past and data > today():
        raise ValidationError(f"Дата в поле «{label}» не может быть в будущем.")
    return data


def contacts(form):
    phone = value(form, "phone", "Телефон", required=False)
    email = value(form, "email", "Электронная почта", required=False)
    if phone and (not re.fullmatch(r"\+?[0-9() .-]+", phone) or not re.search(r"[0-9]", phone)):
        raise ValidationError("Укажите корректный телефон.")
    if email and not re.fullmatch(r"[^\s@]+@[^\s@.]+(?:\.[^\s@.]+)+", email):
        raise ValidationError("Укажите корректную электронную почту.")
    return phone, email
