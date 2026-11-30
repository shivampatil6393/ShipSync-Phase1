import sqlite3, json, secrets, hashlib, hmac, os, re, base64
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse
from datetime import datetime, timezone
ROOT=Path(__file__).resolve().parent
DB=ROOT/'shipsync.db'
ROLES=['Exporter','Freight forwarder','Customs broker','Transporter']
STAGES=['Booked','Partners confirmed','Documents checked','In transit','Delivered']
def db():
 c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; c.execute('PRAGMA foreign_keys=ON'); return c
def now(): return datetime.now(timezone.utc).isoformat(timespec='seconds')
with db() as c:
 c.executescript('''CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,email TEXT UNIQUE,name TEXT,role TEXT,salt TEXT,pw TEXT); CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,uid INTEGER REFERENCES users(id)); CREATE TABLE IF NOT EXISTS shipments(id INTEGER PRIMARY KEY,ref TEXT UNIQUE,title TEXT,origin TEXT,destination TEXT,stage INTEGER DEFAULT 0,owner INTEGER REFERENCES users(id)); CREATE TABLE IF NOT EXISTS members(sid INTEGER REFERENCES shipments(id),email TEXT,role TEXT,PRIMARY KEY(sid,email)); CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY,sid INTEGER REFERENCES shipments(id),message TEXT,at TEXT); CREATE TABLE IF NOT EXISTS docs(id INTEGER PRIMARY KEY,sid INTEGER REFERENCES shipments(id),name TEXT,content BLOB,at TEXT);''')
