from flask import (
    Flask, request, render_template_string, redirect, url_for,
    session, flash, send_from_directory, abort
)
from werkzeug.utils import secure_filename
from functools import wraps
from pathlib import Path
import os
import sqlite3
import uuid

# ---------------------------------------------------------
# MAPLE & CO. - Dark Liquid Glass Flask Website
# ---------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
# Railway Volume mount path is provided automatically when a volume is attached.
DATA_DIR = Path(os.environ.get("RAILWAY_VOLUME_MOUNT_PATH", str(BASE_DIR)))
DATA_DIR.mkdir(parents=True, exist_ok=True)
UPLOAD_FOLDER = DATA_DIR / "uploads"
DATABASE = DATA_DIR / "maple_shop.db"
UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "local-development-secret-change-on-railway")
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.environ.get("COOKIE_SECURE", "true").lower() == "true"

# Demo credentials. Set ADMIN_USERNAME and ADMIN_PASSWORD in your
# hosting environment before publishing this website.
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "1234")

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}
app.config["MAX_CONTENT_LENGTH"] = 32 * 1024 * 1024  # 32 MB per request


def db():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    with db() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS shop (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                name TEXT NOT NULL,
                address TEXT NOT NULL,
                phone TEXT NOT NULL,
                hours TEXT NOT NULL,
                description TEXT NOT NULL
            )
        """)
        con.execute("""
            CREATE TABLE IF NOT EXISTS photos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                caption TEXT DEFAULT '',
                uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        con.execute("""
            INSERT OR IGNORE INTO shop
            (id, name, address, phone, hours, description)
            VALUES (1, ?, ?, ?, ?, ?)
        """, (
            "Maple & Co.",
            "123 Elm Street, Portland, OR 97204",
            "(503) 555-0198",
            "Mon–Fri 7am–5pm · Sat–Sun 8am–4pm",
            "Handcrafted coffee, fresh pastries, and a welcoming place for our community."
        ))


def get_shop():
    with db() as con:
        return con.execute("SELECT * FROM shop WHERE id=1").fetchone()


def get_photos():
    with db() as con:
        return con.execute(
            "SELECT * FROM photos ORDER BY id DESC"
        ).fetchall()


def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


def admin_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if not session.get("admin_logged_in"):
            return redirect(url_for("login"))
        return function(*args, **kwargs)
    return wrapper


