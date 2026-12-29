"""The same API test for all three apps. Usage: python3 contract.py [url]"""
import json
import sys
import urllib.error
import urllib.request


def call(url, method, body=None):
    request = urllib.request.Request(url, data=body, method=method)
    try:
        with urllib.request.urlopen(request, timeout=5) as reply:
            return reply.status, reply.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()


def check(base):
    assert call(base + "/health", "GET")[0] == 200
    status, raw = call(base + "/api/tasks", "POST", b'{"title":"Study Docker"}')
    assert status == 201, status
    task = json.loads(raw)
    assert task["title"] == "Study Docker"
    one = f"{base}/api/tasks/{task['id']}"
    assert task in json.loads(call(base + "/api/tasks", "GET")[1])
    assert json.loads(call(one, "GET")[1]) == task
    for bad in (b"hello", b"{}", b'{"title":""}', b'{"title":5}', b'{"title":"  "}', b'{"title":"\\n\\t"}',
                b'{"title":"a","extra":1}', b'{"Title":"a"}', b'{"title":"a"}junk'):
        assert call(base + "/api/tasks", "POST", bad)[0] == 400, bad
    assert call(one, "DELETE")[0] == 204
    assert call(one, "GET")[0] == 404


if __name__ == "__main__":
    check(sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8080")
    print("API test passed")
