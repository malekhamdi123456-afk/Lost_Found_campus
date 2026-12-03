"""Unit tests: each helper function is tested on its own."""

from datetime import date, timedelta

from helpers import (looks_like_image, photo_extension, valid_date,
                     valid_phone, validate_item_form)
from conftest import valid_post

CATEGORY_IDS = {1, 2, 3, 4, 5, 6, 7}


def test_valid_phone_accepts_normal_numbers():
    assert valid_phone("22333444")
    assert valid_phone("22 333 444")
    assert valid_phone("+216 22 333 444")


def test_valid_phone_refuses_bad_numbers():
    assert not valid_phone("")
    assert not valid_phone("1234")            # too short
    assert not valid_phone("call me later")   # letters
    assert not valid_phone("1" * 16)          # too long


def test_valid_date():
    assert valid_date("2026-01-15")
    assert not valid_date((date.today() + timedelta(days=1)).isoformat())  # future
    assert not valid_date("15/01/2026")      # wrong format
    assert not valid_date("")


def test_photo_extension():
    assert photo_extension("phone.JPG") == "jpg"
    assert photo_extension("card.png") == "png"
    assert photo_extension("virus.exe") is None
    assert photo_extension("no_extension") is None


def test_looks_like_image():
    assert looks_like_image(b"\x89PNG\r\n\x1a\n" + b"\x00" * 8)
    assert looks_like_image(b"\xff\xd8\xff\xe0" + b"\x00" * 12)
    assert not looks_like_image(b"<script>alert(1)")


def test_validate_item_form_ok():
    data, errors = validate_item_form(valid_post(), CATEGORY_IDS)
    assert errors == []
    assert data["name"] == "Blue backpack"


def test_validate_item_form_finds_every_error():
    form = {"type": "stolen", "name": "", "description": "", "category_id": "99",
            "place": "", "item_date": "tomorrow", "phone": "abc"}
    data, errors = validate_item_form(form, CATEGORY_IDS)
    assert len(errors) == 7


def test_validate_item_form_text_too_long():
    data, errors = validate_item_form(valid_post(name="x" * 81), CATEGORY_IDS)
    assert errors == ["The item name must be at most 80 characters."]
