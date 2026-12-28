"""Task REST API (Python, Flask)."""
import threading

from flask import Flask, jsonify, request

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 4096
app.json.sort_keys = False

_lock = threading.Lock()
_tasks: dict[int, dict] = {}
_next_id = 1


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.get("/api/tasks")
def list_tasks():
    with _lock:
        return jsonify(list(_tasks.values()))


@app.post("/api/tasks")
def create_task():
    global _next_id
    body = request.get_json(force=True, silent=True)
    title = body.get("title") if isinstance(body, dict) else None
    if not isinstance(title, str) or not title.strip():
        return jsonify(error="title is required"), 400
    with _lock:
        task = {"id": _next_id, "title": title, "done": False}
        _tasks[_next_id] = task
        _next_id += 1
    return jsonify(task), 201


@app.get("/api/tasks/<int:task_id>")
def get_task(task_id):
    with _lock:
        task = _tasks.get(task_id)
    return jsonify(task) if task else (jsonify(error="not found"), 404)


@app.delete("/api/tasks/<int:task_id>")
def delete_task(task_id):
    with _lock:
        task = _tasks.pop(task_id, None)
    return ("", 204) if task else (jsonify(error="not found"), 404)
