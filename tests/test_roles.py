from contextlib import closing

from conftest import post, sign_in

from pet_management.db import connect


def words(response):
    return response.get_data(as_text=True)


def test_authentication_and_csrf(app):
    public = app.test_client()
    assert public.get("/pets").status_code == 302
    assert public.post("/login", data={"login": "demo_admin"}).status_code == 400
    assert post(public, "/login", {"login": "missing", "password": "do-not-log"},
                token_path="/login").status_code == 401
    admin = sign_in(app, "admin")
    assert "Неудачная попытка входа" in words(admin.get("/admin/errors"))
    assert "do-not-log" not in words(admin.get("/admin/errors"))
    assert admin.get("/static/app.js").status_code == 200
    assert admin.get("/static/app.css").status_code == 200
    assert admin.get("/instance/pets.sqlite3").status_code == 404
    assert post(admin, "/logout").status_code == 303
    assert admin.get("/admin/users").status_code == 302


def test_owner_scope_search_profile_and_archive(app):
    owner = sign_in(app, "owner")
    another = sign_in(app, "owner2")
    admin = sign_in(app, "admin")
    result = words(owner.get("/pets?q=ЛУНА&species_id=1&breed_id=1"))
    assert "Британская короткошёрстная" in result and "Бруно" not in result and "Тиша" not in result
    assert "Бруно" not in words(another.get("/pets"))
    assert "Карточки не найдены." in words(owner.get("/pets?q=%25%27"))
    assert owner.get("/pets/3").status_code == 404
    assert owner.get("/pets/new").status_code == 403
    assert owner.get("/admin/users").status_code == 403
    assert owner.get("/profile").status_code == 200
    assert post(owner, "/profile", {"email": "broken"}).status_code == 422
    assert post(owner, "/profile", {"email": "new@example.test", "phone": "+7 900 123-45-67",
                                    "role": "admin", "user_id": 4}).status_code == 303
    page = words(owner.get("/pets/1"))
    assert "new@example.test" in page and "Плановый осмотр завершён" in page
    assert "Предстоящие мероприятия" in page
    assert post(admin, "/pets/1/archive").status_code == 303
    assert 'href="/pets/1"' not in words(owner.get("/pets"))
    assert 'href="/pets/1"' in words(owner.get("/pets?archive=1"))
    assert "Плановый осмотр завершён" in words(owner.get("/pets/1"))
    assert owner.get("/pets/1/events/1/history").status_code == 403


def test_admin_users_and_blocked_session(app):
    admin, owner = sign_in(app, "admin"), sign_in(app, "owner")
    assert admin.get("/admin/users/new").status_code == 200
    assert admin.get("/admin/users/2/edit").status_code == 200
    params = {"login": "new", "role": "vet", "full_name": "Новый сотрудник", "is_active": "1",
              "password": "secret-for-test"}
    assert post(admin, "/admin/users/new", params).status_code == 303
    assert post(admin, "/admin/users/new", params).status_code == 422
    params = {"login": "demo_owner", "role": "vet", "full_name": "Мария Волкова", "is_active": "1"}
    assert post(admin, "/admin/users/2/edit", params).status_code == 422
    assert post(admin, "/admin/users/2/edit", {**params, "role": "owner", "is_active": "0"}).status_code == 303
    assert owner.get("/pets").status_code == 302
    with closing(connect(app.config["DATABASE"])) as db:
        item = db.execute("SELECT password_hash,role FROM Users WHERE login='new'").fetchone()
        assert item["password_hash"].startswith("scrypt:") and "secret-for-test" not in item["password_hash"]
        assert item["role"] == "vet"
        assert db.execute("SELECT role,is_active FROM Users WHERE id=2").fetchone()[:] == ("owner", 0)


