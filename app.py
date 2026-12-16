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
# Flask app.py - dark liquid glass edition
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
app.config["MAX_CONTENT_LENGTH"] = 12 * 1024 * 1024  # 12 MB request; each image max 10 MB
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = (
    os.environ.get("COOKIE_SECURE", "true").lower() == "true"
)

# Set these environment variables in your hosting dashboard.
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "1234")

# Images are stored on the server in UPLOAD_FOLDER.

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
:root{color-scheme:dark;--bg:#070a12;--panel:rgba(255,255,255,.075);--panel2:rgba(255,255,255,.11);--line:rgba(255,255,255,.16);--text:#f4f6ff;--muted:#aab2c7;--accent:#a5b4fc;--cyan:#67e8f9;--pink:#c4b5fd;--danger:#fb7185}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;min-height:100vh;color:var(--text);font-family:Inter,ui-sans-serif,system-ui,-apple-system,Segoe UI,Arial,sans-serif;background:
url("https://images.unsplash.com/photo-1519608487953-e999c86e7455?auto=format&fit=crop&w=2200&q=85") center center / cover fixed,
radial-gradient(ellipse at 8% 0%,rgba(99,102,241,.22),transparent 34%),
radial-gradient(ellipse at 92% 22%,rgba(34,211,238,.13),transparent 32%),
radial-gradient(ellipse at 50% 100%,rgba(168,85,247,.12),transparent 38%),
linear-gradient(145deg,#050711,#0c1020 55%,#070914);
background-attachment:fixed}
body:before{content:"";position:fixed;inset:0;pointer-events:none;opacity:1;background:linear-gradient(rgba(3,5,14,.78),rgba(3,5,14,.84)),linear-gradient(rgba(255,255,255,.025) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.025) 1px,transparent 1px);background-size:auto,42px 42px,42px 42px;mask-image:linear-gradient(to bottom,black,transparent 80%)}
a{color:inherit;text-decoration:none}.container{width:min(1160px,92%);margin:auto;position:relative}.glass{background:linear-gradient(145deg,rgba(255,255,255,.105),rgba(255,255,255,.035));border:1px solid var(--line);border-radius:25px;backdrop-filter:blur(24px) saturate(145%);-webkit-backdrop-filter:blur(24px) saturate(145%);box-shadow:0 20px 65px rgba(0,0,0,.32),inset 0 1px 0 rgba(255,255,255,.09)}
.nav{position:sticky;top:12px;z-index:10;width:min(1160px,94%);margin:13px auto 0;padding:13px 18px;border:1px solid rgba(255,255,255,.17);border-radius:20px;background:rgba(10,14,29,.72);backdrop-filter:blur(28px);-webkit-backdrop-filter:blur(28px);display:flex;align-items:center;justify-content:space-between;gap:16px;box-shadow:0 12px 40px rgba(0,0,0,.28)}.brand{font-size:21px;font-weight:850;letter-spacing:-.7px}.brand-mark{color:var(--cyan);text-shadow:0 0 18px rgba(103,232,249,.65)}.navlinks{display:flex;gap:16px;align-items:center;flex-wrap:wrap}.navlinks a{font-size:14px;font-weight:700;color:#dce4f8}.navlinks a:hover{color:var(--cyan)}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;padding:12px 18px;border-radius:13px;border:1px solid var(--line);background:rgba(255,255,255,.075);color:white;font-weight:750;cursor:pointer;font-size:14px;transition:transform .2s,border-color .2s,background .2s;min-height:44px}.btn:hover{transform:translateY(-2px);background:rgba(255,255,255,.14);border-color:rgba(103,232,249,.45)}.btn.primary{background:linear-gradient(115deg,#a5b4fc,#67e8f9);color:#07101d;border:0;box-shadow:0 8px 25px rgba(103,232,249,.17)}.btn.danger{background:rgba(244,63,94,.13);border-color:rgba(251,113,133,.3);color:#fecdd3}
.hero{margin:24px 0 32px;min-height:400px;padding:clamp(28px,6vw,62px);display:flex;align-items:center;position:relative;overflow:hidden;background:radial-gradient(ellipse at 82% 18%,rgba(103,232,249,.20),transparent 34%),radial-gradient(ellipse at 76% 88%,rgba(167,139,250,.22),transparent 38%),linear-gradient(115deg,rgba(8,12,27,.96),rgba(18,25,49,.72))}.hero:after{content:"✦";position:absolute;right:9%;top:13%;font-size:clamp(100px,20vw,230px);line-height:1;color:rgba(255,255,255,.035);text-shadow:0 0 55px rgba(103,232,249,.22);pointer-events:none}.hero-content{max-width:700px;position:relative;z-index:1}.eyebrow{color:var(--cyan);font-size:12px;font-weight:850;letter-spacing:3px;text-transform:uppercase}h1{font-size:clamp(38px,6vw,68px);line-height:1.04;letter-spacing:-2px;margin:15px 0;background:linear-gradient(100deg,#fff 15%,#c7d2fe 60%,#a5f3fc);-webkit-background-clip:text;background-clip:text;color:transparent}.hero p{color:#d2d9eb;line-height:1.8;max-width:620px}.section-title{text-align:center;font-size:clamp(25px,4vw,34px);letter-spacing:-.8px;margin:46px 0 23px}.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:18px}.feature{padding:27px;text-align:center;transition:transform .25s,border-color .25s}.feature:hover,.photo-card:hover{transform:translateY(-5px);border-color:rgba(103,232,249,.38)}.icon{width:54px;height:54px;margin:0 auto 14px;border-radius:18px;display:grid;place-items:center;background:linear-gradient(145deg,rgba(165,180,252,.2),rgba(103,232,249,.1));border:1px solid rgba(255,255,255,.12);color:#c7f9ff;font-size:23px}.feature h3{margin:8px 0}.muted{color:var(--muted);line-height:1.7}.details{margin:28px 0;padding:28px}.details h2{margin-top:0}.detail-row{padding:12px 0;border-bottom:1px solid rgba(255,255,255,.08);color:#e0e8f8}.detail-row:last-child{border:0}
.gallery{display:grid;grid-template-columns:repeat(3,1fr);gap:18px;margin:25px 0 50px}.photo-card{overflow:hidden;transition:transform .25s,border-color .25s}.photo-card img{width:100%;height:250px;object-fit:cover;display:block;cursor:zoom-in;transition:transform .5s}.photo-card:hover img{transform:scale(1.045)}.photo-caption{padding:14px 16px;background:rgba(255,255,255,.025)}.photo-caption strong{display:block}.photo-caption small{display:block;margin-top:5px;color:var(--muted)}.empty{padding:45px;text-align:center;color:var(--muted)}.form-wrap{width:min(760px,100%);margin:28px auto;padding:clamp(20px,4vw,32px)}label{display:block;margin:15px 0 7px;font-weight:700;color:#dce7fa}input,textarea,select{width:100%;padding:14px 15px;border-radius:13px;border:1px solid rgba(255,255,255,.17);background:rgba(3,7,18,.48);color:#fff;font:inherit;outline:none}select option{background:#11182c;color:#fff}input:focus,textarea:focus,select:focus{border-color:var(--cyan);box-shadow:0 0 0 3px rgba(103,232,249,.10)}textarea{min-height:110px;resize:vertical}input[type=file]{padding:11px}.form-grid{display:grid;grid-template-columns:1fr 1fr;gap:14px}.flash{margin:16px 0;padding:14px 17px;border:1px solid rgba(103,232,249,.2);border-radius:14px;background:rgba(103,232,249,.08)}.admin-nav{display:flex;gap:10px;flex-wrap:wrap;margin:18px 0}.admin-photo{display:flex;align-items:center;gap:14px;padding:12px;margin:12px 0}.admin-photo img{width:105px;height:78px;object-fit:cover;border-radius:12px}.admin-photo form{margin-left:auto}.small{font-size:12px;color:var(--muted);overflow-wrap:anywhere}.footer{margin-top:48px;border-top:1px solid rgba(255,255,255,.09);padding:25px 0;color:#aeb9d0;font-size:13px}.footer-inner{display:flex;justify-content:space-between;gap:15px;flex-wrap:wrap}.lightbox{display:none;position:fixed;inset:0;z-index:50;background:rgba(2,4,12,.94);backdrop-filter:blur(15px);align-items:center;justify-content:center;padding:20px}.lightbox img{max-width:95vw;max-height:88vh;object-fit:contain;border-radius:16px;box-shadow:0 20px 80px #000}.lightbox button{position:absolute;top:20px;right:20px}
@media(max-width:760px){.nav{align-items:flex-start;flex-direction:column;top:6px;padding:13px 15px}.navlinks{gap:10px}.navlinks a{font-size:13px}.hero{padding:28px;min-height:350px}.grid,.gallery,.form-grid{grid-template-columns:1fr}.photo-card img{height:245px}.admin-photo{align-items:flex-start;flex-wrap:wrap}.admin-photo form{margin-left:0}.section-title{margin-top:35px}}
@media(prefers-reduced-motion:reduce){*,*:before,*:after{scroll-behavior:auto!important;transition:none!important}}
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
    <a class="btn" style="margin-top:10px" href="{{ url_for('download_photo', filename=photo.filename) }}">⬇ Download</a>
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
    <a class="btn" style="margin-top:10px" href="{{ url_for('download_photo', filename=photo.filename) }}">⬇ Download</a>
   </div>
  </article>
 {% endfor %}
 </section>
{% else %}
 <div class="glass empty">No photos found in this category.</div>
{% endif %}
"""


LOGIN_PAGE = r"""
<style>
.login-screen{min-height:calc(100vh - 150px);display:flex;align-items:center;justify-content:center;padding:30px 12px;margin:25px 0;border-radius:26px;background:linear-gradient(rgba(3,5,14,.72),rgba(3,5,14,.82)),url("https://images.unsplash.com/photo-1519608487953-e999c86e7455?auto=format&fit=crop&w=1800&q=80") center/cover,radial-gradient(ellipse at 20% 20%,rgba(99,102,241,.22),transparent 40%);border:1px solid rgba(255,255,255,.08)}
.login-box{
 position:relative;isolation:isolate;overflow:hidden;
 width:min(430px,100%);padding:clamp(30px,6vw,46px) clamp(22px,5vw,36px);
 text-align:center;color:#fff;border-radius:32px;
 background:
  linear-gradient(135deg,rgba(255,255,255,.20),rgba(255,255,255,.055) 42%,rgba(8,13,30,.22)),
  rgba(12,18,35,.20);
 -webkit-backdrop-filter:blur(38px) saturate(175%);
 backdrop-filter:blur(38px) saturate(175%);
 border:1px solid rgba(255,255,255,.27);
 box-shadow:0 28px 85px rgba(0,0,0,.48),
  inset 0 1.5px 0 rgba(255,255,255,.30),
  inset 0 -1px 0 rgba(255,255,255,.08),
  0 0 35px rgba(103,232,249,.08);
}
.login-box:before{
 content:"";position:absolute;inset:0;z-index:-1;pointer-events:none;
 border-radius:inherit;
 background:
  radial-gradient(ellipse at 8% 0%,rgba(255,255,255,.22),transparent 38%),
  radial-gradient(ellipse at 100% 100%,rgba(103,232,249,.12),transparent 42%);
}
.login-box:after{
 content:"";position:absolute;left:12%;right:12%;top:0;height:1px;
 background:linear-gradient(90deg,transparent,rgba(255,255,255,.8),transparent);
 pointer-events:none;
}
.login-avatar{width:76px;height:76px;border-radius:24px;margin:0 auto 18px;display:grid;place-items:center;font-size:35px;background:linear-gradient(145deg,rgba(165,180,252,.3),rgba(103,232,249,.17));border:1px solid rgba(255,255,255,.2);box-shadow:0 10px 35px rgba(103,232,249,.12)}
.login-box h1{font-size:30px;margin:0 0 7px}.login-subtitle{color:#b9c3d9;font-size:14px;margin:0 0 22px}.login-box label{display:block;text-align:left;margin:12px 0 6px;font-size:13px}.login-box input{width:100%;padding:14px 15px;margin:0;border-radius:12px;border:1px solid rgba(255,255,255,.17);outline:none;color:#fff;background:rgba(5,10,24,.36);-webkit-backdrop-filter:blur(12px);backdrop-filter:blur(12px);box-shadow:inset 0 1px 8px rgba(0,0,0,.16);font-size:16px}.login-box input:focus{border-color:#67e8f9;box-shadow:0 0 0 3px rgba(103,232,249,.12)}.login-button{width:100%;padding:14px;margin-top:18px;border:0;border-radius:13px;background:linear-gradient(110deg,#a5b4fc,#67e8f9);color:#07101d;font-size:16px;font-weight:850;cursor:pointer;box-shadow:0 8px 25px rgba(103,232,249,.16)}.login-button:active{transform:scale(.99)}.login-error{color:#fecdd3;background:rgba(244,63,94,.12);border:1px solid rgba(251,113,133,.25);border-radius:10px;padding:10px;margin-top:13px;font-size:14px}.login-links{margin-top:20px;color:#b9c3d9;font-size:13px;line-height:1.8}.login-links a{color:#a5f3fc;font-weight:bold;text-decoration:none}.login-links a:hover{text-decoration:underline}
</style>

<section class="login-screen">
 <div class="login-box">
  <div class="login-avatar">🔥</div>
  <h1>Society Login</h1>
  <p class="login-subtitle">Welcome back to {{ society.name }}!</p>
  <form method="post" action="{{ url_for('login') }}">
   <label for="username">Username</label>
   <input type="text" id="username" name="username" placeholder="Username"
          autocomplete="username" required>
   <label for="password">Password</label>
   <input type="password" id="password" name="password" placeholder="Password"
          autocomplete="current-password" required>
   <button class="login-button" type="submit">LOGIN</button>
  </form>
  {% if error %}<div class="login-error">{{ error }}</div>{% endif %}
  <div class="login-links">
   <p>Forgot your password? Contact the website administrator.</p>
   <p><a href="{{ url_for('home') }}">Back to Home</a></p>
  </div>
 </div>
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
     <a class="btn" href="{{ url_for('download_photo', filename=photo.filename) }}">⬇ Download</a>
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
    safe_filename = Path(filename).name
    with database() as con:
        row = con.execute(
            "SELECT filename FROM photos WHERE filename=?", (safe_filename,)
        ).fetchone()
    if not row:
        abort(404)
    return send_from_directory(UPLOAD_FOLDER, safe_filename)


@app.route("/download/<path:filename>")
def download_photo(filename):
    safe_filename = Path(filename).name
    with database() as con:
        row = con.execute(
            "SELECT filename FROM photos WHERE filename=?", (safe_filename,)
        ).fetchone()
    if not row:
        abort(404)
    return send_from_directory(
        UPLOAD_FOLDER, safe_filename, as_attachment=True,
        download_name=safe_filename
    )


@app.route("/login", methods=["GET", "POST"])
def login():
    error = ""
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session.clear()
            session["admin_logged_in"] = True
            flash("You are now logged in.")
            return redirect(url_for("admin"))
        error = "❌ Username or password is incorrect."
    return render_page(LOGIN_PAGE, error=error)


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
    errors = []

    for image_file in files:
        if not image_file or not image_file.filename:
            continue
        if not allowed_file(image_file.filename):
            errors.append(f"Unsupported file: {image_file.filename}")
            continue

        original_name = secure_filename(image_file.filename)
        extension = Path(original_name).suffix.lower()
        unique_name = f"{uuid.uuid4().hex}{extension}"
        image_bytes = image_file.read()
        if not image_bytes:
            errors.append(f"Empty file: {original_name}")
            continue
        if len(image_bytes) > 10 * 1024 * 1024:
            errors.append(f"Too large (max 10 MB): {original_name}")
            continue

        try:
            # Save image on the Railway server / mounted Volume.
            destination = UPLOAD_FOLDER / unique_name
            destination.write_bytes(image_bytes)
            with database() as con:
                con.execute(
                    "INSERT INTO photos (filename, caption, category) VALUES (?, ?, ?)",
                    (unique_name, caption, category)
                )
            uploaded += 1
        except Exception as exc:
            app.logger.exception("Image upload failed")
            errors.append(str(exc))

    if uploaded:
        flash(f"Successfully uploaded {uploaded} photo(s) to the server.")
    if errors:
        flash("Some uploads failed: " + " | ".join(errors[:3]))
    if not uploaded and not errors:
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
        try:
            image_path = UPLOAD_FOLDER / Path(photo["filename"]).name
            if image_path.exists():
                image_path.unlink()
            with database() as con:
                con.execute("DELETE FROM photos WHERE id=?", (photo_id,))
            flash("Photo deleted from the server.")
        except Exception as exc:
            app.logger.exception("Image delete failed")
            flash(f"Could not delete photo: {exc}")
    else:
        flash("Photo not found.")
    return redirect(url_for("admin"))

@app.errorhandler(413)
def upload_too_large(_error):
    return (
        "The upload is too large. Each image must be 10 MB or less.",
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
