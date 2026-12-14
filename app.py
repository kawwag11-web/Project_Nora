from flask import (
    Flask, request, redirect, url_for, session, flash,
    render_template_string, send_from_directory, abort
)
from werkzeug.utils import secure_filename
from functools import wraps
from contextlib import contextmanager
from pathlib import Path
import os
import sqlite3
import uuid

# ============================================================
# SOCIETY GALLERY SERVER
# Flask app.py only - Railway compatible
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

# If a Railway Volume is mounted at /data, use it automatically.
# For local testing, data is stored beside app.py.
DATA_DIR = Path(os.environ.get("RAILWAY_VOLUME_MOUNT_PATH", str(BASE_DIR)))
DATA_DIR.mkdir(parents=True, exist_ok=True)

UPLOAD_FOLDER = DATA_DIR / "uploads"
DATABASE = DATA_DIR / "society_gallery.db"
UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)

app = Flask(__name__)
app.secret_key = os.environ.get(
    "SECRET_KEY", "change-this-secret-before-publishing"
)
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024 * 1024  # 64 MB per request
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = (
    os.environ.get("COOKIE_SECURE", "true").lower() == "true"
)

# Set these in Railway Variables before making the website public.
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "1234")

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp", "gif"}


@contextmanager
def database():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def init_database():
    with database() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS society (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                name TEXT NOT NULL,
                address TEXT NOT NULL DEFAULT '',
                phone TEXT NOT NULL DEFAULT '',
                president TEXT NOT NULL DEFAULT '',
                secretary TEXT NOT NULL DEFAULT '',
                established TEXT NOT NULL DEFAULT '',
                about TEXT NOT NULL DEFAULT '',
                email TEXT NOT NULL DEFAULT '',
                logo TEXT NOT NULL DEFAULT ''
            )
        """)

        con.execute("""
            CREATE TABLE IF NOT EXISTS photos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                caption TEXT NOT NULL DEFAULT '',
                category TEXT NOT NULL DEFAULT 'General',
                uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        con.execute("""
            INSERT OR IGNORE INTO society
            (id, name, address, phone, president, secretary,
             established, about, email, logo)
            VALUES (1, 'Your Society', '', '', '', '', '', 
                    'Welcome to our society website. Update these details from the Admin Panel.',
                    '', '')
        """)


def get_society():
    with database() as con:
        return con.execute(
            "SELECT * FROM society WHERE id = 1"
        ).fetchone()


def get_photos(category=None):
    with database() as con:
        if category and category != "All":
            return con.execute(
                "SELECT * FROM photos WHERE category=? ORDER BY id DESC",
                (category,)
            ).fetchall()
        return con.execute(
            "SELECT * FROM photos ORDER BY id DESC"
        ).fetchall()


def get_categories():
    with database() as con:
        rows = con.execute(
            "SELECT DISTINCT category FROM photos ORDER BY category"
        ).fetchall()
        return [row["category"] for row in rows]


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


# ------------------------------------------------------------
# DARK LIQUID GLASS DESIGN
# ------------------------------------------------------------

