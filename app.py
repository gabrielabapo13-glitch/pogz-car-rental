import os, secrets, datetime, hmac, re
import psycopg
from flask import Response, Flask, request, render_template_string, abort, redirect, session, jsonify
app=Flask(__name__)
app.config['MAX_CONTENT_LENGTH']=6*1024*1024
app.secret_key=os.environ['SECRET_KEY']
def db(): return psycopg.connect(os.environ['DATABASE_URL'])
with db() as c:
 c.execute("CREATE TABLE IF NOT EXISTS cars(id serial primary key,name text,category text,price integer CHECK(price>0))")
 c.execute("ALTER TABLE cars ADD COLUMN IF NOT EXISTS photo bytea")
 c.execute("ALTER TABLE cars ADD COLUMN IF NOT EXISTS photo_type text")
 c.execute("CREATE TABLE IF NOT EXISTS bookings(ref text primary key,car integer references cars(id),start_date date,end_date date,customer text,contact text,total integer,status text default 'Pending')")
 c.execute("INSERT INTO cars(name,category,price) SELECT 'Toyota Vios','Sedan',1500 WHERE NOT EXISTS(SELECT 1 FROM cars)")
 if c.execute("SELECT count(*) FROM cars").fetchone()[0]==1:
  c.execute("INSERT INTO cars(name,category,price) VALUES ('Toyota Innova','MPV',2500),('Ford Ranger','Pickup',3500)")
