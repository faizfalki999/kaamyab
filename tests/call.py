"""Practice helper: python call.py /api/x '{"json":1}'"""
import json, sys, urllib.request, urllib.error
def call(path, body=None, port=8791, timeout=280):
    r = urllib.request.Request(f"http://127.0.0.1:{port}{path}", None if body is None else json.dumps(body).encode(), {"Content-Type": "application/json"})
    try: return json.load(urllib.request.urlopen(r, timeout=timeout))
    except urllib.error.HTTPError as e: return json.load(e)
if __name__ == "__main__":
    print(json.dumps(call(sys.argv[1], json.loads(sys.argv[2]) if len(sys.argv) > 2 else None), ensure_ascii=False, indent=1)[:4000])