LAYOUT = r"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{ society.name }} | Society Gallery</title>
<style>
:root {
  --bg:#080d0b;
  --panel:rgba(255,255,255,.075);
  --line:rgba(255,255,255,.14);
  --text:#f3f6f2;
  --muted:#b5c0b7;
  --green:#a6c6aa;
  --green-dark:#71977a;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{
  margin:0;min-height:100vh;color:var(--text);
  font-family:Arial,Helvetica,sans-serif;
  background:
    radial-gradient(ellipse at 12% 4%,rgba(93,145,105,.23),transparent 35%),
    radial-gradient(ellipse at 88% 34%,rgba(111,129,105,.15),transparent 38%),
    linear-gradient(145deg,#070b09,#141d17 55%,#080d0b);
}
a{color:inherit;text-decoration:none}
.container{width:min(1160px,92%);margin:auto}
.glass{
  background:var(--panel);
  border:1px solid var(--line);
  border-radius:22px;
  backdrop-filter:blur(20px);
  -webkit-backdrop-filter:blur(20px);
  box-shadow:0 18px 50px rgba(0,0,0,.22);
}
.nav{
  position:sticky;top:10px;z-index:10;
  width:min(1160px,94%);margin:12px auto 0;
  padding:14px 20px;border:1px solid var(--line);
  border-radius:19px;background:rgba(16,24,19,.82);
  backdrop-filter:blur(22px);-webkit-backdrop-filter:blur(22px);
  display:flex;align-items:center;justify-content:space-between;
  gap:16px;box-shadow:0 12px 35px rgba(0,0,0,.25);
}
.brand{font-size:22px;font-weight:800;letter-spacing:-.5px}
.brand-mark{color:var(--green)}
.navlinks{display:flex;gap:17px;align-items:center;flex-wrap:wrap}
.navlinks a{font-size:14px;font-weight:700;color:#e0e8e1}
.navlinks a:hover{color:var(--green)}
.btn{
  display:inline-block;padding:12px 18px;border-radius:12px;
  border:1px solid var(--line);background:rgba(255,255,255,.08);
  color:white;font-weight:700;cursor:pointer;font-size:14px;
  transition:transform .2s,background .2s;
}
.btn:hover{transform:translateY(-2px);background:rgba(255,255,255,.15)}
.btn.primary{background:linear-gradient(135deg,#b4d0b7,#789d80);color:#101710;border:0}
.btn.danger{background:rgba(180,65,65,.17);border-color:rgba(255,100,100,.3)}
.hero{
  margin:22px 0 30px;min-height:390px;padding:48px;
  display:flex;align-items:center;position:relative;overflow:hidden;
  background:
    linear-gradient(90deg,rgba(3,8,5,.92),rgba(3,8,5,.68),rgba(3,8,5,.22)),
    radial-gradient(ellipse at 78% 25%,rgba(154,190,153,.24),transparent 38%),
    linear-gradient(135deg,#27392d,#101813 60%,#354335);
}
.hero-content{max-width:680px}
.eyebrow{color:#b9d5bc;font-size:12px;font-weight:800;letter-spacing:3px;text-transform:uppercase}
h1{font-size:clamp(38px,6vw,66px);line-height:1.06;margin:14px 0}
.hero p{color:#d9e2da;line-height:1.75;max-width:620px}
.section-title{text-align:center;font-size:32px;margin:44px 0 22px}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:17px}
.feature{padding:25px;text-align:center}
.icon{
  width:52px;height:52px;margin:0 auto 13px;border-radius:50%;
  display:grid;place-items:center;background:rgba(166,198,170,.17);
  color:#c4e0c7;font-size:23px
}
.feature h3{margin:8px 0}
.muted{color:var(--muted);line-height:1.65}
.details{margin:28px 0;padding:28px}
.details h2{margin-top:0}
.detail-row{padding:10px 0;border-bottom:1px solid rgba(255,255,255,.08);color:#e0e8e1}
.detail-row:last-child{border:0}
.gallery{display:grid;grid-template-columns:repeat(3,1fr);gap:17px;margin:25px 0 50px}
.photo-card{overflow:hidden}
.photo-card img{width:100%;height:235px;object-fit:cover;display:block;cursor:pointer}
.photo-caption{padding:13px 15px}
.photo-caption strong{display:block}
.photo-caption small{color:var(--muted)}
.empty{padding:45px;text-align:center;color:var(--muted)}
.form-wrap{width:min(760px,100%);margin:28px auto;padding:28px}
label{display:block;margin:15px 0 7px;font-weight:700;color:#dce7de}
input,textarea,select{
  width:100%;padding:13px 14px;border-radius:11px;
  border:1px solid rgba(255,255,255,.17);
  background:rgba(0,0,0,.25);color:#fff;font:inherit;outline:none;
}
select option{background:#172019;color:#fff}
input:focus,textarea:focus,select:focus{border-color:var(--green)}
textarea{min-height:100px;resize:vertical}
input[type=file]{padding:10px}
.form-grid{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.flash{margin:16px 0;padding:13px 16px;border:1px solid var(--line);border-radius:12px;background:rgba(150,190,155,.15)}
.admin-nav{display:flex;gap:10px;flex-wrap:wrap;margin:18px 0}
.admin-photo{display:flex;align-items:center;gap:14px;padding:12px;margin:12px 0}
.admin-photo img{width:105px;height:78px;object-fit:cover;border-radius:10px}
.admin-photo form{margin-left:auto}
.small{font-size:12px;color:var(--muted);overflow-wrap:anywhere}
.footer{margin-top:45px;border-top:1px solid var(--line);padding:25px 0;color:#aeb9b0;font-size:13px}
.footer-inner{display:flex;justify-content:space-between;gap:15px;flex-wrap:wrap}
.lightbox{
  display:none;position:fixed;inset:0;z-index:50;background:rgba(0,0,0,.92);
  align-items:center;justify-content:center;padding:20px;
}
.lightbox img{max-width:95vw;max-height:88vh;object-fit:contain;border-radius:12px}
.lightbox button{position:absolute;top:20px;right:20px}
@media(max-width:760px){
 .nav{align-items:flex-start;flex-direction:column}
 .navlinks{gap:12px}
 .hero{padding:28px;min-height:350px}
 .grid,.gallery,.form-grid{grid-template-columns:1fr}
 .photo-card img{height:250px}
 .admin-photo{align-items:flex-start;flex-wrap:wrap}
 .admin-photo form{margin-left:0}
}
</style>
</head>
<body>
<header class="nav">
  <a class="brand" href="/">{{ society.name }} <span class="brand-mark">●</span></a>
  <nav class="navlinks">
    <a href="/">Home</a>
    <a href="/gallery">Gallery</a>
    <a href="/#about">About</a>
    <a href="/#details">Details</a>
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
  <span>© {{ society.name }} · Society Gallery</span>
  <span>Community · Activities · Memories</span>
 </div>
</footer>

<div class="lightbox" id="lightbox" onclick="closePhoto()">
 <button class="btn" type="button" onclick="closePhoto()">Close ✕</button>
 <img id="lightbox-image" src="" alt="Gallery photo">
</div>
<script>
function showPhoto(src){
  document.getElementById('lightbox-image').src=src;
  document.getElementById('lightbox').style.display='flex';
}
function closePhoto(){
  document.getElementById('lightbox').style.display='none';
}
</script>
</body>
</html>
"""


def render_page(template, **context):
    society = get_society()
    context.setdefault("society", society)
    inner_html = render_template_string(template, **context)
    return render_template_string(
        LAYOUT, society=society, content=inner_html
    )


# ------------------------------------------------------------
# PAGE TEMPLATES
# ------------------------------------------------------------

HOME_PAGE = r"""
<section class="hero glass">
 <div class="hero-content">
  <div class="eyebrow">Our Society · Our Community</div>
  <h1>{{ society.name }}</h1>
  <p>{{ society.about }}</p>
  <a class="btn primary" href="/gallery">Explore Gallery</a>
  <a class="btn" href="#details">Society Details</a>
 </div>
</section>

<h2 class="section-title" id="about">About Our Society</h2>
<section class="grid">
 <article class="glass feature">
  <div class="icon">✦</div><h3>Our Community</h3>
  <p class="muted">Bringing people together through shared interests and activities.</p>
 </article>
 <article class="glass feature">
  <div class="icon">◎</div><h3>Our Activities</h3>
  <p class="muted">Explore events, programmes, and memorable moments in our gallery.</p>
 </article>
 <article class="glass feature">
  <div class="icon">♡</div><h3>Our Memories</h3>
  <p class="muted">A place to preserve and share our society's photographs.</p>
 </article>
</section>

<section class="glass details" id="details">
 <h2>Society Information</h2>
 <div class="detail-row"><b>Address:</b> {{ society.address or 'Not added yet' }}</div>
 <div class="detail-row"><b>Phone:</b> {{ society.phone or 'Not added yet' }}</div>
 <div class="detail-row"><b>President:</b> {{ society.president or 'Not added yet' }}</div>
 <div class="detail-row"><b>Secretary:</b> {{ society.secretary or 'Not added yet' }}</div>
 <div class="detail-row"><b>Established:</b> {{ society.established or 'Not added yet' }}</div>
 <div class="detail-row"><b>Email:</b> {{ society.email or 'Not added yet' }}</div>
</section>

<h2 class="section-title">Latest Gallery Photos</h2>
{% if photos %}
 <section class="gallery">
 {% for photo in photos[:6] %}
  <article class="glass photo-card">
   <img src="{{ url_for('uploaded_photo', filename=photo.filename) }}"
        alt="{{ photo.caption }}" onclick="showPhoto(this.src)">
   <div class="photo-caption">
    <strong>{{ photo.caption or 'Society photo' }}</strong>
    <small>{{ photo.category }}</small>
   </div>
  </article>
 {% endfor %}
 </section>
 <p style="text-align:center"><a class="btn primary" href="/gallery">View All Photos</a></p>
{% else %}
 <div class="glass empty">No photos uploaded yet. The administrator can add photos from Management.</div>
{% endif %}
"""


GALLERY_PAGE = r"""
<h1 style="text-align:center;margin-top:42px">Society Gallery</h1>
<p class="muted" style="text-align:center">Events, activities, celebrations, and community memories.</p>

<div style="display:flex;justify-content:center;gap:9px;flex-wrap:wrap;margin:22px 0">
 <a class="btn {% if selected == 'All' %}primary{% endif %}" href="/gallery">All Photos</a>
 {% for category in categories %}
  <a class="btn {% if selected == category %}primary{% endif %}"
     href="{{ url_for('gallery', category=category) }}">{{ category }}</a>
 {% endfor %}
</div>

{% if photos %}
 <section class="gallery">
 {% for photo in photos %}
  <article class="glass photo-card">
   <img src="{{ url_for('uploaded_photo', filename=photo.filename) }}"
        alt="{{ photo.caption }}" onclick="showPhoto(this.src)">
   <div class="photo-caption">
    <strong>{{ photo.caption or 'Society photo' }}</strong>
    <small>{{ photo.category }}</small>
   </div>
  </article>
 {% endfor %}
 </section>
{% else %}
 <div class="glass empty">No photos found in this category.</div>
{% endif %}
"""


LOGIN_PAGE = r"""
<section class="glass form-wrap">
 <h1 style="font-size:34px">Admin Login</h1>
 <p class="muted">Sign in to manage society information and gallery photos.</p>
 <form method="post">
  <label>Username</label>
  <input name="username" required autocomplete="username">
  <label>Password</label>
  <input name="password" type="password" required autocomplete="current-password">
  <br><br><button class="btn primary" type="submit">Login</button>
 </form>
 <p class="small">Default local demo login: admin / 1234. Change credentials in Railway Variables before publishing.</p>
</section>
"""


ADMIN_PAGE = r"""
<h1 style="margin-top:38px">Society Management</h1>
<p class="muted">All society information can be changed here without editing Python code.</p>

<div class="admin-nav">
 <a class="btn" href="/">View Website</a>
 <a class="btn" href="/gallery">View Gallery</a>
 <a class="btn danger" href="/logout">Logout</a>
</div>

<section class="glass form-wrap" style="width:100%">
 <h2>Society Details</h2>
 <form method="post" action="/save-society">
  <label>Society Name</label>
  <input name="name" value="{{ society.name }}" required>

  <label>Society Address</label>
  <input name="address" value="{{ society.address }}">

  <div class="form-grid">
   <div><label>Phone Number</label><input name="phone" value="{{ society.phone }}"></div>
   <div><label>Email Address</label><input name="email" value="{{ society.email }}"></div>
  </div>

  <div class="form-grid">
   <div><label>President's Name</label><input name="president" value="{{ society.president }}"></div>
   <div><label>Secretary's Name</label><input name="secretary" value="{{ society.secretary }}"></div>
  </div>

  <label>Established Date / Year</label>
  <input name="established" value="{{ society.established }}" placeholder="e.g. 2018">

  <label>About Society</label>
  <textarea name="about">{{ society.about }}</textarea>

  <br><br><button class="btn primary" type="submit">Save Society Details</button>
 </form>
</section>

<section class="glass form-wrap" style="width:100%">
 <h2>Upload Gallery Photos</h2>
 <p class="muted">Select multiple images together. You can upload more images later. Supported formats: JPG, JPEG, PNG, WEBP and GIF.</p>
 <form method="post" action="/upload-photos" enctype="multipart/form-data">
  <label>Select Photos</label>
  <input type="file" name="photos" accept=".jpg,.jpeg,.png,.webp,.gif" multiple required>

  <label>Photo Caption (optional)</label>
  <input name="caption" placeholder="e.g. Annual society meeting">

  <label>Photo Category</label>
  <input name="category" list="category-list" placeholder="e.g. Events, Meetings, Sports">
  <datalist id="category-list">
   {% for category in categories %}<option value="{{ category }}">{% endfor %}
  </datalist>

  <br><br><button class="btn primary" type="submit">Upload Photos</button>
 </form>

 <h2 style="margin-top:35px">Gallery Management ({{ photos|length }} photos)</h2>
 {% if photos %}
  {% for photo in photos %}
   <div class="glass admin-photo">
    <img src="{{ url_for('uploaded_photo', filename=photo.filename) }}" alt="Society photo">
    <div>
     <b>{{ photo.caption or 'Society photo' }}</b>
     <div class="small">{{ photo.category }} · {{ photo.filename }}</div>
    </div>
    <form method="post" action="{{ url_for('delete_photo', photo_id=photo.id) }}"
          onsubmit="return confirm('Delete this photo permanently?')">
     <button class="btn danger" type="submit">Delete</button>
    </form>
   </div>
  {% endfor %}
 {% else %}
  <p class="muted">No photos uploaded yet.</p>
 {% endif %}
</section>
"""


# ------------------------------------------------------------
# ROUTES
# ------------------------------------------------------------

@app.route("/")
def home():
    return render_page(HOME_PAGE, photos=get_photos()[:6])


@app.route("/gallery")
def gallery():
    selected = request.args.get("category", "All")
    return render_page(
        GALLERY_PAGE,
        photos=get_photos(selected),
        categories=get_categories(),
        selected=selected
    )


@app.route("/uploads/<path:filename>")
def uploaded_photo(filename):
    # Files are stored under the Railway volume's uploads directory.
    return send_from_directory(UPLOAD_FOLDER, filename)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session.clear()
            session["admin_logged_in"] = True
            flash("You are now logged in.")
            return redirect(url_for("admin"))
        flash("Incorrect username or password.")
        return redirect(url_for("login"))
    return render_page(LOGIN_PAGE)


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.")
    return redirect(url_for("home"))


@app.route("/admin")
@admin_required
def admin():
    return render_page(
        ADMIN_PAGE,
        photos=get_photos(),
        categories=get_categories()
    )


@app.route("/save-society", methods=["POST"])
@admin_required
def save_society():
    name = request.form.get("name", "").strip()
    if not name:
        flash("Society name is required.")
        return redirect(url_for("admin"))

    values = (
        name,
        request.form.get("address", "").strip(),
        request.form.get("phone", "").strip(),
        request.form.get("president", "").strip(),
        request.form.get("secretary", "").strip(),
        request.form.get("established", "").strip(),
        request.form.get("about", "").strip(),
        request.form.get("email", "").strip()
    )

    with database() as con:
        con.execute("""
            UPDATE society
            SET name=?, address=?, phone=?, president=?, secretary=?,
                established=?, about=?, email=?
            WHERE id=1
        """, values)

    flash("Society details updated successfully.")
    return redirect(url_for("admin"))


@app.route("/upload-photos", methods=["POST"])
@admin_required
def upload_photos():
    files = request.files.getlist("photos")
    caption = request.form.get("caption", "").strip()
    category = request.form.get("category", "").strip() or "General"
    uploaded = 0

    for image_file in files:
        if not image_file or not image_file.filename:
            continue
        if not allowed_file(image_file.filename):
            continue

        original_name = secure_filename(image_file.filename)
        extension = Path(original_name).suffix.lower()
        unique_name = f"{uuid.uuid4().hex}{extension}"
        destination = UPLOAD_FOLDER / unique_name
        image_file.save(destination)

        with database() as con:
            con.execute(
                "INSERT INTO photos (filename, caption, category) VALUES (?, ?, ?)",
                (unique_name, caption, category)
            )
        uploaded += 1

    if uploaded:
        flash(f"Successfully uploaded {uploaded} photo(s).")
    else:
        flash("No valid image files were selected.")
    return redirect(url_for("admin"))


@app.route("/delete-photo/<int:photo_id>", methods=["POST"])
@admin_required
def delete_photo(photo_id):
    with database() as con:
        photo = con.execute(
            "SELECT filename FROM photos WHERE id=?", (photo_id,)
        ).fetchone()
        if photo:
            con.execute("DELETE FROM photos WHERE id=?", (photo_id,))

    if photo:
        file_path = UPLOAD_FOLDER / photo["filename"]
        if file_path.is_file():
            file_path.unlink()
        flash("Photo deleted.")
    else:
        flash("Photo not found.")
    return redirect(url_for("admin"))


@app.errorhandler(413)
def upload_too_large(_error):
    return (
        "The selected upload is too large. Please reduce the image size "
        "or upload fewer photos at once.",
        413
    )


@app.errorhandler(404)
def page_not_found(_error):
    return "Page not found.", 404


# Create the database and required tables when the app starts.
init_database()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
