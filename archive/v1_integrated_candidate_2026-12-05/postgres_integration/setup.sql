DROP TABLE IF EXISTS deadlock_items;
CREATE TABLE deadlock_items (id INTEGER PRIMARY KEY, value INTEGER NOT NULL);
INSERT INTO deadlock_items VALUES (1, 0), (2, 0);
