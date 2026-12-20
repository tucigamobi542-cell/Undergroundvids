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
*{box-sizing:border-box;font-family:system-ui,sans-serif}
body{background:#0a0a0a!important;color:#fff!important;padding-bottom:90px!important}
h1{font-size:28px!important}
input{width:100%!important;background:#1a1a1a!important;color:#fff!important;border:1px solid #333!important;border-radius:12px!important;padding:12px!important}
button{background:#ff0000!important;color:#fff!important;border:none!important;border-radius:20px!important;padding:10px 18px!important;font-weight:bold!important}
a{color:#fff!important}
.box{background:#151515!important;border:1px solid #222!important;border-radius:18px!important;padding:16px!important;margin:12px 0!important}
video{width:100%!important;border-radius:16px!important}
</style>
<style>
body.dark-mode { background:#111 !important; color:#eee !important; }
body.dark-mode .box { background:#222 !important; color:#eee !important; }
body.dark-mode a { color:#7db4ff !important; }
</style>
<script>
function toggleDark(){ document.body.classList.toggle('dark-mode'); localStorage.setItem('dark', document.body.classList.contains('dark-mode')); }
window.onload = function(){ if(localStorage.getItem('dark')=='true') document.body.classList.add('dark-mode'); }
</script>

<style>
* { box-sizing:border-box; font-family: 'Segoe UI', system-ui, sans-serif; }
body { background:#0f0f0f !important; color:#fff !important; margin:0; padding:0 12px 80px 12px !important; }
h1 { font-size:28px !important; letter-spacing:3px !important; background:linear-gradient(90deg,#ff0000,#ff6600); -webkit-background-clip:text; -webkit-text-fill-color:transparent; margin:18px 0 4px 0 !important; }
input, select { background:#1e1e1e !important; color:#fff !important; border:1px solid #333 !important; border-radius:12px !important; padding:12px !important; width:100% !important; margin:6px 0 !important; }
button, input[type=submit] { background:#ff0000 !important; color:#fff !important; border:none !important; border-radius:20px !important; padding:10px 20px !important; font-weight:bold !important; cursor:pointer; }
a { color:#fff !important; text-decoration:none !important; }
.box { background:#1a1a1a !important; border-radius:16px !important; padding:16px !important; margin:12px 0 !important; border:1px solid #2a2a2a !important; box-shadow:0 4px 15px rgba(0,0,0,0.4) !important; }
video { width:100% !important; border-radius:16px !important; background:#000 !important; }
hr { border-color:#2a2a2a !important; }
</style>
</head>
<body>
<div class="center">
<h1>UNDERGROUND VIDS</h1>
<p>Raw. Real. Underground.</p>
<form method="GET" action="/">
<input type="text" name="q" placeholder="Search videos..." value="{{q}}">
<button>Search</button> <a href="/">Clear</a>
</form>
{% if user %}
<p>Welcome, {{user}}! <a href="/logout">Logout</a> | <a href="/settings"><button onclick='toggleDark()'>🌙 Dark</button> | ⚙️ Settings | <a href='/profile'>👤 Profile</a> | <a href='/trending'>🔥 Trending | <a href='/admin'>🛡️ Admin</a></a></a></p>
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
<div style="position:fixed;bottom:0;left:0;right:0;background:#111;border-top:1px solid #222;display:flex;justify-content:space-around;padding:12px 0;z-index:99;"><a href="/" style="color:#fff;text-decoration:none;font-size:12px;text-align:center;">🏠<br>Home</a><a href="/trending" style="color:#aaa;text-decoration:none;font-size:12px;text-align:center;">🔥<br>Trending</a><a href="/upload" style="color:#ff0000;text-decoration:none;font-size:16px;text-align:center;">➕<br>Upload</a><a href="/profile" style="color:#aaa;text-decoration:none;font-size:12px;text-align:center;">👤<br>Profile</a><a href="/settings" style="color:#aaa;text-decoration:none;font-size:12px;text-align:center;">⚙️<br>Settings</a></div></body></html>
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


@app.route("/settings", methods=["GET","POST"])
def settings():
    if "user" not in session:
        return redirect("/login")
    current = session["user"]
    msg = ""
    if request.method == "POST":
        c = db()
        action = request.form.get("action")
        if action == "username":
            new_user = request.form.get("new_username","").strip()
            exists = c.execute("SELECT * FROM users WHERE username=?", (new_user,)).fetchone()
            if new_user and not exists:
                c.execute("UPDATE users SET username=? WHERE username=?", (new_user, current))
                c.execute("UPDATE videos SET username=? WHERE username=?", (new_user, current))
                c.execute("UPDATE comments SET username=? WHERE username=?", (new_user, current))
                conn.commit()
                session["user"] = new_user
                msg = f"Username changed to @{new_user} ✅"
                current = new_user
            else:
                msg = "That username is taken or empty ❌"
        if action == "password":
            old = request.form.get("old_password","")
            new = request.form.get("new_password","")
            row = c.execute("SELECT password FROM users WHERE username=?", (current,)).fetchone()
            ok = False
            if row:
                try:
                    from werkzeug.security import check_password_hash, generate_password_hash
                    ok = check_password_hash(row[0], old)
                except:
                    ok = (row[0] == old)
            if ok and new:
                try:
                    from werkzeug.security import generate_password_hash
                    new_hash = generate_password_hash(new)
                except:
                    new_hash = new
                c.execute("UPDATE users SET password=? WHERE username=?", (new_hash, current))
                conn.commit()
                msg = "Password changed ✅"
            else:
                msg = "Wrong old password ❌"
    return f"""
    <h2 style="text-align:center;"><button onclick='toggleDark()'>🌙 Dark</button> | ⚙️ Settings | <a href='/profile'>👤 Profile</a> | <a href='/trending'>🔥 Trending | <a href='/admin'>🛡️ Admin</a></a></h2>
    <div class="box" style="max-width:400px;margin:auto;">
    <p>Logged in as: <b>@{current}</b></p>
    <p>{msg}</p>
    <h3>Change Username</h3>
    <form method="POST">
    <input type="hidden" name="action" value="username">
    New Username: <input name="new_username" required><br><br>
    <button>Change Username</button>
    </form>
    <hr>
    <h3>Change Password</h3>
    <form method="POST">
    <input type="hidden" name="action" value="password">
    Old Password: <input type="password" name="old_password" required><br><br>
    New Password: <input type="password" name="new_password" required><br><br>
    <button>Change Password</button>
    </form>
    <br><a href="/">Back Home</a>
    </div>
    """



@app.route("/profile")
def profile():
    if "user" not in session:
        return redirect("/login")
    u = session["user"]
    c = db()
    try:
        my_videos = c.execute("SELECT * FROM videos WHERE username=? ORDER BY id DESC", (u,)).fetchall()
    except:
        my_videos = []
    try:
        count = c.execute("SELECT COUNT(*) FROM videos WHERE username=?", (u,)).fetchone()[0]
    except:
        count = len(my_videos)
    html = f"<h2 style='text-align:center;'>👤 @{u}</h2><div class='box' style='max-width:500px;margin:auto;'><p>Videos: <b>{count}</b></p><a href='/'>Back Home</a><hr><h3>My Videos</h3>"
    for v in my_videos:
        try:
            vid, title = v[0], v[2] if len(v)>2 else "Video"
        except:
            continue
        html += f"<p>🎬 {title} - <a href='/watch/{vid}'>Watch</a></p>"
    html += "</div>"
    return html

@app.route("/trending")
def trending():
    c = db()
    try:
        videos = c.execute("SELECT * FROM videos ORDER BY likes DESC, views DESC LIMIT 20").fetchall()
    except:
        try:
            videos = c.execute("SELECT * FROM videos ORDER BY id DESC LIMIT 20").fetchall()
        except:
            videos = []
    html = "<h2 style='text-align:center;'>🔥 Trending | <a href='/admin'>🛡️ Admin</a></h2><div style='max-width:600px;margin:auto;'>"
    for v in videos:
        try:
            vid = v[0]; title = v[2] if len(v)>2 else "Video"; user = v[1] if len(v)>1 else ""
        except:
            continue
        html += f"<div class='box'><b>{title}</b><br>by @{user}<br><a href='/watch/{vid}'>▶ Watch</a></div><br>"
    html += "<a href='/'>Back Home</a></div>"
    return html



@app.route("/admin")
def admin():
    if "user" not in session:
        return redirect("/login")
    # Only you are admin - change this to your username
    if session["user"] != "tucigamobi542-cell":
        return "<h2>Access Denied ❌</h2><a href='/'>Back</a>"
    c = db()
    try:
        videos = c.execute("SELECT * FROM videos ORDER BY id DESC LIMIT 50").fetchall()
    except:
        videos = []
    try:
        users = c.execute("SELECT username FROM users").fetchall()
    except:
        users = []
    html = "<h2 style='text-align:center;'>🛡️ Admin Panel</h2><div class='box' style='max-width:600px;margin:auto;'>"
    html += f"<p>Total Videos: {len(videos)} | Total Users: {len(users)}</p><hr><h3>Users</h3>"
    for u in users:
        try:
            name = u[0]
            html += f"<p>@{name} - <a href='/admin/delete_user/{name}' onclick=\"return confirm('Delete user?')\">🗑 Delete User</a></p>"
        except:
            pass
    html += "<hr><h3>Recent Videos</h3>"
    for v in videos:
        try:
            vid = v[0]; title = v[2] if len(v)>2 else "Video"; user = v[1] if len(v)>1 else ""
            html += f"<p>🎬 {title} by @{user} - <a href='/admin/delete_video/{vid}' onclick=\"return confirm('Delete video?')\">🗑 Delete</a> | <a href='/watch/{vid}'>Watch</a></p>"
        except:
            pass
    html += "<br><a href='/'>Back Home</a></div>"
    return html

@app.route("/admin/delete_video/<vid>")
def admin_delete_video(vid):
    if "user" not in session or session["user"] != "tucigamobi542-cell":
        return redirect("/")
    c = db()
    try:
        c.execute("DELETE FROM videos WHERE id=?", (vid,))
        conn.commit()
    except:
        pass
    return redirect("/admin")

@app.route("/admin/delete_user/<name>")
def admin_delete_user(name):
    if "user" not in session or session["user"] != "tucigamobi542-cell":
        return redirect("/")
    if name == "tucigamobi542-cell":
        return "Cannot delete yourself ❌ <a href='/admin'>Back</a>"
    c = db()
    try:
        c.execute("DELETE FROM users WHERE username=?", (name,))
        c.execute("DELETE FROM videos WHERE username=?", (name,))
        conn.commit()
    except:
        pass
    return redirect("/admin")

@app.route("/upload_new", methods=["GET","POST"])
def upload_new():
    if "user" not in session:
        return redirect("/login")
    if request.method == "POST":
        return redirect("/upload")
    return """
    <h2 style='text-align:center;'>📤 Upload Video - Phone Friendly</h2>
    <div class='box' style='max-width:450px;margin:auto;'>
    <p>Tip: Keep video under 50MB, vertical videos work best.</p>
    <a href='/upload'><button style='width:100%;padding:12px;font-size:16px;'>Go To Upload Page ➡️</button></a>
    <br><br>
    <label>Category:</label><br>
    <select style='width:100%;padding:10px;'>
    <option>Music</option><option>Comedy</option><option>Sports</option><option>Gaming</option><option>News</option><option>Other</option>
    </select>
    <br><br>
    <a href='/'>Back Home</a>
    </div>
    """


app.run(host="0.0.0.0", port=8004)