BASE="""<!doctype html><html><meta name=viewport content="width=device-width,initial-scale=1"><title>POGZ Car Rental</title><style>*{box-sizing:border-box}body{margin:0;background:#101114;color:#eee;font:16px system-ui}header,main,footer{padding:24px;max-width:1100px;margin:auto}header{display:flex;justify-content:space-between;align-items:center}a{color:#e9bd65}h1{font-size:clamp(36px,7vw,72px);line-height:1.05}h2{color:#e9bd65}.hero{padding:50px 0;border-bottom:1px solid #55472c}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:16px}article,form{background:#1c1e23;border:1px solid #51452f;border-radius:14px;padding:20px}input,select,button{font:inherit;padding:12px;border-radius:8px;margin:6px 0;width:100%}button{background:#e9bd65;color:#151515;border:0;font-weight:bold;cursor:pointer}input,select{background:#101114;color:white;border:1px solid #777}small{color:#bbb}label{display:block}table{width:100%;overflow:auto}td{padding:8px;overflow-wrap:anywhere} .contact{display:flex;gap:16px;flex-wrap:wrap;margin:18px 0}.contact a{padding:10px 16px;border:1px solid #e9bd65;border-radius:8px;text-decoration:none} .vehicle-photo{width:100%;aspect-ratio:16/10;object-fit:contain;background:#101114;border-radius:8px}html{scroll-behavior:smooth}body{background:radial-gradient(ellipse at top right,#332714 0,transparent 40%),#0b0c0e}header{border-bottom:1px solid #3a3325;gap:12px}header .brand{display:flex;align-items:center;gap:12px;color:white;text-decoration:none;font-weight:900;letter-spacing:1px}header img{width:64px;height:64px;border-radius:50%;object-fit:cover}header>a:last-child{border:1px solid #75623a;padding:10px 14px;border-radius:30px;text-decoration:none;font-size:13px}.hero{position:relative;overflow:hidden;isolation:isolate;border:1px solid #66512c;border-radius:24px;padding:clamp(24px,6vw,76px);background:linear-gradient(110deg,#17191d 30%,#2b2417 100%);box-shadow:0 18px 50px #0007}.hero:before{content:'';position:absolute;z-index:-1;inset:0;background:repeating-linear-gradient(130deg,transparent 0 38px,#d8b35b0b 39px 42px,transparent 43px 70px);mask-image:linear-gradient(90deg,transparent,#000)}.hero:after{content:'';position:absolute;z-index:-1;right:-90px;bottom:-160px;width:340px;height:340px;border:30px solid #d9ac3b25;border-radius:50%;box-shadow:0 0 0 40px #d9ac3b0a}.hero small{letter-spacing:3px;color:#f4cf75;font-weight:800}.hero h1{margin:22px 0;letter-spacing:-.045em}.hero h1 span{color:#f5ca60}.hero p{color:#c8c8c8;max-width:450px}.hero>a,.grid article>a{display:inline-block;background:linear-gradient(110deg,#f9e3a1,#dca532);color:#111;padding:14px 20px;border-radius:9px;font-weight:800;text-decoration:none}.contact a:hover,header>a:last-child:hover{background:#ffffff12}.grid{gap:20px}.grid article{padding:14px;overflow:hidden;background:linear-gradient(145deg,#22242a,#141519);box-shadow:0 10px 24px #0005;transition:transform .2s,border-color .2s}.grid article:hover{transform:translateY(-3px);border-color:#e9bd65}.grid article h2{margin:10px 0;color:#fff}.grid article p{font-size:20px;font-weight:800;color:#f5ca60}.grid article>a{display:block;text-align:center}.grid article small{display:inline-block;margin-top:12px;text-transform:uppercase;letter-spacing:1px}.vehicle-photo,.photo-placeholder{aspect-ratio:16/10;width:100%;border-radius:10px;background:radial-gradient(ellipse,#33353b,#111215)}.photo-placeholder{display:grid;place-items:center;color:#b9b9b9;text-align:center;font-size:13px}.photo-placeholder svg{width:90px;display:block;margin:auto}.steps{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:12px;margin:24px 0 40px}.steps div{border:1px solid #3d372b;border-radius:12px;padding:16px;background:#151619}.steps b{color:#f4cf75;display:block;margin-bottom:6px}.section-title{margin-top:42px;font-size:32px;letter-spacing:-1px}footer{border-top:1px solid #3a3325;line-height:2;color:#aaa}button{background:linear-gradient(110deg,#f9e3a1,#dca532)}form{margin-bottom:12px}input:focus,select:focus{outline:2px solid #e9bd65}@media(max-width:600px){header,main,footer{padding:16px}.hero{padding:26px 20px}.hero h1{font-size:44px}.grid{grid-template-columns:1fr}.contact{gap:8px}.contact a{font-size:13px}header img{width:48px;height:48px}}@media(prefers-reduced-motion:reduce){*{scroll-behavior:auto!important;transition:none!important}}
/* Modern premium refresh */
:root{color-scheme:dark;--gold:#e8bd68;--gold-bright:#f6d98e;--ink:#0a0b0e;--panel:#17191f;--muted:#aeb2bb}
body{background:radial-gradient(ellipse at 80% 0%,rgba(191,145,55,.16),transparent 34%),linear-gradient(180deg,#0b0c0f,#101216 65%,#0b0c0f);color:#f6f4ef;letter-spacing:.01em}
header{max-width:1180px;padding:18px 26px;border-bottom:1px solid rgba(232,189,104,.2);backdrop-filter:blur(14px)}
header .brand{letter-spacing:.08em;font-size:15px}
header .brand img{border:1px solid rgba(232,189,104,.5);box-shadow:0 8px 24px #0008}
header>a:last-child{border-color:rgba(232,189,104,.5);font-weight:700}
main{max-width:1180px;padding:34px 26px 72px}
.hero{min-height:410px;display:flex;flex-direction:column;justify-content:center;border:1px solid rgba(232,189,104,.32);border-radius:28px;padding:clamp(30px,7vw,88px);background:linear-gradient(115deg,rgba(20,22,27,.98),rgba(36,29,18,.92));box-shadow:0 26px 80px rgba(0,0,0,.38)}
.hero small{font-size:11px;letter-spacing:.24em;color:var(--gold-bright)}
.hero h1{max-width:760px;font-size:clamp(42px,7.5vw,82px);line-height:.98;margin:24px 0;letter-spacing:-.055em}
.hero h1 span{background:linear-gradient(100deg,#fff0c4,#d9a83d);-webkit-background-clip:text;background-clip:text;color:transparent}
.hero p{font-size:clamp(16px,2vw,19px);line-height:1.7;color:#c3c5ca;max-width:510px}
.hero>a{margin-top:12px;align-self:flex-start;padding:15px 23px;border-radius:10px;box-shadow:0 8px 24px rgba(217,165,50,.18)}
.contact{margin-top:20px}
.contact a{border-color:rgba(232,189,104,.38);color:#f2d18b;background:rgba(255,255,255,.025);transition:background .2s,border-color .2s}
.contact a:hover{background:rgba(232,189,104,.1);border-color:var(--gold)}
.steps{gap:14px;margin:26px 0 52px}
.steps div{border:1px solid rgba(232,189,104,.18);background:linear-gradient(145deg,#191b20,#121418);border-radius:16px;padding:20px;line-height:1.5;color:#c9cbd0}
.steps b{font-size:12px;letter-spacing:.12em;color:var(--gold-bright)}
.section-title{font-size:clamp(28px,4vw,40px);margin:0 0 8px;letter-spacing:-.04em}
main>p{color:var(--muted);line-height:1.6}
main>input{max-width:440px;margin:22px 0 26px;padding:15px 17px;border-radius:12px;background:#15171c;border-color:#3b3d43}
.grid{gap:22px}
.grid article{border:1px solid rgba(232,189,104,.18);border-radius:18px;padding:15px;background:linear-gradient(155deg,#202228,#131519);box-shadow:0 16px 36px #0005}
.grid article:hover{border-color:rgba(232,189,104,.7);transform:translateY(-4px)}
.vehicle-photo,.photo-placeholder{border-radius:12px}
.grid article small{color:#d9bd7d;font-size:10px;letter-spacing:.16em}
.grid article h2{font-size:22px;letter-spacing:-.02em}
.grid article p{font-size:21px;color:#f3ce79}
.grid article>a{border-radius:10px;margin-top:8px}
form{border:1px solid rgba(232,189,104,.2);border-radius:16px;background:linear-gradient(145deg,#1b1d22,#121418);padding:22px}
input,select{border-radius:10px;padding:13px 14px;border-color:#41434a}
input:focus,select:focus{outline:2px solid var(--gold);outline-offset:2px}
button{border-radius:10px;padding:14px 18px;transition:filter .2s,transform .2s}
button:hover{filter:brightness(1.08);transform:translateY(-1px)}
h2{letter-spacing:-.025em}
footer{max-width:1180px;padding:24px 26px 34px;border-color:rgba(232,189,104,.18);font-size:13px}
a:focus-visible,button:focus-visible{outline:2px solid var(--gold-bright);outline-offset:3px}
@media(max-width:600px){header,main,footer{padding-left:18px;padding-right:18px}.hero{min-height:360px;padding:30px 22px;border-radius:20px}.hero h1{font-size:clamp(42px,12vw,58px)}.steps{grid-template-columns:1fr;gap:10px;margin-bottom:40px}.steps div{padding:15px}.grid{grid-template-columns:1fr;gap:16px}.grid article{padding:13px}}
@media(prefers-reduced-motion:reduce){*,*:before,*:after{transition:none!important;scroll-behavior:auto!important}}
</style><header><a class=brand href="/"><img src="data:image/webp;base64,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" alt="POGZ logo"><span>POGZ<br><small>CAR RENTAL</small></span></a><a href="/admin">Owner</a></header><main>{{ body }}</main><footer>POGZ Car Rental · <a href='tel:+639541624049'>0954 162 4049</a> · <a href='https://www.facebook.com/share/18sQACb5Z4/' target='_blank' rel='noopener noreferrer'>Pogz Car Rental on Facebook</a></footer></html>"""
from markupsafe import Markup
def page(template,**kw):
 return render_template_string(BASE,body=Markup(render_template_string(template,**kw)))