def test_admin_catalog_cards_and_owner_transfer(app):
    admin = sign_in(app, "admin")
    assert admin.get("/admin/catalog").status_code == 200
    assert admin.get("/admin/catalog/species/new").status_code == 200
    assert post(admin, "/admin/catalog/species/new", {"name": "Кролик"}).status_code == 303
    assert post(admin, "/admin/catalog/species/3/edit", {"name": "Домашний кролик"}).status_code == 303
    assert post(admin, "/admin/catalog/breeds/new", {"name": "Карликовый", "species_id": "3"}).status_code == 303
    assert post(admin, "/admin/catalog/breeds/3/edit", {"name": "Карликовый вислоухий", "species_id": "3"}).status_code == 303
    assert admin.get("/pets/new").status_code == 200
    params = {"owner_id": "2", "species_id": "3", "breed_id": "3", "sex": "unknown", "name": "Ёжик"}
    assert post(admin, "/pets/new", {**params, "breed_id": "1"}).status_code == 422
    assert post(admin, "/pets/new", params).status_code == 303
    assert "Ёжик" in words(admin.get("/pets?q=ёж"))
    assert post(admin, "/admin/catalog/breeds/3/delete").status_code == 422
    assert "Карликовый вислоухий" in words(admin.get("/admin/catalog"))
    assert admin.get("/pets/4/edit").status_code == 200
    assert post(admin, "/pets/4/edit", {**params, "owner_id": "4", "breed_id": ""}).status_code == 303
    assert sign_in(app, "owner").get("/pets/4").status_code == 404
    assert sign_in(app, "owner2").get("/pets/4").status_code == 200
    assert post(admin, "/admin/catalog/breeds/3/delete").status_code == 303


def test_veterinary_authorization_and_history(app, event_data):
    vet, admin, owner = (sign_in(app, role) for role in ("vet", "admin", "owner"))
    assert vet.get("/pets/2").status_code == 404
    assert "maria@example.test" not in words(vet.get("/pets/1"))
    assert vet.get("/pets/1/events/new").status_code == 200
    assert post(vet, "/pets/2/events/new", event_data).status_code == 404
    assert post(vet, "/pets/1/events/new", {**event_data, "comment": "  "}).status_code == 422
    assert post(vet, "/pets/1/events/new", event_data).status_code == 303
    vaccination = {**event_data, "event_type": "vaccination", "vaccine_name": "Демонстрационная",
                   "comment": "Вакцинация выполнена", "next_date": "2099-01-01", "vet_id": 1}
    assert post(vet, "/pets/1/events/new", vaccination).status_code == 303
    assert post(vet, "/pets/1/events/2/edit", {**event_data, "comment": "Исправленный результат"}).status_code == 303
    assert event_data["comment"] in words(vet.get("/pets/1/events/2/history"))
    page = words(owner.get("/pets/1"))
    assert page.index("Плановый осмотр завершён") < page.index("Исправленный результат") < page.index("Вакцинация выполнена")
    assert "2099-01-01" in page
    assert post(admin, "/pets/1/events/2/edit", event_data).status_code == 403
    assert post(admin, "/pets/2/access", {"vet_id": "3"}).status_code == 303
    assert vet.get("/pets/2").status_code == 200
    assert post(admin, "/pets/1/archive").status_code == 303
    assert post(vet, "/pets/1/events/2/edit", event_data).status_code == 403
    assert post(admin, "/pets/1/access/3/revoke").status_code == 303
    assert vet.get("/pets/1").status_code == 404
    assert vet.get("/pets/1/events/2/history").status_code == 404
    assert "Исправленный результат" in words(owner.get("/pets/1"))


def test_vet_cannot_edit_another_authors_event(app, event_data):
    from pet_management.users import add_user
    with closing(connect(app.config["DATABASE"])) as db:
        author = add_user(db, "second-vet", "password", "vet", "Другой специалист")
        db.execute("INSERT INTO Vet_Access(vet_id,pet_id) VALUES(?,1)", (author,))
        db.execute("UPDATE Vet_Events SET comment='Сохранённый осмотр' WHERE id=1")
    client = app.test_client()
    assert post(client, "/login", {"login": "second-vet", "password": "password"}, token_path="/login").status_code == 303
    assert "Сохранённый осмотр" in words(client.get("/pets/1"))
    assert post(client, "/pets/1/events/1/edit", event_data).status_code == 403
    assert client.get("/pets/1/events/1/history").status_code == 403
