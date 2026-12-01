import os
import sqlite3
import uuid
from datetime import datetime, timezone
from functools import wraps
from pathlib import Path

from flask import Flask, abort, flash, jsonify, redirect, render_template, request, send_from_directory, session, url_for
from PIL import Image, UnidentifiedImageError
from werkzeug.security import check_password_hash
from werkzeug.utils import secure_filename

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "static" / "uploads"
DB_PATH = BASE_DIR / "database.db"
ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png"}
MAX_FILE_BYTES = 8 * 1024 * 1024
MAX_FILES_PER_UPLOAD = 10
SLIDE_SECONDS = 6

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "development-only-change-this")
app.config["MAX_CONTENT_LENGTH"] = MAX_FILES_PER_UPLOAD * MAX_FILE_BYTES + (1024 * 1024)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def get_db():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db():
    with get_db() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS visitors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS photos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            visitor_id INTEGER NOT NULL,
            filename TEXT NOT NULL UNIQUE,
            original_name TEXT NOT NULL,
            uploaded_at TEXT NOT NULL,
            FOREIGN KEY(visitor_id) REFERENCES visitors(id) ON DELETE CASCADE
        );
        """)
        db.commit()


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("admin_logged_in"):
            return redirect(url_for("admin_login"))
        return view(*args, **kwargs)
    return wrapped


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/upload", methods=["GET", "POST"])
def upload():
    if request.method == "GET":
        return render_template("upload.html")

    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    consent = request.form.get("consent")
    photo_files = request.files.getlist("photos")

    if not name or len(name) > 80:
        flash("Please enter a name (maximum 80 characters).", "error")
        return redirect(url_for("upload"))
    if not email or len(email) > 254 or "@" not in email:
        flash("Please enter a valid email address.", "error")
        return redirect(url_for("upload"))
    if consent != "yes":
        flash("Please provide consent before uploading photos.", "error")
        return redirect(url_for("upload"))

    photo_files = [f for f in photo_files if f and f.filename]
    if not photo_files:
        flash("Choose at least one photo.", "error")
        return redirect(url_for("upload"))
    if len(photo_files) > MAX_FILES_PER_UPLOAD:
        flash(f"You can upload up to {MAX_FILES_PER_UPLOAD} photos at a time.", "error")
        return redirect(url_for("upload"))

    saved_files = []
    try:
        with get_db() as db:
            visitor = db.execute("SELECT id FROM visitors WHERE email = ?", (email,)).fetchone()
            if visitor:
                visitor_id = visitor["id"]
                db.execute("UPDATE visitors SET name = ? WHERE id = ?", (name, visitor_id))
            else:
                cursor = db.execute(
                    "INSERT INTO visitors (name, email, created_at) VALUES (?, ?, ?)",
                    (name, email, datetime.now(timezone.utc).isoformat())
                )
                visitor_id = cursor.lastrowid

            for file in photo_files:
                if not allowed_file(file.filename):
                    raise ValueError("Only JPG, JPEG and PNG images are allowed.")
                data = file.read(MAX_FILE_BYTES + 1)
                if len(data) > MAX_FILE_BYTES:
                    raise ValueError("Each photo must be 8 MB or smaller.")
                try:
                    from io import BytesIO
                    image = Image.open(BytesIO(data))
                    image.verify()
                except (UnidentifiedImageError, OSError):
                    raise ValueError("One of the selected files is not a valid image.")
                ext = file.filename.rsplit(".", 1)[1].lower()
                safe_original = secure_filename(file.filename)[:120] or "photo"
                stored_name = f"{uuid.uuid4().hex}.{ext}"
                destination = UPLOAD_DIR / stored_name
                destination.write_bytes(data)
                saved_files.append(destination)
                db.execute(
                    "INSERT INTO photos (visitor_id, filename, original_name, uploaded_at) VALUES (?, ?, ?, ?)",
                    (visitor_id, stored_name, safe_original, datetime.now(timezone.utc).isoformat())
                )
            db.commit()
    except ValueError as error:
        for path in saved_files:
            path.unlink(missing_ok=True)
        flash(str(error), "error")
        return redirect(url_for("upload"))
    except Exception:
        for path in saved_files:
            path.unlink(missing_ok=True)
        app.logger.exception("Photo upload failed")
        flash("Upload failed. Please try again.", "error")
        return redirect(url_for("upload"))

    flash("Your photos were uploaded and added to the slideshow!", "success")
    return redirect(url_for("upload_success"))


@app.route("/success")
def upload_success():
    return render_template("success.html")


@app.route("/slideshow")
def slideshow():
    return render_template("slideshow.html", slide_seconds=SLIDE_SECONDS)


@app.route("/api/slides")
def api_slides():
    with get_db() as db:
        rows = db.execute("""
            SELECT photos.id, photos.filename, visitors.name
            FROM photos JOIN visitors ON visitors.id = photos.visitor_id
            ORDER BY photos.uploaded_at ASC, photos.id ASC
        """).fetchall()
    return jsonify([{
        "id": row["id"],
        "name": row["name"],
        "url": url_for("uploaded_file", filename=row["filename"])
    } for row in rows])


@app.route("/uploads/<path:filename>")
def uploaded_file(filename):
    # Only filenames stored in the database are served.
    with get_db() as db:
        exists = db.execute("SELECT 1 FROM photos WHERE filename = ?", (filename,)).fetchone()
    if not exists:
        abort(404)
    return send_from_directory(UPLOAD_DIR, filename)


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        password = request.form.get("password", "")
        password_hash = os.getenv("ADMIN_PASSWORD_HASH", "")
        if password_hash and check_password_hash(password_hash, password):
            session["admin_logged_in"] = True
            return redirect(url_for("admin"))
        flash("Login failed. Check your admin password and configuration.", "error")
    return render_template("admin_login.html")


@app.route("/admin/logout")
def admin_logout():
    session.clear()
    return redirect(url_for("index"))


@app.route("/admin")
@admin_required
def admin():
    with get_db() as db:
        visitors = db.execute("""
            SELECT visitors.id, visitors.name, visitors.email, visitors.created_at,
                   COUNT(photos.id) AS photo_count
            FROM visitors LEFT JOIN photos ON photos.visitor_id = visitors.id
            GROUP BY visitors.id ORDER BY visitors.created_at DESC
        """).fetchall()
        photos = db.execute("""
            SELECT photos.id, photos.filename, photos.original_name, visitors.name
            FROM photos JOIN visitors ON visitors.id = photos.visitor_id
            ORDER BY photos.uploaded_at DESC
        """).fetchall()
    return render_template("admin.html", visitors=visitors, photos=photos)


@app.route("/admin/photo/<int:photo_id>/delete", methods=["POST"])
@admin_required
def delete_photo(photo_id):
    with get_db() as db:
        photo = db.execute("SELECT filename FROM photos WHERE id = ?", (photo_id,)).fetchone()
        if photo:
            db.execute("DELETE FROM photos WHERE id = ?", (photo_id,))
            db.commit()
            (UPLOAD_DIR / photo["filename"]).unlink(missing_ok=True)
            flash("Photo deleted.", "success")
        else:
            flash("Photo not found.", "error")
    return redirect(url_for("admin"))


@app.errorhandler(413)
def too_large(_error):
    flash("Upload is too large. Please upload fewer or smaller photos.", "error")
    return redirect(url_for("upload"))


init_db()

if __name__ == "__main__":
    app.run(debug=True)
