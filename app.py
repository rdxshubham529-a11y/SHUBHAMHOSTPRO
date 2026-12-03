# SHUBHAMHOSTPRO# app.py - ANSH HOSTING PANEL - LOGIN + UPLOAD + 24/7 RUN
import os, zipfile, subprocess, time, json, shutil, signal, hashlib
from flask import Flask, request, redirect, session, render_template_string, send_file, jsonify

app = Flask(__name__)
app.secret_key = "ANSH_HOSTING_SECRET_CHANGE_THIS_12345"  # isko change kar de

# ===== LOGIN - HASHED =====
# User: ANSH001X , Pass: ANSH
ADMIN_USER = "ANSH001X"
ADMIN_PASS_HASH = hashlib.sha256("ANSH".encode()).hexdigest()  # ANSH ka hash

BASE = "users_bots"
os.makedirs(BASE, exist_ok=True)

# Process track karne ke liye
PROCS = {}  # bot_name -> Popen object

def is_login():
    return session.get("user") == ADMIN_USER

def get_bots():
    bots=[]
    if not os.path.exists(BASE): return bots
    for name in os.listdir(BASE):
        p=os.path.join(BASE, name)
        if os.path.isdir(p):
            files=os.listdir(p)
            status="🟢 RUNNING" if name in PROCS and PROCS[name].poll() is None else "🔴 STOPPED"
            # log
            log_txt=""
            log_path=os.path.join(p, "bot.log")
            if os.path.exists(log_path):
                try:
                    with open(log_path,"r",errors="ignore") as f:
                        lines=f.readlines()[-20:]
                        log_txt="".join(lines)
                except: log_txt="No log"
            bots.append({"name":name, "files":files, "status":status, "log":log_txt})
    return bots

# ===== PREMIUM CSS =====
STYLE = """
<style>
*{margin:0;padding:0;box-sizing:border-box;font-family:Arial}
body{background:#070b18;color:#fff}
nav{display:flex;justify-content:space-between;padding:18px 5%;background:#0e1530;border-bottom:1px solid #222}
nav b{font-size:24px;color:#00e5ff} nav b span{color:#ff0055}
.card{background:#111a35;border:1px solid #222;padding:25px;border-radius:20px;margin:15px 0}
.btn{background:#00e5ff;color:#000;padding:12px 22px;border-radius:12px;border:none;font-weight:bold;cursor:pointer;text-decoration:none;display:inline-block}
.btn-red{background:#ff0055;color:#fff;padding:10px 18px;border-radius:12px;border:none;font-weight:bold;cursor:pointer;text-decoration:none;display:inline-block}
.btn-green{background:#00ff88;color:#000;padding:10px 18px;border-radius:12px;border:none;font-weight:bold;cursor:pointer;text-decoration:none;display:inline-block}
input{padding:13px;width:100%;margin:8px 0;border-radius:12px;border:none;background:#0a0f1e;color:#fff;border:1px solid #333}
pre{background:#000;color:#00ff88;padding:15px;border-radius:12px;overflow:auto;max-height:300px;font-size:13px}
.badge{padding:5px 12px;border-radius:20px;font-size:12px}
.wrap{max-width:900px;margin:0 auto;padding:20px}
.login-box{max-width:400px;margin:80px auto;background:#111a35;padding:35px;border-radius:25px;text-align:center;border:1px solid #00e5ff33}
</style>
"""

LOGIN_HTML = STYLE + """
<div class="login-box">
<h1>👑 <span style="color:#00e5ff">ANSH</span> <span style="color:#ff0055">HOSTING</span></h1>
<p style="color:#aaa;margin:15px 0">Premium Bot Hosting Panel<br>Login to Continue</p>
{% if err %}<p style="color:#ff0055">{{err}}</p>{% endif %}
<form method="post">
<input name="username" placeholder="👤 Username - ANSH001X" required>
<input name="password" type="password" placeholder="🔑 Password" required>
<button class="btn" style="width:100%">🚀 LOGIN</button>
</form>
<p style="color:#666;font-size:12px;margin-top:15px">24/7 Bot Hosting • PY / ZIP Support</p>
</div>
"""

PANEL_HTML = STYLE + """
<nav><b>ANSH <span>HOSTING</span> 👑</b><div><a href="/logout" style="color:#ff0055;text-decoration:none">Logout</a></div></nav>
<div class="wrap">
<h2>🔥 Welcome, ANSH001X</h2>
<p style="color:#aaa">Apna Bot Upload Karo - 24/7 Run Hoga</p>

<div class="card">
<h3>📤 Upload New Bot</h3>
<p style="color:#aaa;font-size:13px">.py file ya .zip file upload karo. ZIP me main file ka naam <b>bot.py / main.py / app.py</b> hona chahiye.</p>
<form action="/upload" method="post" enctype="multipart/form-data">
<input name="bot_name" placeholder="Bot Ka Naam - jaise decoder-bot" required>
<input type="file" name="file" accept=".py,.zip" required>
<input name="requirements" placeholder="Requirements - jaise python-telegram-bot (optional)">
<button class="btn">⬆️ Upload & Install</button>
</form>
</div>

{% for b in bots %}
<div class="card">
<div style="display:flex;justify-content:space-between"><h3>🤖 {{b.name}}</h3><span>{{b.status}}</span></div>
<p style="color:#aaa;font-size:13px">Files: {{b.files}}</p>
<div style="margin:12px 0;display:flex;gap:10px;flex-wrap:wrap">
<a class="btn-green" href="/start/{{b.name}}">▶️ START</a>
<a class="btn-red" href="/stop/{{b.name}}">⏹️ STOP</a>
<a class="btn" href="/restart/{{b.name}}">🔄 RESTART</a>
<a class="btn-red" href="/delete/{{b.name}}" onclick="return confirm('Delete?')">🗑️ DELETE</a>
<a class="btn" href="/logs/{{b.name}}">📋 LOGS</a>
</div>
<pre>{{b.log}}</pre>
</div>
{% endfor %}
{% if not bots %}<div class="card" style="text-align:center;color:#aaa">Abhi koi bot nahi hai. Upar se upload karo 👆</div>{% endif %}
</div>
"""

