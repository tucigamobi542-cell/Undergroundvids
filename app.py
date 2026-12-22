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
  const sEl = document.getElementById('search');
  const q = sEl ? sEl.value.toLowerCase() : '';
  const {data, error} = await sb.from('videos').select('*').order('created_at',{ascending:false}).limit(50);
  if(error){ document.getElementById('feedMsg').textContent = 'Videos table error: '+error.message; return; }
  const {data:{user}} = await sb.auth.getUser();
  const {data:likes} = await sb.from('likes').select('video_id,user_id');
  const {data:comments} = await sb.from('comments').select('*').order('created_at',{ascending:true}).limit(200);
  let list = (data||[]).filter(v => !q || (v.title||'').toLowerCase().includes(q));
  document.getElementById('feed').innerHTML = list.length ? list.map(v=>{
    const vl=(likes||[]).filter(l=>l.video_id==v.id);
    const vc=(comments||[]).filter(c=>c.video_id==v.id);
    const liked = user && vl.some(l=>l.user_id==user.id);
    const esc=(t)=>String(t||'').replace(/</g,'&lt;');
    return `<div class="card"><video controls src="${v.video_url}"></video><h3>${esc(v.title||'Untitled')}</h3><p class="muted">${new Date(v.created_at).toLocaleString()}</p>
    <div class="row"><button class="likeBtn ${liked?'liked':''}" onclick="toggleLike(${v.id},this)">❤️ ${vl.length} Like${vl.length==1?'':'s'}</button></div>
    <div style="margin-top:10px"><b>Comments (${vc.length})</b><div>${vc.length?vc.map(c=>`<div class="comment"><b>${esc(c.user_id||'User').slice(0,8)}...</b><br>${esc(c.text)}<br><span class="muted">${new Date(c.created_at).toLocaleString()}</span></div>`).join(''):'<p class="muted">No comments yet. Be the first!</p>'}</div>
    <div class="row" style="margin-top:8px"><input id="c-${v.id}" placeholder="Write a comment..."><button onclick="addComment(${v.id})">Post</button></div></div></div>`;
  }).join('') : '<p class="muted">No videos yet. Be the first to upload.</p>';
}
async function toggleLike(videoId, btn){
  const {data:{user}} = await sb.auth.getUser();
  if(!user){ alert('Please login first to like.'); show('auth'); return; }
  if(btn.classList.contains('liked')){ await sb.from('likes').delete().eq('video_id',videoId).eq('user_id',user.id); }
  else { const {error}=await sb.from('likes').insert([{video_id:videoId,user_id:user.id}]); if(error){ alert(error.message); return; } }
  loadVideos();
}
async function addComment(videoId){
  const {data:{user}} = await sb.auth.getUser();
  if(!user){ alert('Please login first to comment.'); show('auth'); return; }
  const inp=document.getElementById('c-'+videoId); const text=inp.value.trim();
  if(!text) return;
  const {error}=await sb.from('comments').insert([{video_id:videoId,user_id:user.id,text}]);
  if(error){ alert(error.message); return; }
  loadVideos();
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