def token():
 if 'csrf' not in session: session['csrf']=secrets.token_hex(24)
 return session['csrf']
app.jinja_env.globals['token']=token
def phone(value):
 value=re.sub(r'[\s()-]','',value or '')
 return value if re.fullmatch(r'\+?[0-9]{7,15}',value) else ''
app.jinja_env.globals['phone']=phone
@app.get('/admin/updates')
def admin_updates():
 if not session.get('admin'): abort(403)
 with db() as c: rows=c.execute("SELECT ref,status FROM bookings").fetchall()
 response=jsonify(refs=[r[0] for r in rows],pending=sum(r[1]=='Pending' for r in rows))
 response.headers['Cache-Control']='no-store'
 return response
def check():
 if not hmac.compare_digest(request.form.get('csrf',''),session.get('csrf','missing')): abort(400)
@app.get('/health')
def health(): return 'ok'
@app.get('/')
def home():
 with db() as c: cars=c.execute("SELECT id,name,category,price,photo IS NOT NULL FROM cars ORDER BY id").fetchall()
 return page("""<section class=hero><small>DRIVE WITH CONFIDENCE</small><h1>Your journey.<br><span>Your choice.</span></h1><p>Find the right vehicle for your next adventure.</p><a href="#fleet">Explore our fleet →</a><div class=contact><a href='tel:+639541624049'>Call 0954 162 4049</a><a href='https://www.facebook.com/share/18sQACb5Z4/' target='_blank' rel='noopener noreferrer'>Find us on Facebook</a></div></section><div class=steps><div><b>01 / Choose</b>Find your vehicle</div><div><b>02 / Reserve</b>Select rental dates</div><div><b>03 / Confirm</b>Wait for owner approval</div></div><h2 class=section-title id=fleet>Explore our fleet</h2><p>Demo vehicles and rates — confirm with the owner before travel.</p><input placeholder="Search vehicles" oninput="document.querySelectorAll('article').forEach(e=>e.hidden=!e.textContent.toLowerCase().includes(this.value.toLowerCase()))"><div class=grid>{% for car in cars %}<article>{% if car[4] %}<img class=vehicle-photo src='/photo/{{car[0]}}' alt='{{car[1]}}' loading=lazy>{% else %}<div class=photo-placeholder><div><svg viewBox='0 0 100 50' fill='none' stroke='#b99b59' stroke-width='2'><path d='M8 35V25L20 21 32 9H68L81 22 92 26V35H8Z'/><circle cx='25' cy='35' r='7' fill='#151619'/><circle cx='75' cy='35' r='7' fill='#151619'/></svg>Photo coming soon</div></div>{% endif %}<small>{{car[2]}}</small><h2>{{car[1]}}</h2><p>₱{{car[3]}} / day</p><a href="/book/{{car[0]}}">Request booking →</a></article>{% endfor %}</div>""",cars=cars)
