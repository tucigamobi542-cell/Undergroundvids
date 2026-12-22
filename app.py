from flask import Flask, Response
import os

app = Flask(__name__)

SUPABASE_URL = "https://divnfxtvwnsszrypzxyp.supabase.co"
SUPABASE_KEY = "sb_publishable_IemBfmzX0uBJ15sMtykvTg_b4nd7di4"

HTML = r"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>UNDERGROUNDVIDS</title>
<script src="https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2"></script>
<style>
*{box-sizing:border-box}body{margin:0;background:#0a0a0a;color:#fff;font-family:Arial,sans-serif}
header{position:sticky;top:0;background:#111;padding:12px 16px;display:flex;gap:10px;align-items:center;z-index:10}
.logo{font-weight:900;font-size:22px;letter-spacing:1px} .logo span{color:#ff2d55}
input,button{padding:10px;border-radius:8px;border:0} input{background:#222;color:#fff;width:100%}
button{background:#ff2d55;color:#fff;font-weight:700;cursor:pointer}
.wrap{max-width:900px;margin:auto;padding:16px}
.card{background:#161616;border:1px solid #222;border-radius:14px;padding:14px;margin:14px 0}
video{width:100%;border-radius:10px;background:#000}
.row{display:flex;gap:8px} .muted{color:#aaa;font-size:13px}
.hidden{display:none} .tabs{display:flex;gap:8px;margin:14px 0} .tabs button{background:#222} .tabs button.active{background:#ff2d55}
</style></head>
<body>
<header><div class="logo">UNDERGROUND<span>VIDS</span></div><div style="flex:1"></div><span id="userEmail" class="muted"></span><button id="logoutBtn" class="hidden">Logout</button></header>
<div class="wrap">
<div class="tabs"><button id="tabFeed" class="active" onclick="show('feed')">Feed</button><button id="tabUpload" onclick="show('upload')">Upload</button><button id="tabAuth" onclick="show('auth')">Login / Signup</button></div>

<div id="feedView">
   <input id="search" oninput="loadVideos()" placeholder="Search videos...">
<div id="feed"></div><p id="feedMsg" class="muted"></p>
</div>

<div id="uploadView" class="hidden"><div class="card">
<h3>Upload Video</h3><p class="muted">You must be logged in. File goes to Supabase Storage bucket <b>videos</b>.</p>
<input id="title" placeholder="Video title"><br><br>
<input type="file" id="file" accept="video/*"><br><br>
<button onclick="upload()">Upload</button><p id="upMsg" class="muted"></p>
</div></div>

<div id="authView" class="hidden"><div class="card">
<h3>Login / Signup</h3>
<input id="email" placeholder="Email"><br><br>
<input id="password" type="password" placeholder="Password"><br><br>
<div class="row"><button onclick="signup()">Sign Up</button><button onclick="login()">Login</button></div>
<p id="authMsg" class="muted"></p>
</div></div>
</div>

<script>
const sb = window.supabase.createClient("__URL__","__KEY__");
function show(v){
  for(let x of ['feed','upload','auth']) document.getElementById(x+'View').classList.toggle('hidden', x!==v);
  for(let x of ['feed','upload','auth']) document.getElementById('tab'+x[0].toUpperCase()+x.slice(1)).classList.toggle('active', x===v);
}
async function refreshUser(){
  const {data:{user}} = await sb.auth.getUser();
  document.getElementById('userEmail').textContent = user ? user.email : 'Not logged in';
  document.getElementById('logoutBtn').classList.toggle('hidden', !user);
}
document.getElementById('logoutBtn').onclick = async()=>{ await sb.auth.signOut(); refreshUser(); };
async function signup(){
  const {error} = await sb.auth.signUp({email:email.value, password:password.value});
  document.getElementById('authMsg').textContent = error ? error.message : 'Check your email to confirm, then Login.';
  refreshUser();
}
async function login(){
  const {error} = await sb.auth.signInWithPassword({email:email.value, password:password.value});
  document.getElementById('authMsg').textContent = error ? error.message : 'Logged in!';
  refreshUser(); if(!error) show('feed');
async function loadVideos(){
  try{
    var feed = document.getElementById('feed');
    if(feed) feed.innerHTML = '<p>Loading videos...</p>';
    var sEl = document.getElementById('search');
    var q = sEl ? sEl.value.toLowerCase() : '';
    var res = await sb.from('videos').select('*').order('created_at',{ascending:false}).limit(50);
    if(res.error){ if(feed) feed.innerHTML = '<p>Error: '+res.error.message+'</p>'; return; }
    var data = res.data || [];
    var list = [];
    for(var i=0;i<data.length;i++){ var t=(data[i].title||'').toLowerCase(); if(!q || t.indexOf(q)!==-1) list.push(data[i]); }
    if(!list.length){ if(feed) feed.innerHTML = '<p>No videos yet. Be the first to upload.</p>'; return; }
    var html = '';
    for(var j=0;j<list.length;j++){
      var v = list[j];
      html += '<div class="card"><video controls src="'+v.video_url+'"></video><h3>'+String(v.title||'Untitled').replace(/</g,'&lt;')+'</h3><p>'+new Date(v.created_at).toLocaleString()+'</p><div id="like-'+v.id+'">Loading likes...</div><div id="com-'+v.id+'">Loading comments...</div></div>';
    }
    if(feed) feed.innerHTML = html;
    for(var k=0;k<list.length;k++){ loadLikes(list[k].id); loadComments(list[k].id); }
  }catch(e){ var f=document.getElementById('feed'); if(f) f.innerHTML='<p>JS Error: '+e.message+'</p>'; }
}
async function loadLikes(vid){
  var r = await sb.from('likes').select('*').eq('video_id',vid);
  var el = document.getElementById('like-'+vid);
  if(!el) return;
  var count = r.data ? r.data.length : 0;
  el.innerHTML = '<button onclick="toggleLike('+vid+',this)">❤️ '+count+' Like</button>';
}
async function toggleLike(vid,btn){
  var u = await sb.auth.getUser();
  if(!u.data.user){ alert('Please login first'); return; }
  var uid = u.data.user.id;
  var chk = await sb.from('likes').select('*').eq('video_id',vid).eq('user_id',uid);
  if(chk.data && chk.data.length){ await sb.from('likes').delete().eq('video_id',vid).eq('user_id',uid); }
  else { var ins = await sb.from('likes').insert([{video_id:vid,user_id:uid}]); if(ins.error){ alert(ins.error.message); return; } }
  loadLikes(vid);
}
async function loadComments(vid){
  var r = await sb.from('comments').select('*').eq('video_id',vid).order('created_at',{ascending:true});
  var el = document.getElementById('com-'+vid);
  if(!el) return;
  var h = '<b>Comments</b><br>';
  var cs = r.data || [];
  for(var i=0;i<cs.length;i++){ h += '<div>'+String(cs[i].text||'').replace(/</g,'&lt;')+'</div>'; }
  h += '<input id="c-'+vid+'" placeholder="Write a comment..."><button onclick="addComment('+vid+')">Post</button>';
  el.innerHTML = h;
}
async function addComment(vid){
  var u = await sb.auth.getUser();
  if(!u.data.user){ alert('Please login first'); return; }
  var inp = document.getElementById('c-'+vid);
  var text = inp.value.trim(); if(!text) return;
  var ins = await sb.from('comments').insert([{video_id:vid,user_id:u.data.user.id,text:text}]);
  if(ins.error){ alert(ins.error.message); return; }
  loadComments(vid);
}
async function upload(){
  const {data:{user}} = await sb.auth.getUser();
  if(!user){ document.getElementById('upMsg').textContent='Please login first.'; show('auth'); return; }
  const f = document.getElementById('file').files[0];
  if(!f){ document.getElementById('upMsg').textContent='Choose a video file first.'; return; }
  document.getElementById('upMsg').textContent='Uploading...';
  const path = user.id + '/' + Date.now() + '_' + f.name.replace(/[^a-zA-Z0-9._-]/g,'_');
  const {error:upErr} = await sb.storage.from('videos').upload(path, f, {upsert:false});
  if(upErr){ document.getElementById('upMsg').textContent='Storage error: '+upErr.message+' — create a public Storage bucket named videos.'; return; }
  const {data:pub} = sb.storage.from('videos').getPublicUrl(path);
  const {error:dbErr} = await sb.from('videos').insert([{title:document.getElementById('title').value||f.name, video_url:pub.publicUrl, user_id:user.id}]);
  if(dbErr){ document.getElementById('upMsg').textContent='Saved file but DB error: '+dbErr.message; return; }
  document.getElementById('upMsg').textContent='Uploaded!';
  show('feed'); loadVideos();
}
refreshUser(); loadVideos();
sb.auth.onAuthStateChange(()=>refreshUser());
</script></body></html>"""

HTML = HTML.replace("__URL__", SUPABASE_URL).replace("__KEY__", SUPABASE_KEY)

@app.route("/")
def home():
    return Response(HTML, mimetype="text/html")

@app.route("/health")
def health():
    return "ok"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
