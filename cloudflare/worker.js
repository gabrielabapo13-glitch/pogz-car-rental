import templates from './templates.js';
const esc=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const html=(body,status=200,headers={})=>new Response(templates.base.replace('{{ body }}',()=>body),{status,headers:{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store','X-Content-Type-Options':'nosniff',...headers}});
const redirect=(url,headers={})=>new Response(null,{status:303,headers:{Location:url,...headers}});
const field=(name,label,type='text',value='')=>'<label>'+esc(label)+'<input required type="'+type+'" name="'+name+'" value="'+esc(value)+'"></label>';
const form=(action,body)=>'<form method="post" action="'+action+'">'+body+'</form>';
const button=t=>'<button>'+esc(t)+'</button>';
const token=()=>crypto.randomUUID()+crypto.randomUUID();
const digest=async s=>new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(s)));
async function equal(a,b){const x=await digest(a),y=await digest(b);let d=0;for(let i=0;i<x.length;i++)d|=x[i]^y[i];return d===0}
export default {async fetch(req,env){
 const u=new URL(req.url),p=u.pathname,post=req.method==='POST',db=env.DB;
 const q=(sql,...args)=>db.prepare(sql).bind(...args);
 const all=async(sql,...args)=>(await q(sql,...args).all()).results;
 const cookie=req.headers.get('Cookie')||'',sid=cookie.match(/(?:^|;\s*)owner=([a-f0-9-]+)/)?.[1];
 try{
 if(post&&req.headers.get('Origin')!==u.origin)return html('Invalid request origin',403);
 if(p==='/health')return new Response('ok');
 if(p==='/'){
 const cars=await all('SELECT id,name,category,price,photo IS NOT NULL AS has_photo FROM cars ORDER BY id');
 const hero=templates.home.split('{% for car in cars %}')[0].replace('Demo vehicles and rates — confirm with the owner before travel.','Contact the owner to confirm rental details.');
 return html(hero+cars.map(c=>'<article>'+(c.has_photo?'<img class="vehicle-photo" src="/photo/'+c.id+'" alt="'+esc(c.name)+'">':'<div class="photo-placeholder">Photo coming soon</div>')+'<small>'+esc(c.category)+'</small><h2>'+esc(c.name)+'</h2><p>₱'+c.price+' / day</p><a href="/book/'+c.id+'">Request booking →</a></article>').join('')+'</div>'+(!cars.length?'<p>Vehicles coming soon. Please contact the owner.</p>':''));
 }
 let m=p.match(/^\/photo\/(\d+)$/);
 if(m){const c=await q('SELECT photo,photo_type FROM cars WHERE id=?',+m[1]).first();return c?.photo?new Response(new Uint8Array(c.photo),{headers:{'Content-Type':c.photo_type,'X-Content-Type-Options':'nosniff','Cache-Control':'no-cache'}}):new Response('Not found',{status:404})}
 m=p.match(/^\/book\/(\d+)$/);
 if(m){const c=await q('SELECT id,name,price FROM cars WHERE id=?',+m[1]).first();if(!c)return html('Vehicle not found',404);
 if(!post)return html('<h2>Book '+esc(c.name)+'</h2>'+form(p,field('start','Pickup date','date')+field('end','Return date','date')+'<p id="cost">₱'+c.price+' per day</p>'+field('name','Customer name')+field('contact','Mobile number','tel')+button('Request reservation'))+'<script>document.querySelectorAll("input[type=date]").forEach(e=>e.onchange=()=>{let a=document.querySelector("[name=start]").value,b=document.querySelector("[name=end]").value,n=(Date.parse(b)-Date.parse(a))/86400000;document.getElementById("cost").textContent=n>0?"Estimated total: ₱"+n*'+c.price+':"Select dates"})</script>');
 const f=await req.formData(),a=String(f.get('start')),b=String(f.get('end')),name=String(f.get('name')||'').trim(),contact=String(f.get('contact')||'').trim(),days=(Date.parse(b)-Date.parse(a))/86400000,today=new Date(Date.now()+28800000).toISOString().slice(0,10);
 if(![a,b].every(v=>/^\d{4}-\d{2}-\d{2}$/.test(v)&&Number.isFinite(Date.parse(v))&&new Date(v).toISOString().slice(0,10)===v)||a<today||!(days>0&&days<=90)||!name||name.length>120||!/^\+?[\d ()-]{7,25}$/.test(contact))return html('Invalid booking details. Please go back and check.',400);
 const ref=crypto.randomUUID().toUpperCase(),total=days*c.price;
 try{await q("INSERT INTO bookings(ref,car,start_date,end_date,customer,contact,total,status) VALUES(?,?,?,?,?,?,?,'Pending')",ref,c.id,a,b,name,contact,total).run()}catch(e){if(String(e).includes('Vehicle unavailable'))return html('Vehicle unavailable for these dates. Please choose another date.',409);throw e}
 return html('<h2>Request received</h2><p>Reference: '+ref+'</p><p>Total: ₱'+total+'</p><p>Pending owner approval. No payment collected.</p><a href="/">Back to fleet</a>');
 }
 const auth=sid&&await q('SELECT token FROM sessions WHERE token=? AND expires>?',sid,Date.now()).first();
 if(p==='/admin'&&!auth){
 if(!post)return html('<h2>Owner login</h2>'+form('/admin',field('password','Password','password')+button('Sign in')));
 if(!env.ADMIN_PASSWORD||env.ADMIN_PASSWORD.length<16)return html('Owner password is not configured.',503);
 const f=await req.formData();if(!await equal(String(f.get('password')||''),env.ADMIN_PASSWORD))return html('Invalid password',403);
 const t=token();await q('DELETE FROM sessions WHERE expires<=?',Date.now()).run();await q('INSERT INTO sessions VALUES(?,?)',t,Date.now()+86400000).run();return redirect('/admin',{'Set-Cookie':'owner='+t+'; Path=/; Secure; HttpOnly; SameSite=Strict; Max-Age=86400'});
 }
 if(!auth)return html('Owner sign-in required. <a href="/admin">Sign in</a>',403);
 if(p==='/admin/updates'){const rows=await all('SELECT ref,status FROM bookings');return Response.json({refs:rows.map(r=>r.ref),pending:rows.filter(r=>r.status==='Pending').length},{headers:{'Cache-Control':'no-store'}})}
 if(p==='/admin'){
 const rows=await all('SELECT b.*,c.name AS vehicle FROM bookings b JOIN cars c ON c.id=b.car ORDER BY b.start_date'),cars=await all('SELECT id,name,category,price,photo IS NOT NULL AS has_photo FROM cars');
 let alert=templates.admin.split('{% for r in rows %}')[0].replace("{{rows|selectattr('7','equalto','Pending')|list|length}}",String(rows.filter(r=>r.status==='Pending').length)).replace('{{ rows|map(attribute=0)|list|tojson }}',JSON.stringify(rows.map(r=>r.ref)));
 const vehicle=c=>'<form method="post" action="/vehicle" enctype="multipart/form-data"><input type="hidden" name="id" value="'+(c.id||'')+'">'+field('name','Vehicle name','text',c.name)+field('category','Category','text',c.category)+field('price','Daily rate','number',c.price)+(c.has_photo?'<img class="vehicle-photo" src="/photo/'+c.id+'">':'')+'<label>Vehicle photo (up to 1 MB)<input type="file" name="photo" accept="image/jpeg,image/png,image/webp"></label>'+button(c.id?'Save vehicle':'Add vehicle')+'</form>';
 return html(alert+rows.map(r=>'<article><p>'+esc(r.vehicle)+' · '+esc(r.start_date)+' to '+esc(r.end_date)+'</p><p>'+esc(r.customer)+' · '+esc(r.contact)+' · ₱'+r.total+' · '+esc(r.status)+'</p><p>Reference: '+esc(r.ref)+'</p><a href="tel:'+esc(r.contact.replace(/[^+\d]/g,''))+'">Call customer</a>'+(r.status==='Pending'?form('/status','<input type="hidden" name="ref" value="'+esc(r.ref)+'"><button name="status" value="Approved">Approve</button><button name="status" value="Rejected">Reject</button>'):'')+'</article>').join('')+'<h2>Manage fleet</h2>'+cars.map(vehicle).join('')+vehicle({})+form('/logout',button('Sign out')));
 }
 if(post&&p==='/logout'){await q('DELETE FROM sessions WHERE token=?',sid).run();return redirect('/',{'Set-Cookie':'owner=; Path=/; Secure; HttpOnly; SameSite=Strict; Max-Age=0'})}
 if(post&&p==='/status'){const f=await req.formData(),s=f.get('status');if(!['Approved','Rejected'].includes(s))return html('Invalid status',400);await q("UPDATE bookings SET status=? WHERE ref=? AND status='Pending'",s,f.get('ref')).run();return redirect('/admin')}
 if(post&&p==='/vehicle'){const f=await req.formData(),id=Number(f.get('id')),name=String(f.get('name')||'').trim(),category=String(f.get('category')||'').trim(),price=Number(f.get('price')),photo=f.get('photo');if(!name||name.length>120||!category||category.length>80||!Number.isInteger(price)||price<1||price>=1000000)return html('Invalid vehicle details',400);
 let data=null,kind=null;if(photo&&typeof photo!=='string'&&photo.size){if(photo.size>1000000)return html('Photo must be under 1 MB',400);data=await photo.arrayBuffer();const x=new Uint8Array(data);kind=x[0]===255&&x[1]===216&&x[2]===255?'image/jpeg':x[0]===137&&x[1]===80&&x[2]===78&&x[3]===71?'image/png':String.fromCharCode(...x.slice(0,4))==='RIFF'&&String.fromCharCode(...x.slice(8,12))==='WEBP'?'image/webp':null;if(!kind)return html('Invalid image',400)}
 if(id){await q('UPDATE cars SET name=?,category=?,price=?,photo=COALESCE(?,photo),photo_type=COALESCE(?,photo_type) WHERE id=?',name,category,price,data,kind,id).run()}else await q('INSERT INTO cars(name,category,price,photo,photo_type) VALUES(?,?,?,?,?)',name,category,price,data,kind).run();return redirect('/admin')}
 return html('Not found',404);
 }catch(e){console.error('Request failed',String(e).slice(0,200));return html('Service temporarily unavailable. Please try again.',503)}
}};
