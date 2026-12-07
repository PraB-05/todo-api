from contextlib import contextmanager
from datetime import date
from typing import Optional
import sqlite3

from fastapi import FastAPI, HTTPException, Path, Query, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator

DB_NAME = "todos.db"
app = FastAPI(title="Todo API")


@contextmanager
def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS todos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                due_date TEXT NOT NULL,
                is_completed INTEGER NOT NULL DEFAULT 0
            )
        """)

init_db()



class TodoCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)
    due_date: date  # must be YYYY-MM-DD and a real calendar date


class TodoUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)
    due_date: Optional[date] = None
    is_completed: Optional[bool] = None

    @field_validator("title", "due_date", "is_completed")
    @classmethod
    def not_null(cls, value):
        if value is None:
            raise ValueError("this field cannot be null")
        return value


class Todo(BaseModel):
    id: int
    title: str
    description: Optional[str]
    due_date: date
    is_completed: bool


# ---------- Helpers ----------

def to_todo(row) -> Todo:
    return Todo(
        id=row["id"],
        title=row["title"],
        description=row["description"],
        due_date=row["due_date"],
        is_completed=bool(row["is_completed"]),
    )


def fetch_or_404(conn, todo_id: int):
    row = conn.execute("SELECT * FROM todos WHERE id = ?", (todo_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail=f"Todo {todo_id} not found")
    return row


def escape_like(text: str) -> str:
    # Treat % and _ in user input as normal characters, not wildcards
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


# ---------- Endpoints ----------

@app.post("/todos", response_model=Todo, status_code=201)
def create_todo(payload: TodoCreate):
    with get_db() as conn:
        cursor = conn.execute(
            "INSERT INTO todos (title, description, due_date) VALUES (?, ?, ?)",
            (payload.title, payload.description, payload.due_date.isoformat()),
        )
        return to_todo(fetch_or_404(conn, cursor.lastrowid))


@app.get("/todos", response_model=list[Todo])
def list_todos(
    title: Optional[str] = Query(default=None, max_length=200),
    is_completed: Optional[bool] = None,
):
    sql = "SELECT * FROM todos WHERE 1=1"
    params = []

    if title and title.strip():
        sql += " AND title LIKE ? ESCAPE '\\'"
        params.append(f"%{escape_like(title.strip())}%")

    if is_completed is not None:
        sql += " AND is_completed = ?"
        params.append(int(is_completed))

    sql += " ORDER BY id"

    with get_db() as conn:
        rows = conn.execute(sql, params).fetchall()
        return [to_todo(row) for row in rows]


@app.get("/todos/{todo_id}", response_model=Todo)
def get_todo(todo_id: int = Path(gt=0)):
    with get_db() as conn:
        return to_todo(fetch_or_404(conn, todo_id))


@app.patch("/todos/{todo_id}", response_model=Todo)
def update_todo(payload: TodoUpdate, todo_id: int = Path(gt=0)):
    changes = payload.model_dump(exclude_unset=True)

    if not changes:
        raise HTTPException(status_code=400, detail="No fields provided for update")

    if "due_date" in changes:
        changes["due_date"] = changes["due_date"].isoformat()
    if "is_completed" in changes:
        changes["is_completed"] = int(changes["is_completed"])

    with get_db() as conn:
        fetch_or_404(conn, todo_id)  # 404 before any write
        set_clause = ", ".join(f"{column} = ?" for column in changes)
        conn.execute(
            f"UPDATE todos SET {set_clause} WHERE id = ?",
            [*changes.values(), todo_id],
        )
        return to_todo(fetch_or_404(conn, todo_id))


@app.delete("/todos/{todo_id}", status_code=204)
def delete_todo(todo_id: int = Path(gt=0)):
    with get_db() as conn:
        fetch_or_404(conn, todo_id)
        conn.execute("DELETE FROM todos WHERE id = ?", (todo_id,))
    return Response(status_code=204)


