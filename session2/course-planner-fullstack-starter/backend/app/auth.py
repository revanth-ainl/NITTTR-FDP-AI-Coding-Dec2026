"""Password hashing, sessions and the signed-in-user dependency."""

import hashlib
import secrets
import time

from fastapi import Depends, HTTPException, Request
from pwdlib import PasswordHash

from app import db

COOKIE_NAME = "session"
SESSION_SECONDS = 7 * 24 * 3600

hasher = PasswordHash.recommended()  # Argon2
_DUMMY_HASH = hasher.hash("not-a-real-password")


def ensure_user(conn, username: str, password: str) -> int:
    """Create the user, or re-hash the password if it changed in .env."""
    user = db.get_user_by_name(conn, username)
    if user is None:
        return db.create_user(conn, username, hasher.hash(password))
    if not hasher.verify(password, user["password_hash"]):
        db.set_password_hash(conn, user["id"], hasher.hash(password))
    return user["id"]


def check_login(conn, username: str, password: str):
    """Return the user id if the credentials are right, else None."""
    user = db.get_user_by_name(conn, username)
    if user is None:
        hasher.verify(password, _DUMMY_HASH)  # same work either way, so timing reveals nothing
        return None
    return user["id"] if hasher.verify(password, user["password_hash"]) else None


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def start_session(conn, user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    db.create_session(conn, _token_hash(token), user_id, int(time.time()) + SESSION_SECONDS)
    return token


def end_session(conn, token: str | None):
    if token:
        db.delete_session(conn, _token_hash(token))


def get_conn():
    conn = db.connect()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def current_user(request: Request, conn=Depends(get_conn)) -> dict:
    token = request.cookies.get(COOKIE_NAME)
    user = db.get_session_user(conn, _token_hash(token), int(time.time())) if token else None
    if user is None:
        raise HTTPException(status_code=401, detail="Not signed in")
    return {"id": user["id"], "username": user["username"]}
