import os, secrets, datetime, hmac
import psycopg
from flask import Response, Flask, request, render_template_string, abort, redirect, session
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
BASE="""<!doctype html><html><meta name=viewport content="width=device-width,initial-scale=1"><title>POGZ Car Rental</title><style>*{box-sizing:border-box}body{margin:0;background:#101114;color:#eee;font:16px system-ui}header,main,footer{padding:24px;max-width:1100px;margin:auto}header{display:flex;justify-content:space-between;align-items:center}a{color:#e9bd65}h1{font-size:clamp(36px,7vw,72px);line-height:1.05}h2{color:#e9bd65}.hero{padding:50px 0;border-bottom:1px solid #55472c}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:16px}article,form{background:#1c1e23;border:1px solid #51452f;border-radius:14px;padding:20px}input,select,button{font:inherit;padding:12px;border-radius:8px;margin:6px 0;width:100%}button{background:#e9bd65;color:#151515;border:0;font-weight:bold;cursor:pointer}input,select{background:#101114;color:white;border:1px solid #777}small{color:#bbb}label{display:block}table{width:100%;overflow:auto}td{padding:8px;overflow-wrap:anywhere} .contact{display:flex;gap:16px;flex-wrap:wrap;margin:18px 0}.contact a{padding:10px 16px;border:1px solid #e9bd65;border-radius:8px;text-decoration:none} .vehicle-photo{width:100%;aspect-ratio:16/10;object-fit:contain;background:#101114;border-radius:8px}</style><header><strong>POGZ / CAR RENTAL</strong><a href="/admin">Owner</a></header><main>{{ body }}</main><footer>POGZ Car Rental · <a href='tel:+639541624049'>0954 162 4049</a> · <a href='https://www.facebook.com/search/pages/?q=Pogz%20Car%20Rental' target='_blank' rel='noopener noreferrer'>Pogz Car Rental on Facebook (search)</a></footer></html>"""
from markupsafe import Markup
def page(template,**kw):
 return render_template_string(BASE,body=Markup(render_template_string(template,**kw)))
def token():
 if 'csrf' not in session: session['csrf']=secrets.token_hex(24)
 return session['csrf']
app.jinja_env.globals['token']=token
def check():
 if not hmac.compare_digest(request.form.get('csrf',''),session.get('csrf','missing')): abort(400)
@app.get('/health')
def health(): return 'ok'
@app.get('/')
def home():
 with db() as c: cars=c.execute("SELECT id,name,category,price,photo IS NOT NULL FROM cars ORDER BY id").fetchall()
 return page("""<section class=hero><small>DRIVE WITH CONFIDENCE</small><h1>Your journey.<br>Your choice.</h1><p>Find the right vehicle for your next adventure.</p><a href="#fleet">Explore our fleet →</a><div class=contact><a href='tel:+639541624049'>Call 0954 162 4049</a><a href='https://www.facebook.com/search/pages/?q=Pogz%20Car%20Rental' target='_blank' rel='noopener noreferrer'>Find us on Facebook</a></div></section><h2 id=fleet>Our fleet</h2><p>Demo vehicles and rates — confirm with the owner before travel.</p><input placeholder="Search vehicles" oninput="document.querySelectorAll('article').forEach(e=>e.hidden=!e.textContent.toLowerCase().includes(this.value.toLowerCase()))"><div class=grid>{% for car in cars %}<article>{% if car[4] %}<img class=vehicle-photo src='/photo/{{car[0]}}' alt='{{car[1]}}'>{% endif %}<small>{{car[2]}}</small><h2>{{car[1]}}</h2><p>₱{{car[3]}} / day</p><a href="/book/{{car[0]}}">Request booking →</a></article>{% endfor %}</div>""",cars=cars)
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
 return page("""<h2>Reservations</h2>{% for r in rows %}<article><p>{{r[0]}} · {{r[1]}} · {{r[2]}} to {{r[3]}}</p><p>{{r[4]}} · {{r[5]}} · ₱{{r[6]}} · {{r[7]}}</p>{% if r[7]=='Pending' %}<form method=post action="/status"><input type=hidden name=csrf value="{{token()}}"><input type=hidden name=ref value="{{r[0]}}"><button name=status value=Approved>Approve</button><button name=status value=Rejected>Reject</button></form>{% endif %}</article>{% else %}<p>No reservations yet.</p>{% endfor %}<h2>Manage fleet</h2>{% for car in cars %}<form method=post action="/vehicle" enctype="multipart/form-data"><input type=hidden name=csrf value="{{token()}}"><input type=hidden name=id value="{{car[0]}}"><input name=name required value="{{car[1]}}"><input name=category required value="{{car[2]}}"><input type=number min=1 name=price required value="{{car[3]}}">{% if car[4] %}<img class=vehicle-photo src='/photo/{{car[0]}}' alt='Current vehicle photo'>{% endif %}<label>Replace vehicle photo (JPEG, PNG or WebP)<input type=file name=photo accept='image/jpeg,image/png,image/webp'></label><button>Save vehicle</button></form>{% endfor %}<form method=post action="/vehicle" enctype="multipart/form-data"><input type=hidden name=csrf value="{{token()}}"><input name=name required placeholder="Vehicle name"><input name=category required placeholder="Category"><input type=number min=1 name=price required placeholder="Daily rate"><label>Vehicle photo (JPEG, PNG or WebP)<input type=file name=photo accept='image/jpeg,image/png,image/webp'></label><button>Add vehicle</button></form><form method=post action="/logout"><input type=hidden name=csrf value="{{token()}}"><button>Sign out</button></form>""",rows=rows,cars=cars)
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
