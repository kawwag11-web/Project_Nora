from flask import Flask, request, render_template_string, redirect, session
import os, json
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = 'kawshala123'
app.config['UPLOAD_FOLDER'] = 'static/uploads'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

DATA_FILE = 'data.json'

def load_data():
    if not os.path.exists(DATA_FILE):
        default = {"name": "Maple & Co.", "address": "123 Elm Street, Portland", "phone": "(503) 555-0198", "hours": "Mon-Fri 7am-5pm", "banner": "banner.jpg"}
        save_data(default)
        return default
    with open(DATA_FILE) as f:
        return json.load(f)

def save_data(data):
    with open(DATA_FILE, 'w') as f:
        json.dump(data, f, indent=2)

HOME = """
<h1 style="font-family:Arial;text-align:center">{{shop.name}}</h1>
<center><img src="/static/uploads/{{shop.banner}}" style="width:100%;max-width:800px;height:350px;object-fit:cover;border-radius:10px"></center>
<div style="max-width:800px;margin:20px auto;font-family:Arial;background:#f5f5f5;padding:20px;border-radius:10px">
<h3>Shop Details</h3>
<p><b>📍 Address:</b> {{shop.address}}</p>
<p><b>📞 Phone:</b> {{shop.phone}}</p>
<p><b>🕒 Hours:</b> {{shop.hours}}</p>
<p><b>🖼️ Photo:</b> {{shop.banner}}</p>
</div>
<center>{% if session.get('user') %}<a href="/admin">Admin Panel</a> | <a href="/logout">Logout</a>{% else %}<a href="/login">Login</a>{% endif %}</center>
"""

LOGIN = """
<h2 style="text-align:center;font-family:Arial">Admin Login</h2>
<form method="post" style="text-align:center"><input name="username" placeholder="Username" required><br><br><input name="password" type="password" placeholder="Password" required><br><br><button>Login</button><p>admin / 1234</p></form>
"""

ADMIN = """
<h2 style="text-align:center;font-family:Arial">Update Name & Photo</h2>
<form method="post" enctype="multipart/form-data" style="text-align:center">
Name: <input name="name" value="{{shop.name}}"><br><br>
Address: <input name="address" value="{{shop.address}}" style="width:300px"><br><br>
Phone: <input name="phone" value="{{shop.phone}}"><br><br>
Hours: <input name="hours" value="{{shop.hours}}"><br><br>
Photo: <input type="file" name="photo"><br><br>
<button style="padding:10px 20px">Save</button></form><center><a href="/">Home</a></center>
"""

@app.route('/')
def home():
    return render_template_string(HOME, shop=load_data())

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        if request.form['username'] == 'admin' and request.form['password'] == '1234':
            session['user'] = 'admin'
            return redirect('/admin')
        return "Wrong! <a href='/login'>Try Again</a>"
    return LOGIN

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

@app.route('/admin', methods=['GET','POST'])
def admin():
    if not session.get('user'):
        return redirect('/login')
    shop = load_data()
    if request.method == 'POST':
        banner = shop['banner']
        if request.files['photo'].filename != '':
            f = request.files['photo']
            banner = secure_filename(f.filename)
            f.save(os.path.join(app.config['UPLOAD_FOLDER'], banner))
        shop.update({"name": request.form['name'], "address": request.form['address'], "phone": request.form['phone'], "hours": request.form['hours'], "banner": banner})
        save_data(shop)
        return redirect('/')
    return render_template_string(ADMIN, shop=shop)

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)
