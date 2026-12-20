from flask import Flask, request, render_template_string, send_from_directory, session, redirect
import os, sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "marked-secret-123"
os.makedirs("uploads", exist_ok=True)

def db():
    c = sqlite3.connect("users.db")
    c.execute("CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, password TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS videos (filename TEXT, title TEXT, uploader TEXT, likes INTEGER DEFAULT 0, views INTEGER DEFAULT 0)")
    c.execute("CREATE TABLE IF NOT EXISTS comments (filename TEXT, username TEXT, text TEXT)")
    try: c.execute("ALTER TABLE videos ADD COLUMN likes INTEGER DEFAULT 0")
    except: pass
    try: c.execute("ALTER TABLE videos ADD COLUMN views INTEGER DEFAULT 0")
    except: pass
    return c

HTML = """
<html><head><style>
body { background: black; color: white; text-align: center; font-family: sans-serif; }
h1 { color: red; letter-spacing: 3px; } a { color: red; }
.box { border: 2px solid red; border-radius: 15px; padding: 15px; margin: 15px; text-align: left; }
video { width: 100%; border-radius: 10px; }
input { padding: 10px; width: 80%; border-radius: 8px; }
button { padding: 10px 20px; background: red; color: white; border: none; border-radius: 8px; margin: 5px; }
.like-btn { background: white; color: black; }
.comment { background: #222; padding: 8px 12px; border-radius: 10px; margin: 5px 0; }
.comment b { color: red; }
.center { text-align: center; }
</style></head><body>
<div class="center">
<h1>UNDERGROUND VIDS</h1>
<p>Raw. Real. Underground.</p>
<form method="GET" action="/">
<input type="text" name="q" placeholder="Search videos..." value="{{q}}">
<button>Search</button> <a href="/">Clear</a>
</form>
{% if user %}
<p>Welcome, {{user}}! <a href="/logout">Logout</a> | <a href="/settings">⚙️ Settings</a></p>
<form method="POST" action="/upload" enctype="multipart/form-data">
<input type="text" name="title" placeholder="Video Title" required>
<br><br>
<input type="file" name="video" accept="video/*" required>
<br><br><button>Upload Video</button>
</form>
{% else %}
<p><a href="/signup">Create Account</a> | <a href="/login">Login</a></p>
{% endif %}
</div>
<hr><h2 style="text-align:center;">All Videos</h2>
{% for v in videos %}
<div class="box">
<h3>{{v[1]}}</h3>
<p>Uploaded by <b>@{{v[2]}}</b> | {{v[4]}} views | {{v[3]}} likes</p>
<video controls onplay="fetch('/view/{{v[0]}}')"><source src="/videos/{{v[0]}}"></video>
<br>
<form method="POST" action="/like/{{v[0]}}" style="display:inline;">
<button class="like-btn">❤️ Like ({{v[3]}})</button>
</form>
<hr>
<h4>Comments ({{comments[v[0]]|length}})</h4>
{% for cm in comments[v[0]] %}
<div class="comment"><b>@{{cm[0]}}:</b> {{cm[1]}}</div>
{% endfor %}
{% if user %}
<form method="POST" action="/comment/{{v[0]}}">
<input type="text" name="text" placeholder="Add a comment..." required style="width:70%;">
<button>Post</button>
</form>
{% else %}
<p><a href="/login">Login to comment</a></p>
{% endif %}
</div>
{% else %}
<p style="text-align:center;">No videos found for "{{q}}"</p>
{% endfor %}
</body></html>
"""

@app.route("/")
def home():
    q = request.args.get("q", "")
    c = db()
    if q:
        videos = c.execute("SELECT filename, title, uploader, likes, views FROM videos WHERE title LIKE ? OR uploader LIKE ?", ("%"+q+"%", "%"+q+"%")).fetchall()[::-1]
    else:
        videos = c.execute("SELECT filename, title, uploader, likes, views FROM videos").fetchall()[::-1]
    comments = {}
    for v in videos:
        comments[v[0]] = c.execute("SELECT username, text FROM comments WHERE filename=?", (v[0],)).fetchall()
    return render_template_string(HTML, videos=videos, comments=comments, user=session.get("user"), q=q)

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        u = request.form["username"]
        p = generate_password_hash(request.form["password"])
        c = db()
        try:
            c.execute("INSERT INTO users VALUES (?,?)", (u, p))
            c.commit()
        except:
            return "Username taken! <a href='/signup'>Try again</a>"
        session["user"] = u
        return redirect("/")
    return '<form method="POST"><input name="username" placeholder="Username" required><br><br><input type="password" name="password" placeholder="Password" required><br><br><button>Create Account</button></form>'

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = request.form["username"]
        c = db()
        row = c.execute("SELECT password FROM users WHERE username=?", (u,)).fetchone()
        if row and check_password_hash(row[0], request.form["password"]):
            session["user"] = u
            return redirect("/")
        return "Wrong login! <a href='/login'>Try again</a>"
    return '<form method="POST"><input name="username" placeholder="Username" required><br><br><input type="password" name="password" placeholder="Password" required><br><br><button>Login</button></form>'

@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect("/")

@app.route("/upload", methods=["POST"])
def upload():
    if "user" not in session:
        return "Login first!"
    f = request.files["video"]
    title = request.form["title"]
    f.save(os.path.join("uploads", f.filename))
    c = db()
    c.execute("INSERT INTO videos VALUES (?,?,?,?,?)", (f.filename, title, session["user"], 0, 0))
    c.commit()
    return "Uploaded! <a href='/'>Go Back</a>"

@app.route("/like/<name>", methods=["POST"])
def like(name):
    c = db()
    c.execute("UPDATE videos SET likes = likes + 1 WHERE filename=?", (name,))
    c.commit()
    return redirect("/")

@app.route("/view/<name>")
def view(name):
    c = db()
    c.execute("UPDATE videos SET views = views + 1 WHERE filename=?", (name,))
    c.commit()
    return "ok"

@app.route("/comment/<name>", methods=["POST"])
def comment(name):
    if "user" not in session:
        return "Login first!"
    text = request.form["text"]
    c = db()
    c.execute("INSERT INTO comments VALUES (?,?,?)", (name, session["user"], text))
    c.commit()
    return redirect("/")

@app.route("/videos/<name>")
def serve(name):
    return send_from_directory("uploads", name)

app.run(host="0.0.0.0", port=8004)
