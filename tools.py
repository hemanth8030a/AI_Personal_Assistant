import json
import sqlite3
from datetime import datetime

DB_PATH = "assistant.db"

def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                priority TEXT DEFAULT 'medium',
                status TEXT DEFAULT 'pending',
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                topic TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        conn.commit()

# --- Python Tool Implementations ---

def add_task(title: str, priority: str = "medium") -> str:
    priority = priority.lower() if priority.lower() in {"low", "medium", "high"} else "medium"
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(
            "INSERT INTO tasks (title, priority, status, created_at) VALUES (?, ?, 'pending', ?)",
            (title, priority, now),
        )
        conn.commit()
        task_id = cursor.lastrowid
    return json.dumps({"status": "success", "task_id": task_id, "title": title, "priority": priority})

def view_tasks(status: str = "all") -> str:
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        if status in {"pending", "completed"}:
            rows = conn.execute("SELECT * FROM tasks WHERE status = ? ORDER BY id DESC", (status,)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM tasks ORDER BY id DESC").fetchall()
    tasks = [dict(row) for row in rows]
    return json.dumps({"count": len(tasks), "tasks": tasks})

def complete_task(task_id: int) -> str:
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute("UPDATE tasks SET status = 'completed' WHERE id = ?", (int(task_id),))
        conn.commit()
        updated = cursor.rowcount
    if updated == 0:
        return json.dumps({"status": "error", "message": f"No task found with ID {task_id}."})
    return json.dumps({"status": "success", "message": f"Task #{task_id} marked as completed."})

def save_note(topic: str, content: str) -> str:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(
            "INSERT INTO notes (topic, content, created_at) VALUES (?, ?, ?)",
            (topic, content, now),
        )
        conn.commit()
        note_id = cursor.lastrowid
    return json.dumps({"status": "success", "note_id": note_id, "topic": topic})

def search_notes(query: str = "") -> str:
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        if query.strip():
            like_q = f"%{query.strip()}%"
            rows = conn.execute(
                "SELECT * FROM notes WHERE topic LIKE ? OR content LIKE ? ORDER BY id DESC",
                (like_q, like_q),
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM notes ORDER BY id DESC").fetchall()
    notes = [dict(row) for row in rows]
    return json.dumps({"count": len(notes), "notes": notes})

# --- Tool Registry & OpenAI/Groq JSON Schemas ---

AVAILABLE_TOOLS = {
    "add_task": add_task,
    "view_tasks": view_tasks,
    "complete_task": complete_task,
    "save_note": save_note,
    "search_notes": search_notes,
}

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "add_task",
            "description": "Add a new to-do task to the SQLite database.",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "Description of the task to complete"},
                    "priority": {
                        "type": "string",
                        "enum": ["low", "medium", "high"],
                        "description": "Priority level of the task",
                    },
                },
                "required": ["title"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "view_tasks",
            "description": "Retrieve tasks from the SQLite database.",
            "parameters": {
                "type": "object",
                "properties": {
                    "status": {
                        "type": "string",
                        "enum": ["all", "pending", "completed"],
                        "description": "Filter tasks by completion status",
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "complete_task",
            "description": "Mark an existing task as completed using its numeric ID.",
            "parameters": {
                "type": "object",
                "properties": {
                    "task_id": {"type": "integer", "description": "The numeric ID of the task"}
                },
                "required": ["task_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "save_note",
            "description": "Save a personal note or piece of information into SQLite long-term memory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "topic": {"type": "string", "description": "Short title or category for the note"},
                    "content": {"type": "string", "description": "Full text details to remember"},
                },
                "required": ["topic", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_notes",
            "description": "Search or list saved personal notes from SQLite memory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Keyword to search in note topics or content. Leave empty to fetch all notes.",
                    }
                },
                "required": [],
            },
        },
    },
]