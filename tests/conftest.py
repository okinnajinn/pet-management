import re

import pytest

from pet_management import create_app
from pet_management.validation import today

CREDENTIALS = {
    "admin": ("demo_admin", "Paws-Admin-26!"),
    "owner": ("demo_owner", "Paws-Owner-26!"),
    "vet": ("demo_vet", "Paws-Vet-26!"),
    "owner2": ("demo_owner2", "Paws-Owner2-26!"),
}


@pytest.fixture
def app(tmp_path):
    app = create_app({
        "TESTING": True, "SECRET_KEY": "test-key", "DATABASE": tmp_path / "pets.sqlite3",
        "BACKUP_DIR": tmp_path / "backups", "SESSION_EPOCH": tmp_path / "epoch",
    })
    runner = app.test_cli_runner()
    assert runner.invoke(args=["init-db"]).exit_code == 0
    assert runner.invoke(args=["seed-demo"]).exit_code == 0
    return app


def csrf(client, path="/login"):
    response = client.get(path)
    assert response.status_code == 200
    return re.search(rb'name="csrf" value="([^"]+)"', response.data)[1].decode()


def post(client, path, data=None, *, token_path="/pets", follow=False):
    return client.post(path, data={"csrf": csrf(client, token_path), **(data or {})}, follow_redirects=follow)


def sign_in(app, role):
    client = app.test_client()
    name, password = CREDENTIALS[role]
    result = post(client, "/login", {"login": name, "password": password}, token_path="/login")
    assert result.status_code == 303
    return client


@pytest.fixture
def event_data():
    return {"event_type": "exam", "event_date": today(), "comment": "Результат осмотра"}
