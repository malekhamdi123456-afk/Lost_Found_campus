# LOST AND FOUND CAMPUS

A website where students of ISI Ariana post lost or found items, search them, and get them back. Every post is checked by an admin before it is shown.

Mini-project for the course *Outils de travail collaboratif (Génie logiciel)*, by Malek Hamdi, 2026.

#### Video Demo: https://youtu.be/1dlgf6ZXPug

## Description

Lost and Found Campus is a website that helps students find things they lost on campus.

If you lose something, or find something, you post it on the website with a description, the place, the date, a phone number and an optional photo. Other students can search the posts and call you.

To stop spam, every post is checked by an admin first. A post only shows on the website after the admin accepts it. When the item goes back to its owner, the admin marks it as returned and it leaves the home page.

## Project Documents

- `Cahier-des-charges-Objets-trouves-du-campus-Malek-Hamdi.pdf`: the project report (in French): requirements, UML diagrams (use cases, sequence, classes), planning and methodology (incremental model), screenshots, tests, deployment and future work.
- `Presentation-Objets-trouves-du-campus.pptx`: the slides for the class presentation.

## Technologies Used

- **Frontend:** HTML, CSS, JavaScript
- **Backend:** Python, Flask, Jinja
- **Database:** SQLite (with the CS50 `SQL` library)
- **Sessions:** Flask-Session
- **Tests:** pytest

## How to Run

You need Python 3 (tested with Python 3.13) and Git.

1. Download the project:
   ```
   git clone https://github.com/malekhamdi123456-afk/Lost_Found_campus.git
   cd Lost_Found_campus
   ```
2. (Optional but recommended) Create a virtual environment, so the packages stay inside the project:
   ```
   python -m venv .venv
   .venv\Scripts\activate        (Windows)
   source .venv/bin/activate     (Mac / Linux)
   ```
3. Install the packages: `pip install -r requirements.txt`
4. Create an admin account: `python -m flask create-admin admin` (it asks for a password twice)
5. Start the website: `python -m flask run`
6. Open the link shown in the terminal (usually `http://127.0.0.1:5000`).

On Windows, use `python -m flask ...` instead of `flask ...`, because the `flask` command is often not found.

### Why is there no database in this repository?

The file `lost_and_found.db` is not on GitHub on purpose (it is listed in `.gitignore`):

- It holds data, not code: the posts, the phone numbers people typed and the admin's password hash. Personal data should not be public.
- Everyone who installs the app should start with their own clean database.
- The database changes every time someone uses the site, so it would create a new change in Git all the time.

This is not a problem, because the app builds the database by itself. The first time you run `create-admin` or `flask run`, the app sees that `lost_and_found.db` does not exist and creates it from `schema.sql`, with the three tables and the seven categories. The home page is empty at first: you add posts with **Add Post** and approve them as the admin.

For the same reasons, the photos sent by users (`static/uploads/`) and the session files (`flask_session/`) are not on GitHub either. The folders are created when the app runs.

## How to Run the Tests

```
python -m pytest
```

There are 24 tests. Each test uses its own temporary database, so the real database is never touched.

## How It Works

The website has five pages for everyone and one page for the admin.

### Pages for everyone

- **Home:** shows all the accepted posts, newest first. Each post shows a LOST or FOUND label, the item name, the category, the place, the date and a photo if there is one. At the top there is a search bar (it searches the name, the description and the place) and filters: lost or found, category, and "since" a date.
- **Item:** the detail page of one post, with the full description and the phone number. On a phone, the number can be tapped to call.
- **Add Post:** a form with: lost or found, item name, category, description, place, date, phone number and a photo (optional, 2 MB maximum). The post does not appear right away: it waits until the admin checks it.
- **Login:** the admin types a username and a password.
- **Error page:** shown when a page does not exist.

### Page for the admin

- **Valid:** shows the posts that are waiting. For each one, the admin can:
  - **approve** it: the post goes to the Home page.
  - **reject** it: the post and its photo are deleted.

  It also shows the published posts, with a **returned to owner** button. A returned post leaves the Home page but stays in the database.

  If someone who is not logged in tries to open this page, the website sends them to the Login page. The menu only shows VALID and LOG OUT when the admin is logged in.

