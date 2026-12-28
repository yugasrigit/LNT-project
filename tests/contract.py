#!/usr/bin/env python3
"""Same black-box API test for all three implementations: contract.py [base_url]."""
import json
import sys
import urllib.error
import urllib.request


def call(base, method, path, body=None):
    req = urllib.request.Request(base + path, data=body, method=method,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            status, raw = r.status, r.read()
    except urllib.error.HTTPError as e:
        status, raw = e.code, e.read()
    try:
        return status, json.loads(raw)
    except ValueError:
        return status, None


def check(base):
    def expect(method, path, status, body=None, data=None):
        got_status, got = call(base, method, path, body)
        if got_status != status or (data is not None and got != data):
            raise AssertionError(f"{method} {path} {body!r}: got {got_status} {got}, "
                                 f"wanted {status} {data}")
        return got

    expect("GET", "/health", 200, data={"status": "ok"})
    title = 'say "hi" \\ नमस्ते\n'
    task = expect("POST", "/api/tasks", 201, json.dumps({"title": title}).encode())
    assert task["title"] == title and task["done"] is False, task
    path = f"/api/tasks/{task['id']}"
    expect("GET", path, 200, data=task)
    assert task in expect("GET", "/api/tasks", 200)
    for bad in (b"", b"not json", b"{}", b'{"title":"  "}', b'{"title":5}', b"[1]"):
        expect("POST", "/api/tasks", 400, bad)
    status, _ = call(base, "POST", "/api/tasks", json.dumps({"title": "x" * 5000}).encode())
    assert status in (400, 413), f"oversized body accepted: {status}"
    expect("DELETE", path, 204)
    expect("GET", path, 404)
    expect("DELETE", path, 404)
    expect("GET", "/api/tasks/abc", 404)


if __name__ == "__main__":
    check(sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8080")
    print("contract OK")
