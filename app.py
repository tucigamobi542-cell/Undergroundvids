from flask import Flask, request, render_template_string, send_from_directory, session, redirect, url_for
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
    if request.method=="POST":
        u=request.form["username"]; p=request.form["password"]
        c=db()
        ex=c.execute("SELECT * FROM users WHERE username=?", (u,)).fetchone()
        if ex: return "User exists. <a href='/signup'>Try again</a>"
        c.execute("INSERT INTO users (username,password) VALUES (?,?)", (u, generate_password_hash(p)))
        c.commit()
        return redirect(url_for('login'))
    return open("new_signup.html").read()

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        u=request.form["username"]; p=request.form["password"]
        c=db()
        user=c.execute("SELECT * FROM users WHERE username=?", (u,)).fetchone()
        if user and check_password_hash(user[-1], p):
            session["user"]=u
            return redirect(url_for('home'))
        return "Invalid login. <a href='/login'>Try again</a>"
    return open("new_login.html").read()

@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect("/")

@app.route("/upload", methods=["GET","POST"])
def upload():
    if "user" not in session:
        return "Login first!"
    if request.method=="GET":
        return """<html><head><meta name="viewport" content="width=device-width, initial-scale=1"><style>
body{background:#0f0f0f;color:#fff;font-family:Arial;padding:20px;margin:0}
a{color:#ff4444;text-decoration:none}
.card{background:#1a1a1a;padding:20px;border-radius:14px;max-width:480px;margin:20px auto}
h2{margin-top:0}
input{width:100%;padding:13px;margin:8px 0;background:#222;color:#fff;border:1px solid #333;border-radius:10px;box-sizing:border-box}
button{width:100%;padding:14px;background:#ff0000;color:#fff;border:none;border-radius:10px;font-size:16px;font-weight:bold}
.back{display:block;text-align:center;margin-top:14px}
</style></head><body><div class="card">
<h2>📤 Upload Video</h2>
<form method="POST" enctype="multipart/form-data">
<input name="title" placeholder="Title" required>
<input type="file" name="video" accept="video/*" required>
<button type="submit">Upload</button>
</form>
<a class="back" href='/'>← Back</a>
</div></body></html>"""
        return "Login first!"
    f = request.files["video"]
    title = request.form["title"]
    f.save(os.path.join("uploads", f.filename))
    c = db()
    c.execute("INSERT INTO videos VALUES (?,?,?,?,?)", (f.filename, title, session["user"], 0, 0))
    c.commit()
    return "<html><head><meta name=viewport content='width=device-width, initial-scale=1'><style>body{background:#0f0f0f;color:#fff;font-family:Arial;padding:20px;text-align:center}.card{background:#1a1a1a;padding:30px;border-radius:14px;max-width:400px;margin:60px auto}h2{color:#00ff88}a{display:block;margin-top:20px;padding:14px;background:#ff0000;color:#fff;border-radius:10px;text-decoration:none;font-weight:bold}</style></head><body><div class=card><h2>✅ Uploaded!</h2><p>Your video is live.</p><a href='/'>Go Back Home</a></div></body></html>"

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
    current=session.get('user')
    if not current: return redirect(url_for('login'))
    c=db(); msg=''
    if request.method=="POST":
        action=request.form.get("action")
        if action=="username":
            new=request.form["new_username"]
            ex=c.execute("SELECT * FROM users WHERE username=?", (new,)).fetchone()
            if ex: msg="Username taken."
            else:
                c.execute("UPDATE users SET username=? WHERE username=?", (new, current))
                c.execute("UPDATE videos SET uploader=? WHERE uploader=?", (new, current))
                c.commit(); session['user']=new; current=new; msg='Username changed!'
        elif action=="password":
            old=request.form["old_password"]; new=request.form["new_password"]
            user=c.execute("SELECT * FROM users WHERE username=?", (current,)).fetchone()
            if user and check_password_hash(user[-1], old):
                c.execute("UPDATE users SET password=? WHERE username=?", (generate_password_hash(new), current))
                c.commit(); msg='Password changed!'
            else: msg="Wrong old password."
    return open("new_settings.html").read().replace("__CURRENT__", current).replace("__MSG__", msg)


@app.route("/delete_video/<filename>", methods=["POST"])
def delete_video(filename):
    u=session.get('user')
    if not u: return redirect(url_for('login'))
    c=db()
    row=c.execute("SELECT * FROM videos WHERE filename=?", (filename,)).fetchone()
    if row and row[2]==u:
        c.execute("DELETE FROM videos WHERE filename=? AND uploader=?", (filename,u))
        c.commit()
        try: os.remove(os.path.join("videos", filename))
        except: pass
    return redirect(url_for('profile'))

