import hashlib
import hmac
import secrets
import sqlite3
from contextlib import closing

from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import BaseModel, Field
from redis import Redis

DATABASE = "vulnscan.db"
store = Redis.from_url("redis://127.0.0.1:6379/0", decode_responses=True)
router = APIRouter(prefix="/api")


def query(sql, values=()):
    """Run one database command and return any rows."""
    with closing(sqlite3.connect(DATABASE)) as db, db:
        return db.execute(sql, values).fetchall()


query("CREATE TABLE IF NOT EXISTS users (name TEXT PRIMARY KEY, salt BLOB, hash BLOB)")
query("CREATE TABLE IF NOT EXISTS scans (user TEXT, website TEXT, score INTEGER, grade TEXT,"
      " date TEXT DEFAULT CURRENT_TIMESTAMP)")


def scramble(password, salt):
    """Passwords are never stored, only this one-way hash."""
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)


def current_user(authorization):
    token = (authorization or "").removeprefix("Bearer ")
    return store.get(f"session:{token}") if token else None


def new_session(username):
    token = secrets.token_urlsafe(32)
    store.set(f"session:{token}", username, ex=86400)  # lasts one day
    return {"token": token, "username": username}


class Login(BaseModel):
    username: str = Field(min_length=3, max_length=30)
    password: str = Field(min_length=8, max_length=100)


def limit(http):
    key = f"login:{http.client.host}"
    count = store.incr(key)
    if count == 1:
        store.expire(key, 60)
    if count > 10:
        raise HTTPException(429, "Too many attempts. Wait a minute.")


@router.post("/register")
def register(data: Login, http: Request):
    limit(http)
    salt = secrets.token_bytes(16)
    try:
        query("INSERT INTO users VALUES (?, ?, ?)", (data.username, salt, scramble(data.password, salt)))
    except sqlite3.IntegrityError:
        raise HTTPException(400, "That username is taken.")
    return new_session(data.username)


@router.post("/login")
def login(data: Login, http: Request):
    limit(http)
    rows = query("SELECT salt, hash FROM users WHERE name = ?", (data.username,))
    if not rows or not hmac.compare_digest(scramble(data.password, rows[0][0]), rows[0][1]):
        raise HTTPException(401, "Wrong username or password.")
    return new_session(data.username)


@router.get("/history")
def history(authorization: str = Header(None)):
    user = current_user(authorization)
    if not user:
        raise HTTPException(401, "Please log in.")
    rows = query("SELECT date, website, score, grade FROM scans WHERE user = ? ORDER BY date, rowid", (user,))
    previous, result = {}, []
    for date, website, score, grade in rows:
        change = score - previous[website] if website in previous else None
        previous[website] = score
        result.append({"date": date, "website": website, "score": score, "grade": grade, "change": change})
    return result[::-1]
