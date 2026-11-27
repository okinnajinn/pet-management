PRAGMA foreign_keys = ON;


 CREATE TABLE Users (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      login TEXT NOT NULL UNIQUE CHECK(length(trim(login)) > 0),
      password_hash TEXT NOT NULL CHECK(length(trim(password_hash)) > 0),
      role TEXT NOT NULL CHECK(role IN ('admin','owner','vet')),
      full_name TEXT NOT NULL CHECK(length(trim(full_name)) > 0),
      phone TEXT,
      email TEXT,
      is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0,1)),
      created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
 );


 CREATE TABLE Species (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      name TEXT NOT NULL UNIQUE CHECK(length(trim(name)) > 0)
 );


 CREATE TABLE Breeds (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      species_id INTEGER NOT NULL REFERENCES Species(id),
      name TEXT NOT NULL CHECK(length(trim(name)) > 0),
      UNIQUE(species_id, name),
      UNIQUE(id, species_id)
 );


 CREATE TABLE Pets (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      owner_id INTEGER NOT NULL REFERENCES Users(id),
      species_id INTEGER NOT NULL REFERENCES Species(id),


     breed_id INTEGER,
     name TEXT NOT NULL CHECK(length(trim(name)) > 0),
     sex TEXT NOT NULL CHECK(sex IN ('male','female','unknown')),
     birth_date TEXT CHECK(birth_date IS NULL OR (date(birth_date,'+0 days') IS
         birth_date)),
     microchip TEXT UNIQUE CHECK(microchip IS NULL OR length(trim(microchip)) >
         0),
     is_archived INTEGER NOT NULL DEFAULT 0 CHECK(is_archived IN (0,1)),
     FOREIGN KEY(breed_id, species_id) REFERENCES Breeds(id, species_id)
);


CREATE TABLE Vet_Access (
     id INTEGER PRIMARY KEY AUTOINCREMENT,
     vet_id INTEGER NOT NULL REFERENCES Users(id),
     pet_id INTEGER NOT NULL REFERENCES Pets(id),
     UNIQUE(vet_id, pet_id)
);


CREATE TABLE Vet_Events (
     id INTEGER PRIMARY KEY AUTOINCREMENT,
     pet_id INTEGER NOT NULL REFERENCES Pets(id),
     vet_id INTEGER NOT NULL REFERENCES Users(id),
     event_type TEXT NOT NULL CHECK(event_type IN ('exam','vaccination')),
     event_date TEXT NOT NULL CHECK(date(event_date,'+0 days') IS event_date),
     comment TEXT NOT NULL,
     vaccine_name TEXT,
     next_date TEXT CHECK(next_date IS NULL OR (date(next_date,'+0 days') IS
         next_date AND next_date >= event_date)),
     CHECK((event_type = 'vaccination' AND vaccine_name IS NOT NULL AND
         length(trim(vaccine_name)) > 0) OR (event_type = 'exam' AND
         vaccine_name IS NULL))
);


CREATE TABLE Event_History (
     id INTEGER PRIMARY KEY AUTOINCREMENT,


     event_id INTEGER NOT NULL REFERENCES Vet_Events(id),
     old_event_type TEXT NOT NULL,
     old_event_date TEXT NOT NULL,
     old_comment TEXT NOT NULL,
     old_vaccine_name TEXT,
     old_next_date TEXT,
     changed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);


CREATE TABLE Error_Log (
     id INTEGER PRIMARY KEY AUTOINCREMENT,
     user_id INTEGER REFERENCES Users(id),
     module TEXT NOT NULL,
     message TEXT NOT NULL,
     created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);


CREATE TRIGGER trg_pets_insert
BEFORE INSERT ON Pets
WHEN NOT EXISTS (SELECT 1 FROM Users WHERE id=NEW.owner_id AND role='owner')
         OR NEW.birth_date > date('now')
BEGIN
     SELECT RAISE(ABORT, 'Invalid owner or birth date');
END;


CREATE TRIGGER trg_vet_access_insert
BEFORE INSERT ON Vet_Access
WHEN NOT EXISTS (SELECT 1 FROM Users WHERE id=NEW.vet_id AND role='vet')
BEGIN
     SELECT RAISE(ABORT, 'Invalid veterinarian');