# ===== ROUTES =====
@app.route("/", methods=["GET","POST"])
def login():
    if is_login(): return redirect("/panel")
    err=""
    if request.method=="POST":
        u=request.form.get("username","").strip()
        p=request.form.get("password","").strip()
        if u==ADMIN_USER and hashlib.sha256(p.encode()).hexdigest()==ADMIN_PASS_HASH:
            session["user"]=u
            return redirect("/panel")
        else:
            err="❌ Wrong Username / Password"
    return render_template_string(LOGIN_HTML, err=err)

@app.route("/panel")
def panel():
    if not is_login(): return redirect("/")
    return render_template_string(PANEL_HTML, bots=get_bots())

@app.route("/logout")
def logout():
    session.clear(); return redirect("/")

@app.route("/upload", methods=["POST"])
def upload():
    if not is_login(): return redirect("/")
    bot_name=request.form.get("bot_name","").strip().replace(" ","-").lower()
    req_txt=request.form.get("requirements","").strip()
    f=request.files.get("file")
    if not bot_name or not f: return "Bot name / file missing"
    # Sirf py / zip allow - safety
    if not f.filename.lower().endswith((".py",".zip")):
        return "Sirf .py / .zip allow hai"
    folder=os.path.join(BASE, bot_name)
    if os.path.exists(folder): shutil.rmtree(folder)
    os.makedirs(folder, exist_ok=True)
    filepath=os.path.join(folder, f.filename)
    f.save(filepath)
    # ZIP ho to unzip
    if filepath.endswith(".zip"):
        try:
            with zipfile.ZipFile(filepath,"r") as z: z.extractall(folder)
            os.remove(filepath)
        except Exception as e: return f"ZIP Error: {e}"
    else:
        # .py ko bot.py bana do
        os.rename(filepath, os.path.join(folder, "bot.py"))
    # requirements.txt banao
    if req_txt:
        with open(os.path.join(folder,"requirements.txt"),"w") as rf: rf.write(req_txt)
    # requirements install karo (agar hai to)
    req_path=os.path.join(folder,"requirements.txt")
    if os.path.exists(req_path):
        subprocess.Popen(["pip","install","-r",req_path], stdout=open(os.path.join(folder,"bot.log"),"a"), stderr=subprocess.STDOUT)
    return redirect("/panel")

@app.route("/start/<name>")
def start_bot(name):
    if not is_login(): return redirect("/")
    folder=os.path.join(BASE, name)
    # main file dhoondho
    main_file=None
    for cand in ["bot.py","main.py","app.py","BOT.PY"]:
        if os.path.exists(os.path.join(folder,cand)):
            main_file=cand; break
    if not main_file:
        # folder me koi bhi .py
        for fn in os.listdir(folder):
            if fn.endswith(".py"): main_file=fn; break
    if not main_file: return "Main .py file nahi mili"
    # Agar pehle se chal raha hai to pehle stop
    if name in PROCS and PROCS[name].poll() is None:
        return redirect("/panel")
    log_file=open(os.path.join(folder,"bot.log"),"a")
    # Bot ko alag process me chalao - 24/7
    proc=subprocess.Popen(["python", main_file], cwd=folder, stdout=log_file, stderr=subprocess.STDOUT)
    PROCS[name]=proc
    return redirect("/panel")

@app.route("/stop/<name>")
def stop_bot(name):
    if not is_login(): return redirect("/")
    if name in PROCS:
        try: PROCS[name].terminate()
        except: pass
    return redirect("/panel")

@app.route("/restart/<name>")
def restart_bot(name):
    if not is_login(): return redirect("/")
    if name in PROCS:
        try: PROCS[name].terminate()
        except: pass
    return redirect(f"/start/{name}")

@app.route("/delete/<name>")
def delete_bot(name):
    if not is_login(): return redirect("/")
    if name in PROCS:
        try: PROCS[name].terminate()
        except: pass
        PROCS.pop(name, None)
    folder=os.path.join(BASE, name)
    if os.path.exists(folder): shutil.rmtree(folder)
    return redirect("/panel")

@app.route("/logs/<name>")
def logs(name):
    if not is_login(): return redirect("/")
    folder=os.path.join(BASE, name)
    log_path=os.path.join(folder,"bot.log")
    txt=""
    if os.path.exists(log_path):
        with open(log_path,"r",errors="ignore") as f: txt=f.read()[-5000:]
    return f"<pre>{txt}</pre><br><a href='/panel'>Back</a>"

# UptimeRobot ke liye ping - Render ko jagaye rakhne ke liye
@app.route("/ping")
def ping():
    return "OK - ANSH HOSTING LIVE"

if __name__=="__main__":
    app.run(host="0.0.0.0", port=10000)