@app.route("/profile")

def profile():
    u=session.get('user')
    if not u: return redirect(url_for('login'))
    c=db()
    vids=c.execute("SELECT * FROM videos WHERE uploader=? ORDER BY rowid DESC", (u,)).fetchall()
    cards=''
    for v in vids:
        cards+=f'<div class="card"><b>{v[1]}</b><p>{v[2]} • {v[5] if len(v)>5 else ""} views</p><a href="/watch/{v[0]}">Watch ▶️ </a> | <form method="POST" action="/delete_video/{v[0]}" style="display:inline"><button type="submit">Delete</button></form></div>'
    if not cards: cards='<div class="empty">No videos yet. Upload your first one!</div>'
    return open("new_profile.html").read().replace("__USER__", u).replace("__FIRST__", u[0].upper()).replace("__CARDS__", cards)

@app.route("/trending")
def trending():
    c = db()
    try:
        videos = c.execute("SELECT * FROM videos ORDER BY likes DESC, views DESC LIMIT 20").fetchall()
    except:
        try:
            videos = c.execute("SELECT * FROM videos ORDER BY rowid DESC LIMIT 20").fetchall()
        except:
            videos = []
    html = "<html><head><meta name=viewport content='width=device-width, initial-scale=1'><style>body{background:#0f0f0f;color:#fff;font-family:Arial;padding:15px;margin:0}a{color:#ff4444;text-decoration:none}.box{background:#1a1a1a;padding:15px;border-radius:12px}</style></head><body><h2 style='text-align:center;'>🔥 Trending | <a href=/admin>👑 Admin</a></h2><div style='max-width:600px;margin:auto;'>"
    for v in videos:
        try:
            vid = v[0]; title = v[2] if len(v)>2 else "Video"; user = v[1] if len(v)>1 else ""
        except:
            continue
        html += f"<div class='box'><b>{title}</b><br>by @{user}<br><a href='/watch/{vid}'>▶ Watch</a></div><br>"
    html += "<br><a href=/>Back Home</a></div></body></html>"
    return html



@app.route("/admin")
def admin():
    if "user" not in session or session["user"] != "ugadmin":
        return redirect("/login")
    html = "<html><head><meta name=viewport content='width=device-width, initial-scale=1'><style>body{background:#0f0f0f;color:#fff;font-family:Arial;padding:15px;margin:0}a{color:#ff4444;text-decoration:none}.box{background:#1a1a1a;padding:15px;border-radius:12px;margin-bottom:12px}button{background:#ff2222;color:#fff;border:none;padding:8px 14px;border-radius:8px;font-weight:bold}form{display:inline}</style></head><body><div style='max-width:600px;margin:auto;'><h2 style='text-align:center;'>👑 Admin Panel</h2>"
    html += "<h3>👥 All Users</h3>"
    try:
        conn = sqlite3.connect("users.db")
        users = conn.execute("SELECT username FROM users").fetchall()
    except:
        users = []
    for u in users:
        name = u[0]
        html += "<p>@" + name + " - "
        html += "<div class=box><b>@" + name + "</b><br><br><form method=POST action=/admin/delete_user/" + name + "><button>🗑 Delete User</button></form></div>"
    html += "<h3>🎬 All Videos</h3>"
    try:
        conn = sqlite3.connect("users.db")
        videos = conn.execute("SELECT filename,title,username FROM videos").fetchall()
    except:
        videos = []
    for v in videos:
        vid = v[0]
        title = v[1]
        user = v[2]
        html += "<p>" + title + " by @" + user + " - "
        html += "<form method=POST action=/admin/delete_video/" + vid + "><button>🗑 Delete</button></form> "
        html += "<a href=/watch/" + vid + ">Watch</a></p>"
    html += "<br><br><a href=/>⬅ Back Home</a></div></body></html>"
    return html

@app.route("/admin/delete_video/<vid>", methods=["POST"])
def admin_delete_video(vid):
    if "user" not in session or session["user"] != "tucigamobi542-cell":
        return redirect("/")
    c = db()
    try:
        c.execute("DELETE FROM videos WHERE filename=?", (vid,))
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
        c.execute("DELETE FROM videos WHERE uploader=?", (name,))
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


if __name__=="__main__": app.run(host="0.0.0.0", port=8004)