END;


CREATE TRIGGER trg_vet_events_insert
BEFORE INSERT ON Vet_Events
WHEN NOT EXISTS (SELECT 1 FROM Users WHERE id=NEW.vet_id AND role='vet') OR


        NEW.event_date > date('now') OR NOT EXISTS (SELECT 1 FROM Vet_Access
        WHERE vet_id=NEW.vet_id AND pet_id=NEW.pet_id) OR EXISTS (SELECT 1
        FROM Pets WHERE id=NEW.pet_id AND (is_archived=1 OR NEW.event_date <
        birth_date))
BEGIN
    SELECT RAISE(ABORT, 'Invalid event or access');
END;


CREATE TRIGGER trg_pets_update
BEFORE UPDATE ON Pets
WHEN NOT EXISTS (SELECT 1 FROM Users WHERE id=NEW.owner_id AND role='owner')
        OR NEW.birth_date > date('now')
BEGIN
    SELECT RAISE(ABORT, 'Invalid owner or birth date');
END;


CREATE TRIGGER trg_vet_access_update
BEFORE UPDATE ON Vet_Access
WHEN NOT EXISTS (SELECT 1 FROM Users WHERE id=NEW.vet_id AND role='vet')
BEGIN
    SELECT RAISE(ABORT, 'Invalid veterinarian');
END;


CREATE TRIGGER trg_vet_events_update
BEFORE UPDATE ON Vet_Events
WHEN NOT EXISTS (SELECT 1 FROM Users WHERE id=NEW.vet_id AND role='vet') OR
        NEW.event_date > date('now') OR NOT EXISTS (SELECT 1 FROM Vet_Access
        WHERE vet_id=NEW.vet_id AND pet_id=NEW.pet_id) OR EXISTS (SELECT 1
        FROM Pets WHERE id=NEW.pet_id AND (is_archived=1 OR NEW.event_date <
        birth_date))
BEGIN
    SELECT RAISE(ABORT, 'Invalid event or access');
END;


CREATE TRIGGER trg_users_role


BEFORE UPDATE OF role ON Users
WHEN NEW.role <> OLD.role AND (
    EXISTS (SELECT 1 FROM Pets WHERE owner_id=OLD.id)
    OR EXISTS (SELECT 1 FROM Vet_Access WHERE vet_id=OLD.id)
    OR EXISTS (SELECT 1 FROM Vet_Events WHERE vet_id=OLD.id))
BEGIN
    SELECT RAISE(ABORT, 'Role is in use');
END;


CREATE TRIGGER trg_event_history
BEFORE UPDATE ON Vet_Events
BEGIN
    SELECT CASE WHEN NEW.vet_id <> OLD.vet_id
        OR NEW.pet_id <> OLD.pet_id OR NEW.id <> OLD.id
        THEN RAISE(ABORT, 'Event identity is immutable') END;
    INSERT INTO Event_History(event_id, old_event_type,
        old_event_date, old_comment, old_vaccine_name, old_next_date)
    VALUES(OLD.id, OLD.event_type, OLD.event_date,
        OLD.comment, OLD.vaccine_name, OLD.next_date);
END;


CREATE TRIGGER trg_pet_birth_history
BEFORE UPDATE OF birth_date ON Pets
WHEN EXISTS (SELECT 1 FROM Vet_Events
    WHERE pet_id=OLD.id AND event_date < NEW.birth_date)
BEGIN
    SELECT RAISE(ABORT, 'Birth date conflicts with history');
END;


CREATE INDEX idx_pets_owner_id ON Pets(owner_id, is_archived);


CREATE INDEX idx_pets_species_id ON Pets(species_id, breed_id);


CREATE INDEX idx_pets_name ON Pets(name);


 CREATE INDEX idx_vet_events_pet_id ON Vet_Events(pet_id, event_date);


 CREATE INDEX idx_vet_events_vet_id ON Vet_Events(vet_id);


 CREATE INDEX idx_vet_access_pet_id ON Vet_Access(pet_id);


 CREATE INDEX idx_event_history_event_id ON Event_History(event_id);


 CREATE INDEX idx_error_log_created_at ON Error_Log(created_at);
