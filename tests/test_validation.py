import pytest

from pet_management.db import search_key
from pet_management.events import event_fields
from pet_management.validation import ValidationError, calendar_date, contacts, identifier, today, value


@pytest.mark.parametrize("bad", ["2025-02-29", "20260228", "2026-02-30", "2026-00-10"])
def test_calendar(bad):
    with pytest.raises(ValidationError):
        calendar_date({"d": bad}, "d", "Дата")


def test_calendar_order_and_optionality():
    assert calendar_date({"d": today()}, "d", "Дата", past=True) == today()
    assert calendar_date({}, "d", "Дата") is None
    with pytest.raises(ValidationError):
        calendar_date({"d": "9999-12-31"}, "d", "Дата", past=True)


@pytest.mark.parametrize("bad", ["0", "-1", "1 OR 1=1", str(2**63), "①"])
def test_identifier(bad):
    with pytest.raises(ValidationError):
        identifier({"id": bad}, "id", "Карточка")


def test_text_contacts_and_unicode():
    assert search_key("ЁЖ") == search_key("Е\u0308ж")
    assert contacts({"phone": "+7 (900) 000-01", "email": "user@example.test"}) == (
        "+7 (900) 000-01", "user@example.test"
    )
    with pytest.raises(ValidationError):
        contacts({"email": "invalid@"})
    with pytest.raises(ValidationError):
        value({"comment": " \t "}, "comment", "Результат")


@pytest.mark.parametrize("overrides", [
    {"event_type": "vaccination"}, {"comment": "   "}, {"next_date": "2022-01-01"},
    {"event_date": "2020-01-01"}, {"vaccine_name": "Вакцина"},
])
def test_event_validation(overrides):
    data = {"event_type": "exam", "event_date": "2022-02-01", "comment": "Результат", **overrides}
    with pytest.raises(ValidationError):
        event_fields(data, {"birth_date": "2021-01-01"})


def test_current_day_uses_utc_at_moscow_midnight(monkeypatch):
    from datetime import datetime, timedelta, timezone
    from pet_management import validation

    class NearMidnight(datetime):
        @classmethod
        def now(cls, tz=None):
            local = timezone(timedelta(hours=3))
            return cls(2026, 11, 28, 0, 15, tzinfo=local).astimezone(tz)

    monkeypatch.setattr(validation, "datetime", NearMidnight)
    assert today() == "2026-11-27"
    with pytest.raises(ValidationError):
        calendar_date({"d": "2026-11-28"}, "d", "Дата", past=True)
