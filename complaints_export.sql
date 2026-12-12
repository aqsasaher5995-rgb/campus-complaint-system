BEGIN TRANSACTION;
CREATE TABLE categories (
    category_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    category_name TEXT UNIQUE NOT NULL
);
INSERT INTO "categories" VALUES(1,'Classroom');
INSERT INTO "categories" VALUES(2,'Laboratory');
INSERT INTO "categories" VALUES(3,'Furniture');
INSERT INTO "categories" VALUES(4,'Electricity');
INSERT INTO "categories" VALUES(5,'Internet');
CREATE TABLE complaints (
    complaint_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL,
    category_id  INTEGER NOT NULL,
    title        TEXT NOT NULL,
    description  TEXT NOT NULL,
    location     TEXT,
    status       TEXT NOT NULL DEFAULT 'Pending'
                 CHECK (status IN ('Pending','In Progress','Resolved')),
    created_at   TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id),
    FOREIGN KEY (category_id) REFERENCES categories(category_id)
);
INSERT INTO "complaints" VALUES(1,2,1,'projector not working','Multimedia projector flickering continuously and HDMI port on the podium is loose, causing display disconnection during lectures.','A-Block, Room A-104','Resolved','2026-12-12 14:44:08');
CREATE TABLE status_history (
    history_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    complaint_id INTEGER NOT NULL,
    old_status   TEXT,
    new_status   TEXT NOT NULL,
    changed_by   INTEGER NOT NULL,
    changed_at   TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (complaint_id) REFERENCES complaints(complaint_id),
    FOREIGN KEY (changed_by) REFERENCES users(user_id)
);
INSERT INTO "status_history" VALUES(1,1,'Pending','In Progress',1,'2026-12-12 14:45:32');
INSERT INTO "status_history" VALUES(2,1,'In Progress','Resolved',1,'2026-12-12 20:55:44');
CREATE TABLE users (
    user_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name   TEXT NOT NULL,
    reg_no      TEXT UNIQUE,
    email       TEXT UNIQUE NOT NULL,
    password    TEXT NOT NULL,
    role        TEXT NOT NULL CHECK (role IN ('student','admin'))
);
INSERT INTO "users" VALUES(1,'System Admin',NULL,'admin@cuisahiwal.edu.pk','scrypt:32768:8:1$EIf1DoEcQg9LbJHF$ddb03818668c1751869c969cafe5e7952b016ed3907425bbc37416ea9ac8b5a9c62a22bb07f9da1f803d68dcfd81c4b52513f9f04299dd8c801b4cbb8a0f342e','admin');
INSERT INTO "users" VALUES(2,'jim','fa23-bse-012','jim@cuisahiwal.edu.pk','scrypt:32768:8:1$Y6PrkF9SQVjrJ1qS$778b20910e887c299977862a3f588a7d698836fa586976ce3f8b620d1df078b3c11f6d1ba562c6314f53acd92a00a7956ecdeae9de6ef95816c5f6098457a13a','student');
DELETE FROM "sqlite_sequence";
INSERT INTO "sqlite_sequence" VALUES('categories',20);
INSERT INTO "sqlite_sequence" VALUES('users',2);
INSERT INTO "sqlite_sequence" VALUES('complaints',1);
INSERT INTO "sqlite_sequence" VALUES('status_history',2);
COMMIT;