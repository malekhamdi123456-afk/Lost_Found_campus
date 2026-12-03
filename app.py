"""Lost and Found Campus: a Flask web app where students post lost or found items.

Run it with:   python -m flask run
Admin account: python -m flask create-admin
Tests:         python -m pytest
"""

import os
import sqlite3
import uuid

import click
from cachelib.file import FileSystemCache
from cs50 import SQL
from flask import (Flask, abort, flash, redirect, render_template, request,
                   session, url_for)
from flask_session import Session
from werkzeug.security import check_password_hash, generate_password_hash

from helpers import (login_required, looks_like_image, photo_extension,
                     validate_item_form)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def create_app(test_config=None):
    """Create and configure the Flask app.

    Flask finds this function by itself when you type "flask run".
    The tests call it with their own settings (a temporary database).
    """
    app = Flask(__name__)
    app.config.update(
        DATABASE=os.path.join(BASE_DIR, "lost_and_found.db"),
        UPLOAD_FOLDER=os.path.join(BASE_DIR, "static", "uploads"),
        MAX_CONTENT_LENGTH=2 * 1024 * 1024,  # photos up to 2 MB
        SESSION_PERMANENT=False,
        SESSION_DIR=os.path.join(BASE_DIR, "flask_session"),
    )
    if test_config:
        app.config.update(test_config)

    # Sessions are saved as files on the server; the browser only keeps an ID
    app.config["SESSION_TYPE"] = "cachelib"
    app.config["SESSION_CACHELIB"] = FileSystemCache(app.config["SESSION_DIR"], threshold=500)
    Session(app)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    # Create the database from schema.sql the first time the app starts
    if not os.path.exists(app.config["DATABASE"]):
        init_db(app.config["DATABASE"])
    db = SQL("sqlite:///" + app.config["DATABASE"])

    def categories():
        """All categories, used by the forms and the filters."""
        return db.execute("SELECT id, name FROM categories ORDER BY id")

    def delete_photo(filename):
        """Remove a post's photo from the uploads folder, if it has one."""
        if filename:
            path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            if os.path.exists(path):
                os.remove(path)

    # ---------- Pages for everyone ----------

    @app.route("/")
    def index():
        """Home page: approved posts, with search and filters."""
        q = request.args.get("q", "").strip()
        item_type = request.args.get("type", "")
        category_id = request.args.get("category", "")
        since = request.args.get("since", "")

        sql = ("SELECT items.*, categories.name AS category FROM items "
               "JOIN categories ON items.category_id = categories.id "
               "WHERE items.status = 'approved'")
        params = []
        if q:
            sql += " AND (items.name LIKE ? OR items.description LIKE ? OR items.place LIKE ?)"
            params += [f"%{q}%"] * 3
        if item_type in ("lost", "found"):
            sql += " AND items.type = ?"
            params.append(item_type)
        if category_id.isdigit():
            sql += " AND items.category_id = ?"
            params.append(int(category_id))
        if since:
            sql += " AND items.item_date >= ?"
            params.append(since)
        sql += " ORDER BY items.item_date DESC, items.id DESC"

        items = db.execute(sql, *params)
        filters = {"q": q, "type": item_type, "category": category_id, "since": since}
        return render_template("index.html", items=items, categories=categories(), filters=filters)

    @app.route("/item/<int:item_id>")
    def item(item_id):
        """Detail page of one post. Visitors only see approved posts."""
        rows = db.execute(
            "SELECT items.*, categories.name AS category FROM items "
            "JOIN categories ON items.category_id = categories.id WHERE items.id = ?",
            item_id,
        )
        if not rows:
            abort(404)
        post = rows[0]
        if post["status"] != "approved" and not session.get("user_id"):
            abort(404)
        return render_template("item.html", item=post)

    @app.route("/add", methods=["GET", "POST"])
    def add():
        """Form to publish a post. New posts wait for the admin (status 'pending')."""
        all_categories = categories()
        if request.method == "GET":
            return render_template("add_post.html", categories=all_categories, form={})

        data, errors = validate_item_form(request.form, {c["id"] for c in all_categories})

        # The photo is optional, but if there is one it must be a real image
        photo = request.files.get("photo")
        photo_name = None
        if photo and photo.filename:
            extension = photo_extension(photo.filename)
            if extension is None or not looks_like_image(photo.stream.read(16)):
                errors.append("The photo must be a PNG, JPG, GIF or WEBP image.")
            else:
                photo.stream.seek(0)
                photo_name = f"{uuid.uuid4().hex}.{extension}"

        if errors:
            for message in errors:
                flash(message, "error")
            return render_template("add_post.html", categories=all_categories, form=data), 400

        if photo_name:
            photo.save(os.path.join(app.config["UPLOAD_FOLDER"], photo_name))
        db.execute(
            "INSERT INTO items (type, name, description, category_id, place, item_date, phone, photo) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            data["type"], data["name"], data["description"], int(data["category_id"]),
            data["place"], data["item_date"], data["phone"], photo_name,
        )
        flash("Thank you! Your post will appear after the admin checks it.", "success")
        return redirect(url_for("index"))

    # ---------- Admin pages ----------

    @app.route("/login", methods=["GET", "POST"])
    def login():
        """Admin login. The password is checked against its hash."""
        if request.method == "GET":
            if session.get("user_id"):
                return redirect(url_for("valid"))
            return render_template("login.html")

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        users = db.execute("SELECT * FROM users WHERE username = ?", username)
        if not users or not check_password_hash(users[0]["hash"], password):
            return render_template("login.html", error="Wrong username or password."), 401

        session.clear()
        session["user_id"] = users[0]["id"]
        session["username"] = users[0]["username"]
        return redirect(url_for("valid"))

    @app.route("/logout")
    def logout():
        """Log the admin out."""
        session.clear()
        return redirect(url_for("login"))

    @app.route("/valid", methods=["GET", "POST"])
    @login_required
    def valid():
        """Moderation page: approve or reject pending posts, mark posts as returned."""
        if request.method == "POST":
            action = request.form.get("action")
            item_id = request.form.get("id", "")
            if not item_id.isdigit():
                abort(400)
            item_id = int(item_id)

            if action == "approve":
                db.execute(
                    "UPDATE items SET status = 'approved', moderated_by = ? "
                    "WHERE id = ? AND status = 'pending'",
                    session["user_id"], item_id,
                )
                flash("Post approved: it is now on the home page.", "success")
            elif action == "reject":
                rows = db.execute("SELECT photo FROM items WHERE id = ? AND status = 'pending'", item_id)
                if rows:
                    delete_photo(rows[0]["photo"])
                    db.execute("DELETE FROM items WHERE id = ?", item_id)
                flash("Post rejected and deleted.", "success")
            elif action == "returned":
                db.execute(
                    "UPDATE items SET status = 'returned', moderated_by = ? "
                    "WHERE id = ? AND status = 'approved'",
                    session["user_id"], item_id,
                )
                flash("Post marked as returned to its owner.", "success")
            else:
                abort(400)
            return redirect(url_for("valid"))

        query = ("SELECT items.*, categories.name AS category FROM items "
                 "JOIN categories ON items.category_id = categories.id "
                 "WHERE items.status = ? ORDER BY items.id DESC")
        return render_template(
            "valide.html",
            pending=db.execute(query, "pending"),
            approved=db.execute(query, "approved"),
        )

    # ---------- Errors ----------

    @app.errorhandler(404)
    def not_found(error):
        return render_template("error.html", code=404, message="This page does not exist."), 404

    @app.errorhandler(413)
    def too_large(error):
        flash("The photo is too big (2 MB maximum).", "error")
        return redirect(url_for("add"))

    # ---------- Terminal commands ----------

    @app.cli.command("init-db")
    def init_db_command():
        """Create the tables (keeps existing data)."""
        init_db(app.config["DATABASE"])
        click.echo("Database ready.")

    @app.cli.command("create-admin")
    @click.argument("username")
    @click.password_option()
    def create_admin_command(username, password):
        """Create an admin account, or change its password if it exists."""
        hashed = generate_password_hash(password)
        if db.execute("SELECT id FROM users WHERE username = ?", username):
            db.execute("UPDATE users SET hash = ? WHERE username = ?", hashed, username)
            click.echo(f"Password changed for {username}.")
        else:
            db.execute("INSERT INTO users (username, hash) VALUES (?, ?)", username, hashed)
            click.echo(f"Admin {username} created.")

    return app


def init_db(path):
    """Run schema.sql on the database file (creates the file if needed)."""
    with open(os.path.join(BASE_DIR, "schema.sql"), encoding="utf-8") as file:
        schema = file.read()
    connection = sqlite3.connect(path)
    connection.executescript(schema)
    connection.commit()
    connection.close()
