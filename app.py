from flask import Flask, request, render_template_string, redirect, session, url_for
import sqlite3, os
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = 'kawshala-secret-key-123'
app.config['UPLOAD_FOLDER'] = 'static/uploads'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# DATABASE HADANNA
def get_db():
    conn = sqlite3.connect('shop.db')
    conn.execute('''CREATE TABLE IF NOT EXISTS shop_info 
    (id INTEGER PRIMARY KEY, name TEXT, address TEXT, phone TEXT, hours TEXT, banner TEXT)''')
    conn.execute('''CREATE TABLE IF NOT EXISTS users 
    (id INTEGER PRIMARY KEY, username TEXT, password TEXT)''')
    return conn

conn = get_db()
# Default shop details
if not conn.execute('SELECT * FROM shop_info').fetchone():
    conn.execute("INSERT INTO shop_info VALUES (1, ?, ?, ?, ?, ?)",
                 ("Maple & Co.", "123 Elm Street, Portland", "(503) 555-0198", "Mon-Fri 7am-5pm", "banner.jpg"))
# Default login - username: admin / password: 1234
if not conn.execute('SELECT * FROM users').fetchone():
    conn.execute("INSERT INTO users (username, password) VALUES (?,?)", ("admin", "1234"))
conn.commit()
conn.close()

HOME = """
<!DOCTYPE html>
<html><head><title>{{shop[1]}}</title>
<style>
body{font-family:Arial;margin:0;background:#f9f7f2;text-align:center}
.nav{background:white;padding:15px;display:flex;justify-content:space-between}
.btn{background:#7a9b76;color:white;padding:10px 20px;border-radius:8px;text-decoration:none;border:none}
.hero img{width:100%;height:350px;object-fit:cover}
.hero{position:relative}
.hero-text{position:absolute;left:30px;top:80px;color:white;text-align:left}
.visit{background:#f1ede6;margin:20px;padding:20px;border-radius:15px}
.visit img{width:350px;border-radius:10px;max-width:100%}
</style></head><body>
<div class="nav"><b>☕ {{shop[1]}}</b>
<div><a href="/">Home</a> <a href="#visit">Contact</a>
{% if session.get('user') %}
<a href="/admin" class="btn">Admin Panel</a> <a href="/logout" class="btn" style="background:red">Logout</a>
{% else %}
<a href="/login" class="btn">Login</a>
{% endif %}
</div></div>

<div class="hero"><img src="/static/uploads/{{shop[5]}}">
<div class="hero-text"><h1>Freshly Roasted.<br>Locally Loved.</h1><p>Handcrafted coffee since 2019</p></div></div>

<div class="visit" id="visit"><h2>Visit Our Shop</h2>
<p>📍 {{shop[2]}}</p><p>📞 {{shop[3]}}</p><p>🕒 {{shop[4]}}</p>
<img src="/static/uploads/{{shop[5]}}"></div>
<p style="background:#444;color:white;padding:15px;margin:0">© 2026 {{shop[1]}}</p>
</body></html>
"""

LOGIN = """
<h2 style="text-align:center;font-family:Arial">Admin Login</h2>
<form method="post" style="text-align:center;font-family:Arial">
<input name="username" placeholder="Username" required><br><br>
<input name="password" type="password" placeholder="Password" required><br><br>
<button style="background:#7a9b76;color:white;padding:10px 30px;border:none;border-radius:8px">Login</button>
<p>Username: admin | Password: 1234</p></form>
"""

ADMIN = """
<h2 style="text-align:center;font-family:Arial">Update Shop Name & Photo</h2>
<form method="post" enctype="multipart/form-data" style="text-align:center;font-family:Arial">
Name: <input name="name" value="{{shop[1]}}" required><br><br>
Address: <input name="address" value="{{shop[2]}}" style="width:300px"><br><br>
Phone: <input name="phone" value="{{shop[3]}}"><br><br>
Hours: <input name="hours" value="{{shop[4]}}"><br><br>
Photo: <input type="file" name="photo"><br><br>
<button style="background:#7a9b76;color:white;padding:10px 30px;border:none;border-radius:8px">Save & Update</button>
</form><br><center><a href="/">Home Page Balanna</a></center>
"""

@app.route('/')
def home():
    conn = get_db()
    shop = conn.execute('SELECT * FROM shop_info WHERE id=1').fetchone()
    conn.close()
    return render_template_string(HOME, shop=shop)

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        conn = get_db()
        user = conn.execute('SELECT * FROM users WHERE username=? AND password=?',
                            (request.form['username'], request.form['password'])).fetchone()
        conn.close()
        if user:
            session['user'] = user[1]
            return redirect('/admin')
        return "Wrong Username / Password! <a href='/login'>Aith try karanna</a>"
    return LOGIN

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

@app.route('/admin', methods=['GET','POST'])
def admin():
    if not session.get('user'):
        return redirect('/login')
    conn = get_db()
    shop = conn.execute('SELECT * FROM shop_info WHERE id=1').fetchone()
    if request.method == 'POST':
        banner = shop[5]
        if request.files['photo'].filename != '':
            f = request.files['photo']
            banner = secure_filename(f.filename)
            f.save(os.path.join(app.config['UPLOAD_FOLDER'], banner))
        conn.execute("UPDATE shop_info SET name=?, address=?, phone=?, hours=?, banner=? WHERE id=1",
                     (request.form['name'], request.form['address'], request.form['phone'], request.form['hours'], banner))
        conn.commit()
        conn.close()
        return redirect('/')
    conn.close()
    return render_template_string(ADMIN, shop=shop)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