## Files

- `app.py`: the main Python file. It creates the app (`create_app`), has all the routes, and two terminal commands: `init-db` and `create-admin`.
- `helpers.py`: small functions used by `app.py`: `login_required`, and the checks for the form (phone number, date, photo).
- `schema.sql`: the tables of the database and the list of categories.
- `templates/`: the HTML pages.
  - `layout.html`: the base of every page. It has the title, the menu, the messages and the footer.
  - `index.html`: the Home page, with the search bar and the filters.
  - `item.html`: the detail page of one post.
  - `add_post.html`: the Add Post form.
  - `login.html`: the Login form.
  - `valide.html`: the admin page.
  - `error.html`: the error page.
- `static/style.css`: the colors and the layout. It also has a part for small screens (phones).
- `static/script.js`: the JavaScript that checks the forms before they are sent.
- `static/uploads/`: the photos sent by users.
- `tests/`: the tests.
  - `test_helpers.py`: unit tests, one function at a time.
  - `test_app.py`: functional tests, that use the website like a browser.
  - `conftest.py`: the setup shared by the tests.
- `requirements.txt`: the Python packages you need to install.
- `pytest.ini`: the test settings. It hides two harmless warnings that come from the cs50 library, which leaves a connection open on the temporary test databases.

## Database

There are three tables:

- `users`: the admin accounts (username and password hash).
- `categories`: Student card / ID, Keys, Electronics, Clothing, Bags, Books and stationery, Other.
- `items`: one row per post. The `status` column says where the post is:
  - `pending`: waiting for the admin,
  - `approved`: visible on the Home page,
  - `returned`: the item went back to its owner.

## Design Choices

**Why does the admin check every post?**
At first, I wanted posts to appear right away. But the website shows phone numbers to everyone, so people could post spam or bad things. So new posts wait, and the admin decides which ones are shown.

**Why one table with a status column?**
My first version used two tables: `items_beforvalid` for new posts and `items` for accepted ones. When I added "returned to owner", I needed a third state, and copying rows between tables would get messy. So now there is one table with a `status` column. The Home page only asks for `status = 'approved'`, so a post that was not checked still can never show by mistake. It also matches the class diagram of my design.

**Why SQLite?**
My project is small. SQLite saves everything in one file and does not need a separate server. I use `?` in my SQL queries instead of putting the user's text directly in the query. This protects the database from SQL injection.

**Why is the password hashed?**
The password is never saved as normal text. `create-admin` saves a hash made with `generate_password_hash`, and the login checks it with `check_password_hash`. Even if someone steals the database, they don't get the password.

**Why check the forms twice?**
JavaScript checks the forms in the browser, so the user sees errors right away without reloading. But JavaScript can be turned off, so `helpers.py` checks everything again on the server: required fields, length, phone format, a date that is not in the future, and the category.

**How are photos made safe?**
A photo must have an image extension, and its first bytes must really be an image (a file called `photo.jpg` could be anything). It gets a new random name, so two photos never have the same name and nobody can choose the name of a file on the server. The size is limited to 2 MB.

**How does the login stay active?**
When the admin logs in, I save their `user_id` in the session. With Flask-Session, the session data is saved on the server, and the browser only keeps a small ID in a cookie. The session ends when the browser is closed. When the admin clicks Log out, the session is cleared.

**Why a layout page?**
All pages use `layout.html`. So the title, the menu and the footer are written only once. If I change the menu, it changes on every page.

## Known Limitations

These are things I would improve with more time:

- **Phone numbers are public.** This is on purpose, so people can call each other, but a contact form would protect privacy better.
- **Users cannot edit or delete their posts.** Only the admin can change a post.
- **No protection against CSRF on the forms.** A library like Flask-WTF would add it.
- **The photos are stored on the server's disk.** For a bigger website, a storage service would be better.
