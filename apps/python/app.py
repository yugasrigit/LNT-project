"""Task REST API in Python (Flask)."""
from itertools import count

from flask import Flask, request

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 4096
tasks = {}
ids = count(1)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/tasks")
def list_tasks():
    return list(tasks.values())


@app.post("/api/tasks")
def add_task():
    data = request.get_json(force=True, silent=True)
    # The body must be exactly {"title": "some text"}.
    title = data.get("title") if isinstance(data, dict) and len(data) == 1 else None
    if not isinstance(title, str) or not title.strip():
        return {"error": "title is required"}, 400
    task_id = next(ids)
    tasks[task_id] = {"id": task_id, "title": title}
    return tasks[task_id], 201


@app.get("/api/tasks/<int:task_id>")
def get_task(task_id):
    if task_id not in tasks:
        return {"error": "not found"}, 404
    return tasks[task_id]


@app.delete("/api/tasks/<int:task_id>")
def delete_task(task_id):
    if tasks.pop(task_id, None) is None:
        return {"error": "not found"}, 404
    return "", 204