@app.route('/book/<int:car>',methods=['GET','POST'])
def book(car):
 with db() as c:
  v=c.execute("SELECT id,name,category,price,photo IS NOT NULL FROM cars WHERE id=%s",(car,)).fetchone()
  if not v: abort(404)
  if request.method=='POST':
   check()
   try: a,b=[datetime.date.fromisoformat(request.form[k]) for k in ('start','end')]
   except (ValueError,KeyError): abort(400)
   if a<datetime.date.today() or b<=a or (b-a).days>90: return 'Invalid rental dates',400
   name=request.form.get('name','').strip(); contact=request.form.get('contact','').strip()
   if not name or not contact or len(name)>120 or len(contact)>160: abort(400)
   c.execute("SELECT id FROM cars WHERE id=%s FOR UPDATE",(car,))
   if c.execute("SELECT 1 FROM bookings WHERE car=%s AND status IN ('Pending','Approved') AND start_date<%s AND end_date>%s",(car,b,a)).fetchone(): return 'Vehicle unavailable for those dates. Please choose another date.',409
   ref=secrets.token_hex(8).upper(); total=(b-a).days*v[3]
   c.execute("INSERT INTO bookings VALUES (%s,%s,%s,%s,%s,%s,%s,'Pending')",(ref,car,a,b,name,contact,total))
   return page("<h2>Request received</h2><p>Reference: {{ref}}</p><p>Total: ₱{{total}}</p><p>Pending owner approval. No payment collected.</p><a href='/'>Back to fleet</a>",ref=ref,total=total)
 return page("""<h2>Book {{v[1]}}</h2><form method=post><input type=hidden name=csrf value="{{token()}}"><label>Pickup date<input required type=date name=start id=a></label><label>Return date<input required type=date name=end id=b></label><p id=cost>₱{{v[3]}} per day</p><label>Name<input required name=name maxlength=120></label><label>Contact number or email<input required name=contact maxlength=160></label><button>Request reservation</button></form><script>function calc(){let n=(new Date(b.value)-new Date(a.value))/86400000;cost.textContent=n>0?'Estimated total: ₱'+n*{{v[3]}}:'Select rental dates'}a.onchange=b.onchange=calc</script>""",v=v)
