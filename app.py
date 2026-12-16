import sqlite3, hashlib, secrets, time, os
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from pathlib import Path
P=Path(__file__).parent
app=FastAPI(title='ROWELIA')
def db():
 c=sqlite3.connect(P/'data.db');c.row_factory=sqlite3.Row;return c
with db() as c:
 c.executescript("CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,email TEXT UNIQUE,pw TEXT); CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,uid INTEGER,expires INTEGER); CREATE TABLE IF NOT EXISTS horses(id INTEGER PRIMARY KEY,uid INTEGER,name TEXT,breed TEXT,sire TEXT,vet TEXT); CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY,uid INTEGER,hid INTEGER,kind TEXT,day TEXT,reminder TEXT,notes TEXT); CREATE TABLE IF NOT EXISTS expenses(id INTEGER PRIMARY KEY,uid INTEGER,hid INTEGER,category TEXT,amount REAL,day TEXT);")
class Credentials(BaseModel):email:str;password:str
class Horse(BaseModel):name:str;breed:str='';sire:str='';vet:str=''
class Event(BaseModel):hid:int;kind:str;day:str;reminder:str='';notes:str=''
class Expense(BaseModel):hid:int;category:str;amount:float;day:str
def auth(req):
 t=req.cookies.get('session','')
 with db() as c:r=c.execute('SELECT uid FROM sessions WHERE token=? AND expires>?',(hashlib.sha256(t.encode()).hexdigest(),int(time.time()))).fetchone()
 if not r:raise HTTPException(401,'Connexion requise')
 return r['uid']
def own(c,uid,hid):
 if not c.execute('SELECT 1 FROM horses WHERE id=? AND uid=?',(hid,uid)).fetchone():raise HTTPException(404,'Cheval introuvable')
@app.get('/')
def home():return FileResponse(P/'index.html')
@app.post('/api/register')
def register(a:Credentials):
 if '@' not in a.email or len(a.password)<10:raise HTTPException(400,'Email et mot de passe de 10 caractères minimum requis')
 salt=secrets.token_hex(16);pw=salt+':'+hashlib.scrypt(a.password.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1).hex()
 try:
  with db() as c:c.execute('INSERT INTO users(email,pw) VALUES(?,?)',(a.email.lower(),pw))
 except sqlite3.IntegrityError:raise HTTPException(409,'Compte déjà existant')
 return {'ok':True}
@app.post('/api/login')
def login(a:Credentials):
 with db() as c:
  u=c.execute('SELECT * FROM users WHERE email=?',(a.email.lower(),)).fetchone()
  if not u:raise HTTPException(401,'Identifiants incorrects')
  salt,digest=u['pw'].split(':');check=hashlib.scrypt(a.password.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1).hex()
  if not secrets.compare_digest(check,digest):raise HTTPException(401,'Identifiants incorrects')
  token=secrets.token_urlsafe(32);c.execute('INSERT INTO sessions VALUES(?,?,?)',(hashlib.sha256(token.encode()).hexdigest(),u['id'],int(time.time())+604800))
 r=JSONResponse({'ok':True});r.set_cookie('session',token,httponly=True,samesite='lax',secure=os.getenv('HTTPS','0')=='1');return r
@app.post('/api/logout')
def logout(req:Request):
 uid=auth(req)
 with db() as c:c.execute('DELETE FROM sessions WHERE uid=?',(uid,))
 r=JSONResponse({'ok':True});r.delete_cookie('session');return r
@app.get('/api/{kind}')
def list_items(kind:str,req:Request):
 uid=auth(req)
 if kind not in ('horses','events','expenses'):raise HTTPException(404)
 with db() as c:return [dict(x) for x in c.execute('SELECT * FROM '+kind+' WHERE uid=? ORDER BY id DESC',(uid,))]
@app.post('/api/horses')
def horse_add(h:Horse,req:Request):
 uid=auth(req)
 if not h.name.strip():raise HTTPException(400,'Nom requis')
 with db() as c:c.execute('INSERT INTO horses(uid,name,breed,sire,vet) VALUES(?,?,?,?,?)',(uid,h.name,h.breed,h.sire,h.vet))
 return {'ok':True}
with db() as c:c.execute('CREATE TABLE IF NOT EXISTS sheets(hid INTEGER PRIMARY KEY,uid INTEGER,data TEXT)')
class Sheet(BaseModel):data:str
@app.get('/api/sheets/{hid}')
def sheet_get(hid:int,req:Request):
 uid=auth(req)
 with db() as c:
  own(c,uid,hid);r=c.execute('SELECT data FROM sheets WHERE hid=? AND uid=?',(hid,uid)).fetchone()
 return {'data':r['data'] if r else '{}'}
@app.post('/api/sheets/{hid}')
def sheet_save(hid:int,s:Sheet,req:Request):
 uid=auth(req)
 if len(s.data)>20000:raise HTTPException(400,'Fiche trop longue')
 with db() as c:
  own(c,uid,hid);c.execute('INSERT OR REPLACE INTO sheets(hid,uid,data) VALUES(?,?,?)',(hid,uid,s.data))
 return {'ok':True}
@app.post('/api/events')
def event_add(e:Event,req:Request):
 uid=auth(req)
 with db() as c:
  own(c,uid,e.hid);c.execute('INSERT INTO events(uid,hid,kind,day,reminder,notes) VALUES(?,?,?,?,?,?)',(uid,e.hid,e.kind,e.day,e.reminder,e.notes))
 return {'ok':True}
@app.post('/api/expenses')
def expense_add(e:Expense,req:Request):
 uid=auth(req)
 if e.amount<0 or e.amount>1000000:raise HTTPException(400,'Montant invalide')
 with db() as c:
  own(c,uid,e.hid);c.execute('INSERT INTO expenses(uid,hid,category,amount,day) VALUES(?,?,?,?,?)',(uid,e.hid,e.category,e.amount,e.day))
 return {'ok':True}
@app.delete('/api/{kind}/{id}')
def delete(kind:str,id:int,req:Request):
 uid=auth(req)
 if kind not in ('horses','events','expenses'):raise HTTPException(404)
 with db() as c:
  c.execute('DELETE FROM '+kind+' WHERE id=? AND uid=?',(id,uid))
  if kind=='horses':
   c.execute('DELETE FROM sheets WHERE hid=? AND uid=?',(id,uid));c.execute('DELETE FROM events WHERE hid=? AND uid=?',(id,uid));c.execute('DELETE FROM expenses WHERE hid=? AND uid=?',(id,uid))
 return {'ok':True}
