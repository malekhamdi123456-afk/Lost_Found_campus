"""Small helper functions used by app.py.

They are kept apart from the routes so they can be tested on their own
(see tests/test_helpers.py).
"""

import re
from datetime import date
from functools import wraps

from flask import redirect, session, url_for

# Photo rules
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}

# A phone number: digits and spaces, with an optional + at the start
PHONE_PATTERN = re.compile(r"^\+?[0-9 ]+$")

# Maximum length of each text field
MAX_LENGTHS = {"name": 80, "description": 500, "place": 100}


def login_required(view):
    """Send visitors who are not logged in to the login page."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        if session.get("user_id") is None:
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped


def valid_phone(phone):
    """Return True if phone looks like a phone number (8 to 15 digits)."""
    if not phone or not PHONE_PATTERN.match(phone):
        return False
    digits = phone.replace(" ", "").replace("+", "")
    return 8 <= len(digits) <= 15


def valid_date(text):
    """Return True if text is a date (YYYY-MM-DD) that is not in the future."""
    try:
        return date.fromisoformat(text) <= date.today()
    except (TypeError, ValueError):
        return False


def photo_extension(filename):
    """Return the photo's extension in lower case, or None if it is not allowed."""
    if not filename or "." not in filename:
        return None
    extension = filename.rsplit(".", 1)[1].lower()
    return extension if extension in ALLOWED_EXTENSIONS else None


def looks_like_image(head):
    """Check the first bytes of a file to make sure it really is an image.

    A file called photo.jpg could be anything, so the extension alone is not enough.
    """
    return (
        head.startswith(b"\x89PNG\r\n\x1a\n")  # PNG
        or head.startswith(b"\xff\xd8\xff")  # JPEG
        or head.startswith((b"GIF87a", b"GIF89a"))  # GIF
        or (head[:4] == b"RIFF" and head[8:12] == b"WEBP")  # WEBP
    )


def validate_item_form(form, category_ids):
    """Check the "add post" form.

    Returns (data, errors): data holds the cleaned values,
    errors is a list of messages (empty when everything is fine).
    """
    data = {
        "type": form.get("type", "").strip(),
        "name": form.get("name", "").strip(),
        "description": form.get("description", "").strip(),
        "category_id": form.get("category_id", "").strip(),
        "place": form.get("place", "").strip(),
        "item_date": form.get("item_date", "").strip(),
        "phone": form.get("phone", "").strip(),
    }
    errors = []

    if data["type"] not in ("lost", "found"):
        errors.append("Choose if the item is lost or found.")
    for field, label in (("name", "item name"), ("description", "description"), ("place", "place")):
        if not data[field]:
            errors.append(f"The {label} is required.")
        elif len(data[field]) > MAX_LENGTHS[field]:
            errors.append(f"The {label} must be at most {MAX_LENGTHS[field]} characters.")
    if not data["category_id"].isdigit() or int(data["category_id"]) not in category_ids:
        errors.append("Choose a category.")
    if not valid_date(data["item_date"]):
        errors.append("Give a valid date that is not in the future.")
    if not valid_phone(data["phone"]):
        errors.append("Give a valid phone number (8 to 15 digits).")

    return data, errors
