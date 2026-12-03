"""Shared test setup: every test gets a fresh app with its own temporary database."""

import os
import sys

import pytest
from cs50 import SQL
from werkzeug.security import generate_password_hash

# Make app.py and helpers.py importable from the tests folder
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app  # noqa: E402


@pytest.fixture
def app(tmp_path):
    app = create_app({
        "TESTING": True,
        "DATABASE": str(tmp_path / "test.db"),
        "UPLOAD_FOLDER": str(tmp_path / "uploads"),
        "SESSION_DIR": str(tmp_path / "sessions"),
    })
    db = SQL("sqlite:///" + app.config["DATABASE"])
    db.execute("INSERT INTO users (username, hash) VALUES (?, ?)", "admin", generate_password_hash("secret123"))
    app.test_db = db
    return app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def admin(client):
    """A test client that is already logged in as the admin."""
    client.post("/login", data={"username": "admin", "password": "secret123"})
    return client


def valid_post(**changes):
    """Form data for a correct post. Tests change one field to test errors."""
    data = {
        "type": "lost",
        "name": "Blue backpack",
        "description": "Blue Nike backpack with a laptop inside",
        "category_id": "5",
        "place": "Library",
        "item_date": "2026-11-20",
        "phone": "22 333 444",
    }
    data.update(changes)
    return data
