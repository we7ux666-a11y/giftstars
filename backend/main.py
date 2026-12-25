import os, time, json, hmac, hashlib, secrets, random, sqlite3
from urllib.parse import parse_qsl
from contextlib import contextmanager
from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()
TOKEN=os.getenv("BOT_TOKEN","")
DB=os.getenv("DB_PATH","giftstars.sqlite3")
MAX_BET=int(os.getenv("MAX_BET","100"))
START=int(os.getenv("START_BALANCE","1000"))
ORIGINS=[x.strip() for x in os.getenv("ALLOWED_ORIGINS","*").split(",") if x.strip()]
app=FastAPI(title="GiftStars API")
app.add_middleware(CORSMiddleware, allow_origins=ORIGINS, allow_credentials=False,
                   allow_methods=["GET","POST","OPTIONS"], allow_headers=["*"])

@contextmanager
def conn():
    c=sqlite3.connect(DB, timeout=15); c.row_factory=sqlite3.Row
    try:
        c.execute("PRAGMA journal_mode=WAL"); yield c; c.commit()
    finally: c.close()

@app.on_event("startup")
def startup():
    with conn() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS users(
          id INTEGER PRIMARY KEY, username TEXT, first_name TEXT, balance INTEGER NOT NULL,
          created INTEGER NOT NULL)""")
        c.execute("""CREATE TABLE IF NOT EXISTS history(
          id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, game TEXT, title TEXT,
          delta INTEGER, balance INTEGER, created INTEGER,
          FOREIGN KEY(user_id) REFERENCES users(id))""")

def verify(raw):
    if not TOKEN: raise HTTPException(503,"BOT_TOKEN is not configured")
    if not raw or len(raw)>16384: raise HTTPException(401,"Open this app inside Telegram")
    try:
        p=dict(parse_qsl(raw, keep_blank_values=True, strict_parsing=True))
        got=p.pop("hash")
        auth=int(p["auth_date"])
        if abs(int(time.time())-auth)>86400: raise ValueError()
        check="\n".join(f"{k}={v}" for k,v in sorted(p.items()))
        key=hmac.new(b"WebAppData",TOKEN.encode(),hashlib.sha256).digest()
        calc=hmac.new(key,check.encode(),hashlib.sha256).hexdigest()
        if not hmac.compare_digest(calc,got): raise ValueError()
        user=json.loads(p["user"])
        if not isinstance(user.get("id"),int): raise ValueError()
        return user
    except Exception: raise HTTPException(401,"Telegram initData validation failed")

def current(raw):
    u=verify(raw)
    with conn() as c:
        c.execute("INSERT OR IGNORE INTO users VALUES(?,?,?,?,?)",
                  (u["id"],u.get("username",""),u.get("first_name",""),START,int(time.time())))
        c.execute("UPDATE users SET username=?,first_name=? WHERE id=?",
                  (u.get("username",""),u.get("first_name",""),u["id"]))
        row=c.execute("SELECT * FROM users WHERE id=?",(u["id"],)).fetchone()
    return u,row

def settle(uid,bet,game,title,reward):
    if bet<1 or bet>MAX_BET: raise HTTPException(400,f"Bet must be 1-{MAX_BET}")
    with conn() as c:
        row=c.execute("SELECT balance FROM users WHERE id=?",(uid,)).fetchone()
        if not row: raise HTTPException(401,"User not initialized")
        if row["balance"]<bet: raise HTTPException(400,"Not enough points")
        balance=row["balance"]-bet+reward
        c.execute("UPDATE users SET balance=? WHERE id=?",(balance,uid))
        c.execute("INSERT INTO history(user_id,game,title,delta,balance,created) VALUES(?,?,?,?,?,?)",
                  (uid,game,title,reward-bet,balance,int(time.time())))
    return balance

class Bet(BaseModel): bet:int=Field(ge=1,le=100)
class Upgrade(Bet): multiplier:int=Field(ge=2,le=5)
class Mines(Bet):
    mines:int=Field(default=5,ge=1,le=10)
    picks:list[int]=Field(min_length=1,max_length=25)

@app.get("/health")
def health(): return {"ok":True}

@app.get("/api/me")
def me(x_telegram_init_data:str|None=Header(default=None)):
    u,r=current(x_telegram_init_data)
    return {"user":{"id":r["id"],"username":r["username"],"first_name":r["first_name"]},
            "balance":r["balance"],"currency":"virtual_points"}

@app.get("/api/history")
def history(x_telegram_init_data:str|None=Header(default=None)):
    u,r=current(x_telegram_init_data)
    with conn() as c:
        rows=c.execute("SELECT game,title,delta,balance,created FROM history WHERE user_id=? ORDER BY id DESC LIMIT 30",(u["id"],)).fetchall()
    return {"items":[dict(x) for x in rows]}

@app.post("/api/case/open")
def case(req:Bet,x_telegram_init_data:str|None=Header(default=None)):
    u,_=current(x_telegram_init_data)
    prize=random.choices([0,req.bet,req.bet*2,req.bet*5,req.bet*15],weights=[35,30,20,10,5])[0]
    return {"reward":prize,"balance":settle(u["id"],req.bet,"case","Открытие кейса",prize)}

@app.post("/api/roulette/spin")
def roulette(req:Bet,x_telegram_init_data:str|None=Header(default=None)):
    u,_=current(x_telegram_init_data)
    mult=random.choices([0,2,5,10],weights=[55,30,12,3])[0]
    prize=req.bet*mult
    return {"multiplier":mult,"reward":prize,"balance":settle(u["id"],req.bet,"roulette","Рулетка",prize)}

@app.post("/api/upgrade")
def upgrade(req:Upgrade,x_telegram_init_data:str|None=Header(default=None)):
    u,_=current(x_telegram_init_data)
    chance={2:48,3:30,5:16}[req.multiplier]
    ok=secrets.randbelow(100)<chance
    prize=req.bet*req.multiplier if ok else 0
    return {"success":ok,"multiplier":req.multiplier,"reward":prize,
            "balance":settle(u["id"],req.bet,"upgrader",f"Upgrader x{req.multiplier}",prize)}

@app.post("/api/mines")
def mines(req:Mines,x_telegram_init_data:str|None=Header(default=None)):
    u,_=current(x_telegram_init_data)
    if len(set(req.picks))!=len(req.picks) or any(x<0 or x>24 for x in req.picks):
        raise HTTPException(400,"Cell indexes must be unique and from 0 to 24")
    if len(req.picks)>25-req.mines: raise HTTPException(400,"Too many picks")
    bombs=set(random.sample(range(25),req.mines))
    hit=len(bombs.intersection(req.picks)); safe=len(req.picks)-hit
    prize=0 if hit else int(req.bet*(1+safe*.22))
    return {"hit":hit>0,"safe":safe,"mines_hit":hit,"reward":prize,
            "balance":settle(u["id"],req.bet,"mines",f"Mines {safe} safe / {hit} hit",prize)}