@app.route('/admin',methods=['GET','POST'])
def admin():
 if request.method=='POST':
  check()
  if hmac.compare_digest(request.form.get('password',''),os.environ['ADMIN_PASSWORD']): session['admin']=True
  else: return 'Invalid password',403
 if not session.get('admin'): return page('<h2>Owner login</h2><form method=post><input type=hidden name=csrf value="{{token()}}"><input type=password name=password required placeholder="Password"><button>Sign in</button></form>')
 with db() as c: rows=c.execute("SELECT b.ref,c.name,b.start_date,b.end_date,b.customer,b.contact,b.total,b.status FROM bookings b JOIN cars c ON c.id=b.car ORDER BY b.start_date").fetchall(); cars=c.execute("SELECT id,name,category,price,photo IS NOT NULL FROM cars").fetchall()
 return page("""<h2>Reservations</h2><article><h2 id=pending>{{rows|selectattr('7','equalto','Pending')|list|length}} pending bookings</h2><p id=alert role=status>Checking for new bookings every 15 seconds.</p><button type=button id=sound>Enable notification sound</button><a href='/admin'>Refresh reservations</a></article><script>let seen=new Set({{ rows|map(attribute=0)|list|tojson }}), audio;document.getElementById('sound').onclick=async()=>{try{audio=new (window.AudioContext||window.webkitAudioContext)();await audio.resume();document.getElementById('sound').textContent='Sound enabled'}catch(e){document.getElementById('sound').textContent='Sound unavailable'}};async function poll(){try{const res=await fetch('/admin/updates',{cache:'no-store'});if(!res.ok)throw Error();const d=await res.json();document.getElementById('pending').textContent=d.pending+' pending bookings';const fresh=d.refs.filter(x=>!seen.has(x));if(fresh.length){fresh.forEach(x=>seen.add(x));document.getElementById('alert').textContent='New booking received! Tap Refresh reservations to view.';if(audio&&audio.state==='running'){const o=audio.createOscillator(),g=audio.createGain();o.connect(g);g.connect(audio.destination);g.gain.value=.15;o.frequency.value=660;o.start();o.stop(audio.currentTime+.35)}}}catch(e){document.getElementById('alert').textContent='Connection interrupted. Rechecking shortly.'}finally{setTimeout(poll,15000)}}setTimeout(poll,15000);</script>{% for r in rows %}<article><p>{{r[0]}} · {{r[1]}} · {{r[2]}} to {{r[3]}}</p><p>{{r[4]}} · {{r[5]}} · ₱{{r[6]}} · {{r[7]}}</p>{% if phone(r[5]) %}<p><a href='tel:{{phone(r[5])}}'>Call customer</a></p>{% endif %}{% if r[7]=='Pending' %}<form method=post action="/status"><input type=hidden name=csrf value="{{token()}}"><input type=hidden name=ref value="{{r[0]}}"><button name=status value=Approved>Approve</button><button name=status value=Rejected>Reject</button></form>{% endif %}</article>{% else %}<p>No reservations yet.</p>{% endfor %}<h2>Manage fleet</h2>{% for car in cars %}<form method=post action="/vehicle" enctype="multipart/form-data"><input type=hidden name=csrf value="{{token()}}"><input type=hidden name=id value="{{car[0]}}"><input name=name required value="{{car[1]}}"><input name=category required value="{{car[2]}}"><input type=number min=1 name=price required value="{{car[3]}}">{% if car[4] %}<img class=vehicle-photo src='/photo/{{car[0]}}' alt='Current vehicle photo'>{% endif %}<label>Replace vehicle photo (JPEG, PNG or WebP)<input type=file name=photo accept='image/jpeg,image/png,image/webp'></label><button>Save vehicle</button></form>{% endfor %}<form method=post action="/vehicle" enctype="multipart/form-data"><input type=hidden name=csrf value="{{token()}}"><input name=name required placeholder="Vehicle name"><input name=category required placeholder="Category"><input type=number min=1 name=price required placeholder="Daily rate"><label>Vehicle photo (JPEG, PNG or WebP)<input type=file name=photo accept='image/jpeg,image/png,image/webp'></label><button>Add vehicle</button></form><form method=post action="/logout"><input type=hidden name=csrf value="{{token()}}"><button>Sign out</button></form>""",rows=rows,cars=cars)
