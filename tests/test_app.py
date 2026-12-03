"""Functional tests: they use the app like a browser would, page by page."""

import io
import os

from conftest import valid_post

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 100


def count(app, status=None):
    if status:
        return app.test_db.execute("SELECT COUNT(*) AS n FROM items WHERE status = ?", status)[0]["n"]
    return app.test_db.execute("SELECT COUNT(*) AS n FROM items")[0]["n"]


# ---------- Public pages ----------

def test_home_page_loads(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"No posts found." in response.data


def test_new_post_waits_for_the_admin(app, client):
    response = client.post("/add", data=valid_post(), follow_redirects=True)
    assert b"will appear after the admin checks it" in response.data
    assert count(app, "pending") == 1
    # Not visible on the home page yet
    assert b"Blue backpack" not in client.get("/").data


def test_post_with_missing_fields_is_refused(app, client):
    response = client.post("/add", data=valid_post(name="", phone="12"))
    assert response.status_code == 400
    assert b"The item name is required." in response.data
    assert b"valid phone number" in response.data
    assert count(app) == 0


def test_form_keeps_what_the_user_typed(client):
    response = client.post("/add", data=valid_post(phone="no"))
    assert b'value="Library"' in response.data


def test_photo_upload(app, client):
    data = valid_post(photo=(io.BytesIO(PNG), "backpack.png"))
    client.post("/add", data=data, content_type="multipart/form-data")
    photo = app.test_db.execute("SELECT photo FROM items")[0]["photo"]
    assert photo.endswith(".png")
    assert os.path.exists(os.path.join(app.config["UPLOAD_FOLDER"], photo))


def test_fake_image_is_refused(app, client):
    data = valid_post(photo=(io.BytesIO(b"not really an image"), "photo.png"))
    response = client.post("/add", data=data, content_type="multipart/form-data")
    assert response.status_code == 400
    assert count(app) == 0


def test_pending_post_detail_is_hidden_from_visitors(client):
    client.post("/add", data=valid_post())
    assert client.get("/item/1").status_code == 404


def test_unknown_page_gives_404(client):
    response = client.get("/item/999")
    assert response.status_code == 404
    assert b"ERROR 404" in response.data


# ---------- Admin ----------

def test_moderation_page_needs_login(client):
    response = client.get("/valid")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_wrong_password_is_refused(client):
    response = client.post("/login", data={"username": "admin", "password": "wrong"})
    assert response.status_code == 401
    assert b"Wrong username or password." in response.data


def test_password_is_saved_as_hash(app):
    stored = app.test_db.execute("SELECT hash FROM users WHERE username = 'admin'")[0]["hash"]
    assert stored != "secret123"


def test_approve_shows_post_on_home(app, client, admin):
    client.post("/add", data=valid_post())
    admin.post("/valid", data={"id": "1", "action": "approve"})
    assert count(app, "approved") == 1
    home = client.get("/").data
    assert b"Blue backpack" in home
    assert client.get("/item/1").status_code == 200


def test_reject_deletes_post_and_photo(app, client, admin):
    client.post("/add", data=valid_post(photo=(io.BytesIO(PNG), "a.png")), content_type="multipart/form-data")
    photo = app.test_db.execute("SELECT photo FROM items")[0]["photo"]
    admin.post("/valid", data={"id": "1", "action": "reject"})
    assert count(app) == 0
    assert not os.path.exists(os.path.join(app.config["UPLOAD_FOLDER"], photo))


def test_returned_post_leaves_home(app, client, admin):
    client.post("/add", data=valid_post())
    admin.post("/valid", data={"id": "1", "action": "approve"})
    admin.post("/valid", data={"id": "1", "action": "returned"})
    assert count(app, "returned") == 1
    assert b"Blue backpack" not in client.get("/").data


def test_logout(admin):
    admin.get("/logout")
    assert admin.get("/valid").status_code == 302


# ---------- Search and filters ----------

def publish(client, admin, **changes):
    client.post("/add", data=valid_post(**changes))
    item_id = admin.application.test_db.execute("SELECT MAX(id) AS id FROM items")[0]["id"]
    admin.post("/valid", data={"id": str(item_id), "action": "approve"})


def test_search_and_filters(client, admin):
    publish(client, admin, name="Blue backpack", type="lost", category_id="5", item_date="2026-11-01")
    publish(client, admin, name="House keys", type="found", category_id="2", place="Cafeteria", item_date="2026-11-20")

    assert b"House keys" in client.get("/?q=keys").data
    assert b"Blue backpack" not in client.get("/?q=keys").data
    assert b"House keys" in client.get("/?q=cafeteria").data          # search by place
    assert b"Blue backpack" not in client.get("/?type=found").data
    assert b"House keys" not in client.get("/?category=5").data
    assert b"Blue backpack" not in client.get("/?since=2026-11-10").data
