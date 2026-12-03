"""Course Planner API. Every route except /api/health and /api/login needs a signed-in user."""

import logging
import os
from contextlib import asynccontextmanager
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app import actions, ai, auth, db
from app.auth import current_user, get_conn
from app.config import load_env

log = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    load_env()
    db.init_db()
    username = os.environ.get("APP_USERNAME", "").strip()
    password = os.environ.get("APP_PASSWORD", "")
    if username and password:
        conn = db.connect()
        with conn:
            auth.ensure_user(conn, username, password)
        conn.close()
    else:
        log.warning("APP_USERNAME or APP_PASSWORD is empty in .env: nobody can sign in")
    yield


app = FastAPI(title="Course Planner", lifespan=lifespan)

User = Annotated[dict, Depends(current_user)]
Conn = Annotated[object, Depends(get_conn)]


def text(max_length: int, min_length: int = 1):
    return Annotated[str, StringConstraints(strip_whitespace=True, min_length=min_length, max_length=max_length)]


class Body(BaseModel):
    model_config = ConfigDict(extra="forbid")


class LoginIn(Body):
    username: text(100)
    password: Annotated[str, StringConstraints(min_length=1, max_length=200)]


class TitleIn(Body):
    title: text(100)


class ColumnIn(Body):
    name: text(40)


class CardIn(Body):
    column_id: int
    title: text(80)
    type: actions.CardType
    notes: text(200, 0) = ""


class CardPatch(Body):
    title: text(80) | None = None
    type: actions.CardType | None = None
    notes: text(200, 0) | None = None


class MoveIn(Body):
    column_id: int
    position: Annotated[int, Field(ge=0)] | None = None


class ChatTurn(Body):
    role: Literal["user", "assistant"]
    content: Annotated[str, StringConstraints(max_length=4000)]


class ChatIn(Body):
    message: text(2000)
    history: Annotated[list[ChatTurn], Field(max_length=20)] = []


def not_found(what: str):
    raise HTTPException(status_code=404, detail=f"{what} not found")


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/login")
def login(body: LoginIn, response: Response, conn: Conn):
    user_id = auth.check_login(conn, body.username, body.password)
    if user_id is None:
        raise HTTPException(status_code=401, detail="Wrong username or password")
    token = auth.start_session(conn, user_id)
    response.set_cookie(
        auth.COOKIE_NAME, token, max_age=auth.SESSION_SECONDS, httponly=True, samesite="lax", path="/"
    )
    return {"username": body.username}


@app.post("/api/logout")
def logout(request: Request, response: Response, user: User, conn: Conn):
    auth.end_session(conn, request.cookies.get(auth.COOKIE_NAME))
    response.delete_cookie(auth.COOKIE_NAME, path="/")
    return {"ok": True}


@app.get("/api/me")
def me(user: User):
    return {"username": user["username"]}


@app.get("/api/board")
def get_board(user: User, conn: Conn):
    return db.get_board(conn, user["id"])


@app.patch("/api/board")
def set_title(body: TitleIn, user: User, conn: Conn):
    db.set_title(conn, user["id"], body.title)
    return db.get_board(conn, user["id"])


@app.patch("/api/columns/{column_id}")
def rename_column(column_id: int, body: ColumnIn, user: User, conn: Conn):
    if not db.rename_column(conn, user["id"], column_id, body.name):
        not_found("Column")
    return db.get_board(conn, user["id"])


@app.post("/api/cards", status_code=201)
def create_card(body: CardIn, user: User, conn: Conn):
    if db.create_card(conn, user["id"], body.column_id, body.title, body.type, body.notes) is None:
        not_found("Column")
    return db.get_board(conn, user["id"])


@app.patch("/api/cards/{card_id}")
def update_card(card_id: int, body: CardPatch, user: User, conn: Conn):
    if not db.update_card(conn, user["id"], card_id, body.model_dump(exclude_none=True)):
        not_found("Card")
    return db.get_board(conn, user["id"])


@app.post("/api/cards/{card_id}/move")
def move_card(card_id: int, body: MoveIn, user: User, conn: Conn):
    if not db.move_card(conn, user["id"], card_id, body.column_id, body.position):
        not_found("Card or column")
    return db.get_board(conn, user["id"])


@app.delete("/api/cards/{card_id}")
def delete_card(card_id: int, user: User, conn: Conn):
    if not db.delete_card(conn, user["id"], card_id):
        not_found("Card")
    return db.get_board(conn, user["id"])


@app.post("/api/chat")
def chat(body: ChatIn, user: User, conn: Conn):
    board = db.get_board(conn, user["id"])
    history = [turn.model_dump() for turn in body.history]
    try:
        raw = ai.chat_about_board(board, history, body.message)
    except ai.AINotConfigured:
        raise HTTPException(status_code=503, detail="AI is not configured")
    except ai.AIError:
        raise HTTPException(status_code=502, detail="The AI service did not answer. Please try again.")
    try:
        reply, raw_actions = actions.parse_ai_output(raw)
    except actions.BadAIOutput:
        raise HTTPException(
            status_code=502, detail="The AI answer could not be read. Nothing was changed."
        )
    applied, rejected = actions.apply_actions(conn, user["id"], raw_actions)
    return {
        "reply": reply,
        "applied": applied,
        "rejected": rejected,
        "board": db.get_board(conn, user["id"]),
    }


# The front end. Mounted last so the /api routes above take priority.
app.mount("/", StaticFiles(directory=db.PROJECT_ROOT / "frontend", html=True), name="frontend")