# Shared page layout and styling
BASE = r"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{ shop.name }} | Coffee & Co.</title>
<style>
:root {
  --bg:#090e0c; --panel:rgba(255,255,255,.075);
  --line:rgba(255,255,255,.13); --text:#f4f5f1;
  --muted:#b9c2ba; --green:#9ab99f; --green2:#6f9278;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{
  margin:0; color:var(--text); font-family:Arial,Helvetica,sans-serif;
  background:
    radial-gradient(ellipse at 15% 5%,rgba(91,133,101,.22),transparent 35%),
    radial-gradient(ellipse at 90% 35%,rgba(126,105,76,.15),transparent 35%),
    linear-gradient(145deg,#080c0b,#141b17 55%,#090e0c);
  min-height:100vh;
}
a{color:inherit;text-decoration:none}
.container{width:min(1180px,92%);margin:auto}
.nav{
  position:sticky;top:12px;z-index:20;margin:14px auto 0;
  width:min(1180px,94%);display:flex;align-items:center;
  justify-content:space-between;gap:18px;padding:14px 22px;
  border:1px solid var(--line);border-radius:20px;
  background:rgba(20,27,23,.76);backdrop-filter:blur(22px);
  -webkit-backdrop-filter:blur(22px);
  box-shadow:0 12px 40px rgba(0,0,0,.25);
}
.brand{font-size:24px;font-weight:800;letter-spacing:-.7px}
.brand span{color:var(--green)}
.navlinks{display:flex;align-items:center;gap:22px;flex-wrap:wrap}
.navlinks a{color:#dce2dc;font-weight:600;font-size:14px}
.navlinks a:hover{color:var(--green)}
.btn{
  display:inline-block;border:1px solid rgba(255,255,255,.2);
  border-radius:12px;padding:12px 19px;background:rgba(255,255,255,.08);
  color:white;font-weight:700;cursor:pointer;transition:.2s;
}
.btn:hover{transform:translateY(-2px);background:rgba(255,255,255,.15)}
.btn.primary{background:linear-gradient(135deg,#a9c6ad,#72957b);color:#101710;border:0}
.btn.danger{background:rgba(190,75,75,.18);border-color:rgba(255,100,100,.3)}
.hero{
  min-height:390px;margin:22px auto 30px;border-radius:26px;overflow:hidden;
  position:relative;display:flex;align-items:center;padding:55px;
  border:1px solid var(--line);
  background:
    linear-gradient(90deg,rgba(4,8,6,.92),rgba(4,8,6,.67) 48%,rgba(4,8,6,.12)),
    url("https://images.unsplash.com/photo-1445116572660-236099ec97a0?auto=format&fit=crop&w=1800&q=85") center/cover;
  box-shadow:0 25px 65px rgba(0,0,0,.3);
}
.hero-content{max-width:590px}
.eyebrow{color:#b6d1b9;text-transform:uppercase;letter-spacing:3px;font-size:12px;font-weight:700}
h1{font-size:clamp(38px,6vw,66px);line-height:1.04;margin:14px 0}
.hero p{color:#e0e5df;line-height:1.7;max-width:540px}
.section-title{text-align:center;font-size:32px;margin:45px 0 24px}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:18px}
.glass{
  background:var(--panel);border:1px solid var(--line);border-radius:22px;
  backdrop-filter:blur(18px);-webkit-backdrop-filter:blur(18px);
  box-shadow:0 18px 45px rgba(0,0,0,.18);
}
.feature{padding:27px;text-align:center}
.icon{
  width:52px;height:52px;margin:0 auto 15px;border-radius:50%;
  display:grid;place-items:center;background:rgba(155,190,160,.18);
  color:#c3ddc7;font-size:24px
}
.feature h3{margin:8px 0}
.feature p,.muted{color:var(--muted);line-height:1.6}
.shop-card{margin:30px 0 45px;padding:28px;display:grid;grid-template-columns:1fr 1fr;gap:25px;align-items:center}
.shop-card h2{font-size:30px;margin:0 0 18px}
.info{margin:13px 0;color:#e2e7e2;line-height:1.5}
.shop-photo{width:100%;height:240px;object-fit:cover;border-radius:16px;border:1px solid var(--line)}
.gallery{display:grid;grid-template-columns:repeat(3,1fr);gap:18px;margin-bottom:55px}
.photo-card{overflow:hidden}
.photo-card img{width:100%;height:230px;object-fit:cover;display:block}
.caption{padding:13px 15px;color:#e8eee8}
.empty{padding:45px;text-align:center;color:var(--muted)}
.footer{margin-top:45px;padding:25px 0;border-top:1px solid var(--line);color:#aeb8b0;font-size:13px}
.footer-inner{display:flex;justify-content:space-between;gap:15px;flex-wrap:wrap}
.form-wrap{width:min(720px,92%);margin:45px auto;padding:30px}
.form-wrap h1{font-size:32px}
label{display:block;margin:16px 0 7px;color:#dce5dd;font-weight:700}
input,textarea{
  width:100%;padding:13px 14px;border-radius:11px;
  border:1px solid rgba(255,255,255,.16);background:rgba(0,0,0,.25);
  color:white;font:inherit;outline:none
}
input:focus,textarea:focus{border-color:#9ab99f}
textarea{min-height:90px;resize:vertical}
input[type=file]{padding:10px}
.form-grid{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.flash{padding:13px 16px;border-radius:12px;margin:15px 0;background:rgba(150,190,155,.15);border:1px solid var(--line)}
.admin-nav{display:flex;gap:10px;flex-wrap:wrap;margin:20px 0}
.admin-photo{display:flex;gap:15px;align-items:center;padding:12px;margin:12px 0}
.admin-photo img{width:110px;height:80px;object-fit:cover;border-radius:10px}
.admin-photo form{margin-left:auto}
.small{font-size:13px;color:var(--muted)}
@media(max-width:760px){
 .nav{align-items:flex-start;flex-direction:column}
 .navlinks{gap:14px}
 .hero{padding:30px;min-height:360px}
 .grid,.gallery{grid-template-columns:1fr}
 .shop-card{grid-template-columns:1fr}
 .form-grid{grid-template-columns:1fr}
 .admin-photo{align-items:flex-start;flex-wrap:wrap}
 .admin-photo form{margin-left:0}
}
</style>
</head>
<body>
<header class="nav">
  <a class="brand" href="/">{{ shop.name }}<span> ●</span></a>
  <nav class="navlinks">
    <a href="/">Home</a><a href="/gallery">Photos</a>
    <a href="/#about">About</a><a href="/#contact">Contact</a>
    {% if session.get('admin_logged_in') %}
      <a class="btn primary" href="/admin">Management</a>
    {% else %}
      <a class="btn primary" href="/login">Admin Login</a>
    {% endif %}
  </nav>
</header>
<main class="container">
{% with messages = get_flashed_messages() %}
  {% for message in messages %}<div class="flash">{{ message }}</div>{% endfor %}
{% endwith %}
{{ content|safe }}
</main>
<footer class="footer">
 <div class="container footer-inner">
  <span>© 2026 {{ shop.name }} · All rights reserved.</span>
  <span>Freshly roasted · Locally loved</span>
 </div>
</footer>
</body></html>
"""


def page(content, **context):
    # The inner page templates (HOME, GALLERY, ADMIN, LOGIN) also use
    # {{ shop.* }}, so pass the shop record into BOTH template renders.
    shop = get_shop()
    context.setdefault("shop", shop)
    inner_content = render_template_string(content, **context)
    return render_template_string(BASE, shop=shop, content=inner_content)


HOME = r"""
<section class="hero">
 <div class="hero-content">
  <div class="eyebrow">Coffee · Pastries · Community</div>
  <h1>Freshly Roasted.<br>Locally Loved.</h1>
  <p>{{ shop.description }}</p>
  <a class="btn primary" href="/gallery">Explore Photos</a>
  <a class="btn" href="#contact">Visit Us</a>
 </div>
</section>

<h2 class="section-title" id="about">Why Choose {{ shop.name }}?</h2>
<section class="grid">
 <article class="glass feature"><div class="icon">◉</div><h3>Small Batch Roasted</h3>
  <p>We focus on quality, flavor, and freshness in every cup.</p></article>
 <article class="glass feature"><div class="icon">♧</div><h3>House-Made Treats</h3>
  <p>Enjoy freshly prepared pastries and delicious daily favorites.</p></article>
 <article class="glass feature"><div class="icon">♡</div><h3>Community Focused</h3>
  <p>A welcoming space for neighbors, friends, and coffee lovers.</p></article>
</section>

<section class="glass shop-card" id="contact">
 <div>
  <h2>Visit Our Shop</h2>
  <div class="info">⌖ &nbsp; {{ shop.address }}</div>
  <div class="info">☎ &nbsp; {{ shop.phone }}</div>
  <div class="info">◷ &nbsp; {{ shop.hours }}</div>
  <a class="btn" href="/gallery">View Photo Gallery</a>
 </div>
 {% if photos %}
  <img class="shop-photo" src="{{ url_for('uploaded_file', filename=photos[0].filename) }}" alt="Shop photo">
 {% else %}
  <div class="shop-photo" style="display:grid;place-items:center;color:#b9c2ba">Add your shop photos in Management</div>
 {% endif %}
</section>
"""


GALLERY = r"""
<h1 style="text-align:center;margin-top:45px">Our Photo Gallery</h1>
<p class="muted" style="text-align:center">A collection of our shop, coffee, pastries, and community.</p>
{% if photos %}
 <section class="gallery">
 {% for photo in photos %}
  <article class="glass photo-card">
   <img src="{{ url_for('uploaded_file', filename=photo.filename) }}" alt="{{ photo.caption or 'Shop photo' }}">
   {% if photo.caption %}<div class="caption">{{ photo.caption }}</div>{% endif %}
  </article>
 {% endfor %}
 </section>
{% else %}
 <div class="glass empty">No photos have been uploaded yet.</div>
{% endif %}
"""


LOGIN = r"""
<section class="glass form-wrap">
 <h1>Admin Login</h1><p class="muted">Sign in to manage your shop website.</p>
 <form method="post">
  <label>Username</label><input name="username" required autocomplete="username">
  <label>Password</label><input name="password" type="password" required autocomplete="current-password">
  <br><br><button class="btn primary" type="submit">Login</button>
 </form>
 <p class="small">Demo login: admin / 1234. Change these before publishing.</p>
</section>
"""


ADMIN = r"""
<h1 style="margin-top:40px">Website Management</h1>
<p class="muted">Update your shop details and manage your photo gallery.</p>
<div class="admin-nav">
 <a class="btn" href="/">View Website</a>
 <a class="btn" href="/gallery">View Gallery</a>
 <a class="btn danger" href="/logout">Logout</a>
</div>

<section class="glass form-wrap" style="width:100%;margin:20px 0">
 <h2>Shop Details Management</h2>
 <form method="post" action="/update-details">
  <label>Shop Name</label><input name="name" value="{{ shop.name }}" required>
  <label>Address</label><input name="address" value="{{ shop.address }}" required>
  <label>Phone Number</label><input name="phone" value="{{ shop.phone }}" required>
  <label>Opening Hours</label><input name="hours" value="{{ shop.hours }}" required>
  <label>About / Description</label><textarea name="description">{{ shop.description }}</textarea>
  <br><br><button class="btn primary">Save Shop Details</button>
 </form>
</section>

<section class="glass form-wrap" style="width:100%;margin:20px 0">
 <h2>Photo Management</h2>
 <p class="muted">Select multiple photos in one upload. You can add more photos whenever you want. JPG, JPEG, PNG, WEBP and GIF are supported.</p>
 <form method="post" action="/upload-photos" enctype="multipart/form-data">
  <label>Select Photos</label>
  <input type="file" name="photos" accept="image/png,image/jpeg,image/webp,image/gif" multiple required>
  <label>Caption (optional, used for all selected photos)</label>
  <input name="caption" placeholder="e.g. Fresh pastries">
  <br><br><button class="btn primary">Upload Photos</button>
 </form>
 <h3 style="margin-top:35px">Uploaded Photos ({{ photos|length }})</h3>
 {% if photos %}
  {% for photo in photos %}
   <div class="glass admin-photo">
    <img src="{{ url_for('uploaded_file', filename=photo.filename) }}" alt="Uploaded photo">
    <div><b>{{ photo.caption or 'Shop photo' }}</b><div class="small">{{ photo.filename }}</div></div>
    <form method="post" action="/delete-photo/{{ photo.id }}" onsubmit="return confirm('Delete this photo?')">
     <button class="btn danger" type="submit">Delete</button>
    </form>
   </div>
  {% endfor %}
 {% else %}
  <p class="muted">No uploaded photos yet.</p>
 {% endif %}
</section>
"""


@app.route("/")
def home():
    return page(HOME, photos=get_photos())


@app.route("/gallery")
def gallery():
    return page(GALLERY, photos=get_photos())


@app.route("/uploads/<path:filename>")
def uploaded_file(filename):
    # Only serve files from the dedicated upload folder.
    return send_from_directory(UPLOAD_FOLDER, filename)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session.clear()
            session["admin_logged_in"] = True
            flash("Welcome to the management panel.")
            return redirect(url_for("admin"))
        flash("Incorrect username or password.")
        return redirect(url_for("login"))
    return page(LOGIN)


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.")
    return redirect(url_for("home"))


@app.route("/admin")
@admin_required
def admin():
    return page(ADMIN, photos=get_photos())


@app.route("/update-details", methods=["POST"])
@admin_required
def update_details():
    values = (
        request.form.get("name", "").strip(),
        request.form.get("address", "").strip(),
        request.form.get("phone", "").strip(),
        request.form.get("hours", "").strip(),
        request.form.get("description", "").strip()
    )
    if not all(values[:4]):
        flash("Please complete the shop name, address, phone number, and hours.")
        return redirect(url_for("admin"))

    with db() as con:
        con.execute("""
            UPDATE shop SET name=?, address=?, phone=?, hours=?, description=?
            WHERE id=1
        """, values)
    flash("Shop details updated successfully.")
    return redirect(url_for("admin"))


@app.route("/upload-photos", methods=["POST"])
@admin_required
def upload_photos():
    files = request.files.getlist("photos")
    caption = request.form.get("caption", "").strip()
    saved_count = 0

    for photo in files:
        if not photo or not photo.filename:
            continue
        if not allowed_file(photo.filename):
            continue

        safe_name = secure_filename(photo.filename)
        extension = Path(safe_name).suffix.lower()
        unique_name = f"{uuid.uuid4().hex}{extension}"
        photo.save(UPLOAD_FOLDER / unique_name)

        with db() as con:
            con.execute(
                "INSERT INTO photos (filename, caption) VALUES (?, ?)",
                (unique_name, caption)
            )
        saved_count += 1

    if saved_count:
        flash(f"Uploaded {saved_count} photo(s) successfully.")
    else:
        flash("No valid image files were uploaded.")
    return redirect(url_for("admin"))


@app.route("/delete-photo/<int:photo_id>", methods=["POST"])
@admin_required
def delete_photo(photo_id):
    with db() as con:
        photo = con.execute(
            "SELECT filename FROM photos WHERE id=?", (photo_id,)
        ).fetchone()
        if photo:
            con.execute("DELETE FROM photos WHERE id=?", (photo_id,))

    if photo:
        path = UPLOAD_FOLDER / photo["filename"]
        if path.is_file():
            path.unlink()
        flash("Photo deleted.")
    else:
        flash("Photo not found.")
    return redirect(url_for("admin"))


@app.errorhandler(413)
def too_large(_error):
    return "Upload too large. Please upload smaller images (maximum 32 MB per request).", 413


init_db()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
