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

HTML = """<!DOCTYPE html>
<html><head><meta name="viewport" content="width=device-width, initial-scale=1">
<title>UNDERGROUND VIDS</title>
<style>
*{box-sizing:border-box;margin:0;padding:0;font-family:system-ui,sans-serif}
body{background:#0a0a0a;color:#fff;padding-bottom:90px}
.topbar{position:sticky;top:0;background:#0a0a0a;padding:14px 16px;display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #222}
.logo{font-size:20px;font-weight:900;letter-spacing:1px}
.logo span{color:#ff0000}
.topbar a{color:#fff;text-decoration:none;font-size:13px;font-weight:600}
.hero{padding:22px 16px 10px}
.hero h1{font-size:30px;line-height:1.1}
.hero p{color:#aaa;margin-top:8px;font-size:14px}
.search{margin:14px 16px;display:flex;gap:8px}
.search input{flex:1;background:#1a1a1a;border:1px solid #2a2a2a;color:#fff;padding:13px;border-radius:14px}
.search button{background:#ff0000;color:#fff;border:none;padding:0 18px;border-radius:14px;font-weight:700}
</style></head><body>
<div class="topbar"><div class="logo">UNDERGROUND <span>VIDS</span></div><div>{% if user %}<a href="/profile">@{{user}}</a> &nbsp; <a href="/logout">Logout</a>{% else %}<a href="/login">Login</a> &nbsp; <a href="/signup">Sign Up</a>{% endif %}</div></div>
<div class="hero"><h1>Watch what's<br>underground. 🔥</h1><p>{% if user %}Welcome back, @{{user}}{% else %}Real videos from real people. No filters.{% endif %}</p></div>
<form class="search" method="GET" action="/"><input type="text" name="q" placeholder="🔍 Search videos..." value="{{q}}"><button>Search</button></form>
<style>
.pills{display:flex;gap:8px;overflow-x:auto;padding:0 16px 10px}
.pills a{background:#1a1a1a;color:#fff;text-decoration:none;padding:8px 14px;border-radius:20px;font-size:13px;white-space:nowrap;border:1px solid #2a2a2a}
.feed{padding:0 12px}
.card{background:#151515;border:1px solid #222;border-radius:18px;overflow:hidden;margin-bottom:16px}
.card video{width:100%;display:block;background:#000;max-height:420px}
.card-body{padding:14px}
.meta{color:#999;font-size:13px;margin:6px 0 10px}
.like-btn{background:#222;color:#fff;border:none;padding:9px 14px;border-radius:20px;font-weight:700}
.watch-btn{background:#ff0000;color:#fff;text-decoration:none;padding:9px 16px;border-radius:20px;font-weight:700;font-size:14px}
.comment{background:#1f1f1f;padding:9px 11px;border-radius:12px;margin:6px 0;font-size:14px}
.bottomnav{position:fixed;bottom:0;left:0;right:0;background:#111;border-top:1px solid #222;display:flex;justify-content:space-around;padding:12px 0}
.bottomnav a{color:#aaa;text-decoration:none;font-size:12px;text-align:center}
</style>
<div class="pills"><a href="/">All</a><a href="/trending">🔥 Trending</a><a href="/profile">👤 Profile</a><a href="/settings">⚙️ Settings</a></div>
<div class="feed">
{% if videos %}
{% for v in videos %}
<div class="card">
<video controls preload="none" onplay="fetch('/view/{{v[0]}}')"><source src="/videos/{{v[0]}}"></video>
<div class="card-body">
<h3>{{v[1]}}</h3>
<p class="meta">By @{{v[2]}} • {{v[4]}} views • {{v[3]}} likes</p>
<form method="POST" action="/like/{{v[0]}}" style="display:inline"><button class="like-btn">❤️ Like ({{v[3]}})</button></form>
<a class="watch-btn" href="/watch/{{v[0]}}">▶ Watch</a>
<h4 style="margin-top:12px;font-size:14px;">Comments</h4>
{% for cm in comments[v[0]] %}<div class="comment"><b>@{{cm[0]}}:</b> {{cm[1]}}</div>{% endfor %}
{% if user %}<form method="POST" action="/comment/{{v[0]}}"><input type="text" name="text" placeholder="Add a comment..." required style="background:#1a1a1a;color:#fff;border:1px solid #333;padding:10px;border-radius:12px;width:70%;margin-top:8px"><button style="background:#fff;color:#000;border:none;padding:10px 14px;border-radius:12px;font-weight:700;">Post</button></form>{% endif %}
</div></div>
{% endfor %}
{% else %}<p style="text-align:center;color:#999;padding:40px;">No videos found. Be the first to upload!</p>{% endif %}
</div>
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
