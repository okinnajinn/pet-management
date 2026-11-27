# Трассировка требований

Источники требований указаны в [REQUIREMENTS.md](REQUIREMENTS.md). Фактические результаты и сценарии Б-1–Б-3 приведены в [протоколе испытаний](docs/testing.md).

| ID | Реализация | Код или документ | Проверка |
| --- | --- | --- | --- |
| F-01 | Вход, роль и выход | [auth.py](pet_management/auth.py) | [test_roles.py::test_authentication_and_csrf](tests/test_roles.py), Б-1–Б-3 |
| F-02 | Доступные карточки, поиск и фильтры | [pets.py](pet_management/pets.py), [templates/pets.html](pet_management/templates/pets.html) | [test_roles.py::test_owner_scope_search_profile_and_archive](tests/test_roles.py) |
| F-03 | Успехи и ошибки | [errors.py](pet_management/errors.py), [templates/base.html](pet_management/templates/base.html), [templates/error.html](pet_management/templates/error.html) | [test_roles.py](tests/test_roles.py), Б-1–Б-3 |
| F-04 | Пользователи, блокировка, роли | [users.py](pet_management/users.py), [auth.py](pet_management/auth.py) | [test_roles.py::test_admin_users_and_blocked_session](tests/test_roles.py) |
| F-05 | Карточки, смена владельца, архив | [pets.py](pet_management/pets.py) | [test_roles.py::test_admin_catalog_cards_and_owner_transfer](tests/test_roles.py), [test_roles.py::test_owner_scope_search_profile_and_archive](tests/test_roles.py) |
| F-06 | Справочники | [dictionaries.py](pet_management/dictionaries.py) | [test_roles.py::test_admin_catalog_cards_and_owner_transfer](tests/test_roles.py), Б-1 |
| F-07 | Выдача и отзыв доступа | [pets.py](pet_management/pets.py), [templates/pet.html](pet_management/templates/pet.html) | [test_roles.py::test_veterinary_authorization_and_history](tests/test_roles.py), [test_database.py](tests/test_database.py) |
| F-08 | Журнал и копии | [errors.py](pet_management/errors.py), [maintenance.py](pet_management/maintenance.py) | [test_maintenance.py::test_admin_backup_and_restore](tests/test_maintenance.py), [test_roles.py::test_authentication_and_csrf](tests/test_roles.py), Б-1 |
| F-09 | Карточки владельца, история, даты, контакты | [pets.py](pet_management/pets.py), [users.py](pet_management/users.py) | [test_roles.py::test_owner_scope_search_profile_and_archive](tests/test_roles.py), Б-2 |
| F-10 | Приём, вакцинация, будущая дата | [events.py](pet_management/events.py), [pets.py](pet_management/pets.py) | [test_roles.py::test_veterinary_authorization_and_history](tests/test_roles.py), Б-3 |
| F-11 | Правки автора и версии | [events.py](pet_management/events.py), [database/schema.sql](database/schema.sql) | [test_roles.py::test_vet_cannot_edit_another_authors_event](tests/test_roles.py), [test_roles.py::test_veterinary_authorization_and_history](tests/test_roles.py) |
| F-12 | Хронология и сохранение истории | [pets.py](pet_management/pets.py), [templates/pet.html](pet_management/templates/pet.html), [database/schema.sql](database/schema.sql) | [test_roles.py::test_veterinary_authorization_and_history](tests/test_roles.py), [test_database.py::test_revision_revocation_and_archive](tests/test_database.py) |
| D-01 | Учётные записи | [database/schema.sql](database/schema.sql), [users.py](pet_management/users.py) | [test_database.py](tests/test_database.py), [test_roles.py::test_admin_users_and_blocked_session](tests/test_roles.py) |
| D-02 | Виды | [database/schema.sql](database/schema.sql), [dictionaries.py](pet_management/dictionaries.py) | [test_database.py](tests/test_database.py), [test_roles.py::test_admin_catalog_cards_and_owner_transfer](tests/test_roles.py) |
| D-03 | Породы и соответствие виду | [database/schema.sql](database/schema.sql), [dictionaries.py](pet_management/dictionaries.py) | [test_database.py](tests/test_database.py), [test_roles.py::test_admin_catalog_cards_and_owner_transfer](tests/test_roles.py) |
| D-04 | Карточки, чипы и составной FK | [database/schema.sql](database/schema.sql), [pets.py](pet_management/pets.py) | [test_database.py](tests/test_database.py), [test_roles.py::test_admin_catalog_cards_and_owner_transfer](tests/test_roles.py) |
| D-05 | Разрешения ветеринаров | [database/schema.sql](database/schema.sql), [pets.py](pet_management/pets.py) | [test_database.py](tests/test_database.py), [test_roles.py::test_veterinary_authorization_and_history](tests/test_roles.py) |
| D-06 | Ветеринарные мероприятия | [database/schema.sql](database/schema.sql), [events.py](pet_management/events.py) | [test_database.py](tests/test_database.py), [test_validation.py::test_event_validation](tests/test_validation.py) |
| D-07 | Предыдущие версии мероприятий | [database/schema.sql](database/schema.sql), [events.py](pet_management/events.py) | [test_database.py::test_revision_revocation_and_archive](tests/test_database.py) |
| D-08 | Журнал | [database/schema.sql](database/schema.sql), [errors.py](pet_management/errors.py) | [test_roles.py::test_authentication_and_csrf](tests/test_roles.py) |
| D-09 | Связи и ограничения ролей | [database/schema.sql](database/schema.sql), [users.py](pet_management/users.py), [pets.py](pet_management/pets.py) | [test_database.py](tests/test_database.py), [test_roles.py](tests/test_roles.py) |
| D-10 | Проверки дат и UTC | [database/schema.sql](database/schema.sql), [validation.py](pet_management/validation.py), [events.py](pet_management/events.py) | [test_database.py](tests/test_database.py), [test_validation.py](tests/test_validation.py) |
| D-11 | Триггеры, индексы и проверка данных | [database/schema.sql](database/schema.sql), [db.py](pet_management/db.py), [validation.py](pet_management/validation.py) | [test_database.py](tests/test_database.py), [test_validation.py](tests/test_validation.py) |
| N-01 | Стек и эксплуатация на Linux | [README.md](README.md), [requirements-dev.txt](requirements-dev.txt) | Установка, комплексный прогон, Б-1–Б-3 |
| N-02 | Русский интерфейс | [templates/](pet_management/templates), [static/](pet_management/static) | [test_roles.py](tests/test_roles.py), Б-1–Б-3 |
| N-03 | Схема веб-взаимодействия и HTTPS | [__init__.py](pet_management/__init__.py), [db.py](pet_management/db.py), [README.md](README.md) | [test_roles.py::test_authentication_and_csrf](tests/test_roles.py), Б-1–Б-3 по HTTPS |
| N-04 | Модульная архитектура | [pet_management/](pet_management), [docs/program.md](docs/program.md) | Сверка архитектуры и ролевые тесты |
| N-05 | Хеши, активность и права | [auth.py](pet_management/auth.py), [db.py](pet_management/db.py), [users.py](pet_management/users.py) | [test_roles.py](tests/test_roles.py), [test_maintenance.py::test_admin_backup_and_restore](tests/test_maintenance.py) |
| N-06 | Unicode, FK и транзакции | [db.py](pet_management/db.py), [pets.py](pet_management/pets.py) | [test_maintenance.py::test_atomic_rollback](tests/test_maintenance.py), [test_database.py](tests/test_database.py), [test_validation.py](tests/test_validation.py) |
| N-07 | Безопасная обработка ошибок | [errors.py](pet_management/errors.py), [maintenance.py](pet_management/maintenance.py) | [test_roles.py::test_authentication_and_csrf](tests/test_roles.py), Б-1 |
| N-08 | Защищённые копии, восстановление, версия | [maintenance.py](pet_management/maintenance.py), [__init__.py](pet_management/__init__.py), [README.md](README.md) | [test_maintenance.py](tests/test_maintenance.py), Б-1, сверка версии |
| N-09 | Контроль схемы и сохранность данных | [AGENTS.md](AGENTS.md), [db.py](pet_management/db.py) | [test_database.py::test_structure_integrity_and_backup](tests/test_database.py), сверка исходников. Миграция условна при будущей смене схемы |
| N-10 | Исходный DDL и отдельные демоданные | [db.py](pet_management/db.py), [demo.py](pet_management/demo.py), [README.md](README.md) | [test_maintenance.py::test_initialization_and_demo_do_not_overwrite](tests/test_maintenance.py), check-db, локальная сверка |
| A-01 | Анализ и согласование | [AGENTS.md](AGENTS.md), [REQUIREMENTS.md](REQUIREMENTS.md), [ROADMAP.md](ROADMAP.md) | Сверка комплекта и подтверждение пользователя |
| A-02 | Документация, методика, протокол и восстановление | [docs/program.md](docs/program.md), [docs/testing.md](docs/testing.md), [README.md](README.md) | Сверка с § 5 ТЗ |
| A-03 | Инструкции для Linux | [README.md](README.md) | Установка, init-db, seed-demo, запуск Flask и Pytest |
| A-04 | Испытания и повторные прогоны | [docs/testing.md](docs/testing.md), [tests/](tests) | Комплексный прогон и Б-1–Б-3 |
| A-05 | Три роли, структура и 18 SQL-сценариев | [tests/test_roles.py](tests/test_roles.py), [tests/test_database.py](tests/test_database.py), [db.py](pet_management/db.py) | Комплексный прогон, check-db и Б-1–Б-3 |
| A-06 | Трассировка и устранение дефектов | Эта таблица, [docs/testing.md](docs/testing.md) | Сверка 40 ID и повторные проверки |
| A-07 | Последовательность работ | [ROADMAP.md](ROADMAP.md), [docs/testing.md](docs/testing.md) | Сверка этапов с § 7 ТЗ |