@app.post('/status')
def status():
 if not session.get('admin'): abort(403)
 check()
 s=request.form.get('status')
 if s not in ('Approved','Rejected'): abort(400)
 with db() as c: c.execute("UPDATE bookings SET status=%s WHERE ref=%s AND status='Pending'",(s,request.form.get('ref')))
 return redirect('/admin')
@app.get('/photo/<int:car>')
def photo(car):
 with db() as c: row=c.execute('SELECT photo,photo_type FROM cars WHERE id=%s',(car,)).fetchone()
 if not row or not row[0]: abort(404)
 return Response(bytes(row[0]),mimetype=row[1],headers={'Cache-Control':'no-cache','X-Content-Type-Options':'nosniff'})
@app.post('/vehicle')
def vehicle():
 if not session.get('admin'): abort(403)
 check()
 try: price=int(request.form['price'])
 except (ValueError,KeyError): abort(400)
 if not 0<price<1000000: abort(400)
 vals=(request.form['name'][:120],request.form['category'][:80],price)
 upload=request.files.get('photo'); data=None; kind=None
 if upload and upload.filename:
  data=upload.read(5*1024*1024+1)
  if len(data)>5*1024*1024: return 'Photo must be under 5 MB',400
  if data.startswith(b'\xff\xd8\xff'): kind='image/jpeg'
  elif data.startswith(b'\x89PNG\r\n\x1a\n'): kind='image/png'
  elif data[:4]==b'RIFF' and data[8:12]==b'WEBP': kind='image/webp'
  else: return 'Please upload JPEG, PNG or WebP',400
 with db() as c:
  if request.form.get('id'):
   cid=int(request.form['id']); c.execute('UPDATE cars SET name=%s,category=%s,price=%s WHERE id=%s',(*vals,cid))
  else: cid=c.execute('INSERT INTO cars(name,category,price) VALUES (%s,%s,%s) RETURNING id',vals).fetchone()[0]
  if data: c.execute('UPDATE cars SET photo=%s,photo_type=%s WHERE id=%s',(data,kind,cid))
 return redirect('/admin')
@app.post('/logout')
def logout():
 check();session.clear();return redirect('/')
app.config.update(SESSION_COOKIE_SECURE=True,SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE='Lax')