def digest(p,s): return hashlib.pbkdf2_hmac('sha256',p.encode(),bytes.fromhex(s),200000).hex()
class Handler(BaseHTTPRequestHandler):
 def reply(self,obj,status=200):
  b=json.dumps(obj).encode(); self.send_response(status); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b)
 def run(self):
  path=urlparse(self.path).path; method=self.command
  if path=='/':
   b=(ROOT/'index.html').read_bytes(); self.send_response(200); self.send_header('Content-Type','text/html; charset=utf-8'); self.end_headers(); self.wfile.write(b); return
  n=int(self.headers.get('Content-Length',0));
  if n>15000000: return self.reply({'error':'File too large'},413)
  d=json.loads(self.rfile.read(n)) if n else {}
  with db() as c:
   if path in ['/api/register','/api/login'] and method=='POST':
    email=d['email'].strip().lower(); pw=d['password'];
    if path.endswith('register'):
     if len(pw)<8 or '@' not in email or d['role'] not in ROLES or not d['name'].strip(): raise ValueError('Enter valid details and at least 8 password characters')
     salt=secrets.token_hex(16); c.execute('INSERT INTO users(email,name,role,salt,pw) VALUES(?,?,?,?,?)',(email,d['name'],d['role'],salt,digest(pw,salt)))
    u=c.execute('SELECT * FROM users WHERE email=?',(email,)).fetchone()
    if not u or not hmac.compare_digest(u['pw'],digest(pw,u['salt'])): return self.reply({'error':'Invalid credentials'},401)
    token=secrets.token_urlsafe(32); c.execute('INSERT INTO sessions VALUES(?,?)',(token,u['id'])); return self.reply({'token':token})
   token=self.headers.get('Authorization','').removeprefix('Bearer '); u=c.execute('SELECT users.* FROM users JOIN sessions ON users.id=sessions.uid WHERE token=?',(token,)).fetchone()
   if not u: return self.reply({'error':'Sign in required'},401)
   if path=='/api/logout': c.execute('DELETE FROM sessions WHERE token=?',(token,)); return self.reply({})
   if path=='/api/me': return self.reply({k:u[k] for k in ['name','email','role']})
   if path=='/api/shipments':
    if method=='POST':
     if u['role']!='Exporter': return self.reply({'error':'Only exporters create shipments'},403)
     vals=[d[k].strip() for k in ['title','origin','destination']];
     if not all(vals): raise ValueError('All fields required')
     cur=c.execute('INSERT INTO shipments(ref,title,origin,destination,owner) VALUES(?,?,?,?,?)',('SS-'+secrets.token_hex(3).upper(),*vals,u['id'])); sid=cur.lastrowid; c.execute('INSERT INTO events(sid,message,at) VALUES(?,?,?)',(sid,'Shipment created by '+u['name'],now())); return self.reply({'id':sid})
    return self.reply([dict(r) for r in c.execute('SELECT DISTINCT s.* FROM shipments s LEFT JOIN members m ON s.id=m.sid WHERE s.owner=? OR (m.email=? AND m.role=?) ORDER BY s.id DESC',(u['id'],u['email'],u['role']))])
   m=re.fullmatch(r'/api/shipments/(\d+)(?:/(stage|invite|docs)(?:/(\d+))?)?',path)
   if not m: return self.reply({'error':'Not found'},404)
   sid=int(m[1]); action=m[2]; s=c.execute('SELECT * FROM shipments WHERE id=?',(sid,)).fetchone(); owner=s and s['owner']==u['id']; member=c.execute('SELECT 1 FROM members WHERE sid=? AND email=? AND role=?',(sid,u['email'],u['role'])).fetchone()
   if not s or not(owner or member): return self.reply({'error':'Access denied'},403)
   def event(msg): c.execute('INSERT INTO events(sid,message,at) VALUES(?,?,?)',(sid,msg+' · '+u['name'],now()))
   if not action: return self.reply({'shipment':dict(s),'owner':bool(owner),'members':[dict(r) for r in c.execute('SELECT email,role FROM members WHERE sid=?',(sid,))],'events':[dict(r) for r in c.execute('SELECT message,at FROM events WHERE sid=? ORDER BY id DESC',(sid,))],'docs':[dict(r) for r in c.execute('SELECT id,name,at,length(content) size FROM docs WHERE sid=?',(sid,))]})
   if action=='stage' and method=='POST':
    if not owner: return self.reply({'error':'Only shipment owner advances milestones'},403)
    if s['stage']>=4: raise ValueError('Already delivered')
    c.execute('UPDATE shipments SET stage=stage+1 WHERE id=?',(sid,)); event(STAGES[s['stage']+1]); return self.reply({})
   if action=='invite' and method=='POST':
    if not owner: return self.reply({'error':'Owner only'},403)
    if d['role'] not in ROLES[1:] or '@' not in d['email']: raise ValueError('Invalid partner')
    c.execute('INSERT INTO members VALUES(?,?,?)',(sid,d['email'].strip().lower(),d['role'])); event('Partner access granted: '+d['email']); return self.reply({})
   if action=='docs' and method=='POST':
    name=Path(d['name']).name; content=base64.b64decode(d['content'],validate=True)
    if not name or len(content)>10000000 or not content: raise ValueError('Choose a file up to 10 MB')
    c.execute('INSERT INTO docs(sid,name,content,at) VALUES(?,?,?,?)',(sid,name,content,now())); event('Document uploaded: '+name); return self.reply({})
   if action=='docs' and m[3] and method=='GET':
    r=c.execute('SELECT * FROM docs WHERE id=? AND sid=?',(int(m[3]),sid)).fetchone()
    if not r: return self.reply({'error':'Not found'},404)
    return self.reply({'name':r['name'],'content':base64.b64encode(r['content']).decode()})
   return self.reply({'error':'Unsupported operation'},405)
 def handle_request(self):
  try: self.run()
  except (ValueError,KeyError,sqlite3.IntegrityError) as e: self.reply({'error':str(e)},400)
  except Exception as e: self.reply({'error':'Server error'},500); print(e)
 do_GET=do_POST=handle_request
if __name__=='__main__':
 print('ShipSync: http://127.0.0.1:5000'); ThreadingHTTPServer(('127.0.0.1',5000),Handler).serve_forever()
