"""AI output is untrusted: parse it, validate every action against a schema,
check every id against the user's own board, then apply."""

import json
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, TypeAdapter, ValidationError, model_validator

from app import db

MAX_ACTIONS = 50

CardType = Literal["Lecture", "Lab", "Assignment", "Quiz"]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Notes = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]
Id = Annotated[int, Field(ge=1)]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class CreateAction(Strict):
    action: Literal["create"]
    column_id: Id
    title: Title
    type: CardType
    notes: Notes = ""


class EditAction(Strict):
    action: Literal["edit"]
    card_id: Id
    title: Title | None = None
    type: CardType | None = None
    notes: Notes | None = None

    @model_validator(mode="after")
    def has_change(self):
        if self.title is None and self.type is None and self.notes is None:
            raise ValueError("edit needs at least one of title, type, notes")
        return self


class MoveAction(Strict):
    action: Literal["move"]
    card_id: Id
    column_id: Id
    position: Annotated[int, Field(ge=0)] | None = None


class DeleteAction(Strict):
    action: Literal["delete"]
    card_id: Id


Action = Annotated[CreateAction | EditAction | MoveAction | DeleteAction, Field(discriminator="action")]
action_adapter = TypeAdapter(Action)


class BadAIOutput(Exception):
    pass


def parse_ai_output(text: str) -> tuple[str, list]:
    """Return (reply, raw actions). Raises BadAIOutput if there is no usable JSON object."""
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end < start:
        raise BadAIOutput()
    try:
        data = json.loads(text[start : end + 1])
    except json.JSONDecodeError as error:
        raise BadAIOutput() from error
    if not isinstance(data, dict) or not isinstance(data.get("reply"), str):
        raise BadAIOutput()
    actions = data.get("actions", [])
    if not isinstance(actions, list):
        raise BadAIOutput()
    return data["reply"], actions


def _short_error(error: ValidationError) -> str:
    first = error.errors()[0]
    where = ".".join(str(p) for p in first["loc"][1:]) or "action"
    return f"{where}: {first['msg']}"


def apply_actions(conn, user_id: int, raw_actions: list) -> tuple[list, list]:
    """Validate and apply each action. Returns (applied, rejected) for the user to see."""
    applied, rejected = [], []
    for index, raw in enumerate(raw_actions):
        if index >= MAX_ACTIONS:
            rejected.append({"action": raw, "reason": f"more than {MAX_ACTIONS} actions"})
            continue
        try:
            action = action_adapter.validate_python(raw)
        except ValidationError as error:
            rejected.append({"action": raw, "reason": _short_error(error)})
            continue

        if isinstance(action, CreateAction):
            ok = db.create_card(conn, user_id, action.column_id, action.title, action.type, action.notes) is not None
            reason = f"column {action.column_id} is not on your board"
        elif isinstance(action, EditAction):
            ok = db.update_card(conn, user_id, action.card_id, action.model_dump(exclude_none=True))
            reason = f"card {action.card_id} is not on your board"
        elif isinstance(action, MoveAction):
            ok = db.move_card(conn, user_id, action.card_id, action.column_id, action.position)
            reason = f"card {action.card_id} or column {action.column_id} is not on your board"
        else:
            ok = db.delete_card(conn, user_id, action.card_id)
            reason = f"card {action.card_id} is not on your board"

        if ok:
            applied.append(action.model_dump(exclude_none=True))
        else:
            rejected.append({"action": raw, "reason": reason})
    return applied, rejected
