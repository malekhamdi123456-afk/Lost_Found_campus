-- Database schema for Lost and Found Campus (SQLite).
-- It is run automatically the first time the app starts,
-- or by hand with: flask --app app init-db

-- Admin accounts. Passwords are never saved as plain text, only as a hash.
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    hash TEXT NOT NULL
);

-- Categories a post can belong to (keys, electronics, ...).
CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);

-- One row per post.
-- status:  pending  -> waiting for the admin (never shown on the home page)
--          approved -> visible to everyone
--          returned -> the item went back to its owner (hidden from the home page)
CREATE TABLE IF NOT EXISTS items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    type TEXT NOT NULL CHECK (type IN ('lost', 'found')),
    name TEXT NOT NULL,
    description TEXT NOT NULL,
    category_id INTEGER NOT NULL REFERENCES categories(id),
    place TEXT NOT NULL,
    item_date TEXT NOT NULL,
    phone TEXT NOT NULL,
    photo TEXT,
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'approved', 'returned')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    moderated_by INTEGER REFERENCES users(id)
);

CREATE INDEX IF NOT EXISTS items_status ON items (status);

INSERT OR IGNORE INTO categories (name) VALUES
    ('Student card / ID'),
    ('Keys'),
    ('Electronics'),
    ('Clothing'),
    ('Bags'),
    ('Books and stationery'),
    ('Other');
