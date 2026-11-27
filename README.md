# Paws — Pet Management System

A web-based pet management system designed to manage pet records, owners, veterinary examinations, and vaccinations.

**Version:** 1.0.0  
**Project type:** Educational software project

## Features

- Role-based authentication and authorization
- Pet registration and management
- Owner management
- Species and breed directories
- Veterinary examinations and vaccinations
- Veterinary access management
- Event revision history
- Search and filtering
- Pet archiving
- Database backup and recovery
- Error logging
- Automated testing

## Tech Stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Backend |
| Flask | Web framework |
| SQLite | Database |
| HTML5 | User interface |
| CSS3 | Styling |
| JavaScript | Client-side functionality |
| Pytest | Automated testing |

## User Roles

### Administrator

Manages user accounts, pet records, species and breeds, veterinary permissions, database backups, and error logs.

### Owner

Views personal pet records, veterinary history, upcoming appointments, archived records, and manages contact information.

### Veterinarian

Accesses authorized pet records, registers examinations and vaccinations, updates personal veterinary records, and views previous revisions.

## Installation

Create a virtual environment and install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
```

Initialize the database and load demonstration data:

```bash
flask --app pet_management init-db
flask --app pet_management check-db
flask --app pet_management seed-demo
```

Start the application:

```bash
flask --app pet_management run --host 127.0.0.1
```

Open http://127.0.0.1:5000 in your browser.

Initialization and demonstration data commands are intended for a new database.

## Local HTTPS

```bash
PETS_HTTPS=1 flask --app pet_management run --host 127.0.0.1 --cert=adhoc
```

Open https://127.0.0.1:5000.

The local HTTPS configuration uses a temporary self-signed certificate. Network deployments require a production WSGI server and a trusted TLS certificate.

## Demo Accounts

| Role | Username | Password |
|---|---|---|
| Administrator | demo_admin | Paws-Admin-26! |
| Owner | demo_owner | Paws-Owner-26! |
| Veterinarian | demo_vet | Paws-Vet-26! |
| Second owner | demo_owner2 | Paws-Owner2-26! |

These accounts are intended for local demonstration purposes only.

To create an administrator for a clean database:

```bash
flask --app pet_management create-admin
```

## Project Structure

```text
pet-management/
├── database/
│   └── schema.sql
├── docs/
├── pet_management/
│   ├── auth.py
│   ├── db.py
│   ├── demo.py
│   ├── dictionaries.py
│   ├── errors.py
│   ├── events.py
│   ├── maintenance.py
│   ├── pets.py
│   ├── users.py
│   ├── validation.py
│   ├── static/
│   └── templates/
├── tests/
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

## Database

The relational SQLite database contains:

- 8 application tables
- 9 triggers
- 8 explicitly defined indexes

Data integrity is maintained through primary keys, foreign keys, constraints, triggers, and transactions.

## Backup and Recovery

Database backups can be created through the administrator interface.

Before restoring a database, stop the application and all processes using the database.

```bash
flask --app pet_management restore-db instance/backups/BACKUP_FILE.sqlite3
flask --app pet_management check-db
```

The application stores runtime data in the `instance/` directory by default. A different directory can be configured through `PETS_INSTANCE`.

## Testing

Run automated tests:

```bash
python -m pytest -q
```

Verify database integrity:

```bash
flask --app pet_management check-db
```

Latest recorded test results:

```text
42 passed in 19.01s
```

The test suite covers database constraints, authentication, authorization, input validation, backup, recovery, and data integrity.

## Documentation

- [Database Design](docs/database.pdf)
- [Technical Requirements](REQUIREMENTS.md)
- [Program Description](docs/program.md)
- [Testing Documentation](docs/testing.md)
- [Requirements Traceability](TRACEABILITY.md)

## Status

Version 1.0.0 — implemented and tested locally.

The application is intended for educational pet record management and does not replace professional veterinary services.
