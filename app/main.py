"""Kaamyab: finds paid work for freelancers of every kind. Everything runs and stays on this computer.

It never presses Send, Post or Bid on any site. It prepares the words, opens the right page and shows you the button.
"""
import datetime as dt
import http.server
import json
import os
import re
import shutil
import sys
import threading
import time
import urllib.parse
from pathlib import Path

import brain
import cv
import market
import person
import profiles
import reply
import style
import trades

VERSION, PORT = "1.0", 8747
ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ.get("KAAMYAB_DATA") or Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "Kaamyab")
LOCK = threading.RLock()
BUSY = {"find": False, "read": "", "read_error": "", "writing": "", "posts": False}
SEEN = {"ping": time.time(), "bye": 0.0}
STATIC = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"), "/logo.svg": ("logo.svg", "image/svg+xml"), "/icon.ico": ("icon.ico", "image/x-icon"), "/font.woff2": ("font.woff2", "font/woff2")}
FILES = {"me": {}, "cv": {"text": "", "careful": False}, "leads": {"rows": [], "at": 0, "status": []}, "clients": [], "drafts": {}, "rates": {}, "posts": [], "hidden": []}


def today():
    return dt.date.today()


def load(name):
    with LOCK:
        try:
            return json.loads((DATA / f"{name}.json").read_text("utf-8"))
        except FileNotFoundError:
            return json.loads(json.dumps(FILES[name]))
        except ValueError:  # a broken file is kept aside, never thrown away
            (DATA / f"{name}.json").replace(DATA / f"{name}.broken-{int(time.time())}.json")
            return json.loads(json.dumps(FILES[name]))


def save(name, value):
    with LOCK:
        DATA.mkdir(parents=True, exist_ok=True)
        tmp = DATA / f"{name}.tmp"
        tmp.write_text(json.dumps(value, ensure_ascii=False, indent=1), "utf-8")
        for i in range(6):
            try:
                return tmp.replace(DATA / f"{name}.json")
            except PermissionError:  # a virus scanner can hold the file for a moment
                time.sleep(.15 * (i + 1))
        raise RuntimeError("Windows would not let me save. Close other programs and try again.")


def me():
    return person.clean({**person.EMPTY, **load("me")})


def board():
    """The clients that fit, best first."""
    m, drafts, gone = me(), load("drafts"), set(load("hidden")) | {c["id"] for c in load("clients")}
    out = []
    for x in load("leads")["rows"]:
        if x["id"] in gone or not (v := market.judge(x, m, today())):
            continue
        d = drafts.get(x["id"], {})
        if d.get("skip"):
            continue
        out.append({**{k: x[k] for k in ("id", "title", "who", "url", "source", "posted", "budget")}, "text": x["text"][:3000], "score": v[0], "good": v[1], "warn": v[2], "trade": v[3], "draft": d.get("text", ""), "read": d.get("read")})
    return sorted(out, key=lambda x: (-x["score"], x["posted"]))[:80]


def money(rows):
    got = {}
    for c in rows:
        try:
            v = float(str(c.get("paid") or 0).replace(",", ""))
        except ValueError:
            v = 0
        if v:
            got[c.get("currency") or "US$"] = got.get(c.get("currency") or "US$", 0) + v
    n = lambda *s: sum(c["status"] in s for c in rows)
    return {"sent": len(rows), "talking": n("talking"), "won": n("won", "paid"), "paid": got, "answered": n("talking", "won", "paid")}


def state():
    m, c, L = me(), load("clients"), load("leads")
    due = [x for x in c if x["status"] == "sent" and x.get("follow", "9") <= today().isoformat()]
    return {"version": VERSION, "me": m, "cv": bool(load("cv")["text"]), "careful": load("cv").get("careful", False), "busy": {**BUSY}, "brain": {**brain.STATE, "models": {k: {"name": v["name"], "for": v["for"], "size": v["size"], "have": k in brain.installed()} for k, v in brain.MODELS.items()}},
            "trades": trades.public(), "leads": board(), "at": L["at"], "sources": L["status"], "places": market.places(m["trades"]), "clients": c, "due": [x["id"] for x in due], "money": money(c), "rates": load("rates"), "posts": load("posts"),
            "bios": {k: profiles.bio(k, m) for k in profiles.SITES}, "sites": profiles.SITES, "today": today().isoformat(), "free": round(shutil.disk_usage(DATA.anchor)[2] / 1e9, 1)}


def find():
    """One round of public searches."""
    with LOCK:
        if BUSY["find"]:
            return
        BUSY["find"] = True
    try:
        rows, status = market.fetch(me()["trades"])
        with LOCK:
            old = {x["id"]: x for x in load("leads")["rows"] if (x.get("posted") or x.get("found") or "") >= (today() - dt.timedelta(45)).isoformat()}
            old.update({x["id"]: {**x, "found": old.get(x["id"], {}).get("found", today().isoformat())} for x in rows})
            save("leads", {"rows": list(old.values())[-1500:], "at": time.time(), "status": status})
    finally:
        BUSY["find"] = False


def read_cv():
    """The careful reading. It only fills what is still empty, so it never changes your own answers."""
    text = load("cv")["text"]
    BUSY["read"], BUSY["read_error"] = "on", ""
    try:
        got = person.careful(text)
        with LOCK:
            m = me()
            for k, v in got.items():
                if v and (not m[k] or k == "languages" and m[k] == "English"):
                    m[k] = v
            have = {t.strip().lower() for t in m["tools"].split(",")}
            m["tools"] = ", ".join([t.strip() for t in m["tools"].split(",") if t.strip()] + [t for t in map(str.strip, got["tools"].split(",")) if t and t.lower() not in have])
            save("me", person.clean(m))
            if load("cv")["text"] == text:
                save("cv", {"text": text, "careful": True})
    except RuntimeError as e:
        BUSY["read_error"] = str(e)
    finally:
        BUSY["read"] = ""


def draft(i):
    x = next((x for x in load("leads")["rows"] if x["id"] == i), None)
    if not x:
        raise RuntimeError("This request is no longer in the list.")
    BUSY["writing"] = i
    try:
        a = reply.write(x, me())
        with LOCK:
            d = load("drafts")
            d[i] = {"text": a["text"], "read": a["read"], "skip": a["read"]["skip"], "at": time.time()}
            save("drafts", dict(sorted(d.items(), key=lambda t: t[1].get("at", 0))[-400:]))
        return d[i]
    finally:
        BUSY["writing"] = ""


def fill_posts(more=0):
    """Keep a week of posts ready."""
    m = me()
    with LOCK:
        rows = load("posts")
        if not rows:
            rows = [{"id": f"p{n}", "day": "", **p} for n, p in enumerate(profiles.first_posts(m))]
            save("posts", rows)
    left = [p for p in rows if not p.get("done")]
    if not brain.ready() or not m["trades"] or (len(left) >= 7 and not more):
        return
    BUSY["posts"] = True
    try:
        p = profiles.new_post(m, len(rows), [r["text"] for r in rows])
        if p:
            with LOCK:
                rows = load("posts")
                save("posts", rows + [{"id": f"p{int(time.time() * 1000)}", "day": "", **p}])
    finally:
        BUSY["posts"] = False


def worker():
    """Quiet work while Kaamyab is open: read the CV, look for clients, write the first replies, keep posts ready."""
    tried, wait = {}, 0
    while True:
        time.sleep(3)
        try:
            brain.rest()
            m, c = me(), load("cv")
            if c["text"] and not c.get("careful") and brain.ready() and not BUSY["read"] and tried.get(c["text"], 0) < 2:
                tried[c["text"]] = tried.get(c["text"], 0) + 1
                read_cv()
            if not m["done"]:
                continue
            if time.time() - load("leads")["at"] > 2 * 3600 and time.time() > wait:
                wait = time.time() + 900
                find()
            if brain.ready() and not BUSY["read"]:
                todo = next((x["id"] for x in board()[:4] if not x["draft"] and tried.get(x["id"], 0) < 2), None)
                if todo:
                    tried[todo] = tried.get(todo, 0) + 1
                    draft(todo)
                elif len([p for p in load("posts") if not p.get("done")]) < 7 and tried.get("post" + today().isoformat(), 0) < 12:
                    tried["post" + today().isoformat()] = tried.get("post" + today().isoformat(), 0) + 1
                    fill_posts()
            elif not load("posts"):
                fill_posts()
        except Exception as e:  # the next round tries again
            print("worker:", type(e).__name__, e, file=sys.stderr)


def follow_up(c):
    m, t = me(), trades.TRADES.get(c.get("trade", ""), {})
    return f"Hi, I wrote to you about \"{c['title'][:80]}\" on {dt.date.fromisoformat(c['date']).strftime('%d %B').lstrip('0')}. Do you still need help with it? If you do, tell me {t.get('asks', 'what matters most to you')}, and I can start from there.\n\n{m['name']}"


def act(path, b):
    """Everything the page can ask for."""
    if path == "/api/cv":
        text = str(b["text"])[:20000].strip() if b.get("text") else person.text_of(str(b.get("name", "")), str(b.get("data", "")))
        if len(text) < 40:
            raise RuntimeError("That is very short. Paste the whole text of your CV, or go on without it.")
        with LOCK:
            save("cv", {"text": text, "careful": False})
            m = me()
            m.update({k: v for k, v in person.quick(text).items() if v and not (k == "work" and m["work"])})
            save("me", m)
        return state()
    if path == "/api/me":
        with LOCK:
            m = person.clean({**me(), **{k: v for k, v in b.items() if k in person.EMPTY}})
            again = m["trades"] != me()["trades"]
            save("me", m)
            if again and load("leads")["at"]:
                save("leads", {**load("leads"), "at": 0})
            if not any(p.get("done") or p.get("edited") for p in load("posts")):
                save("posts", [{"id": f"p{n}", "day": "", **p} for n, p in enumerate(profiles.first_posts(m))])
        return state()
    if path == "/api/brain":
        size = str(b.get("size", ""))
        if size in brain.installed():
            brain.stop()
            brain.STATE.update(state="ready", size=size, error="")
        else:
            need = brain.MODELS.get(size, brain.MODELS["small"])["size"]
            if shutil.disk_usage(DATA.anchor)[2] < need + 2e9:
                raise RuntimeError(f"My AI needs {need / 1e9 + 2:.0f} GB of free space. Make some space first.")
            threading.Thread(target=brain.fetch, args=(size,), daemon=True).start()
            time.sleep(.3)
        return state()
    if path == "/api/find":
        if not BUSY["find"]:
            threading.Thread(target=find, daemon=True).start()
            time.sleep(.2)
        return state()
    if path == "/api/found":
        rows = market.social([p for p in b.get("posts", [])[:150] if isinstance(p, dict)], today())
        with LOCK:
            L = load("leads")
            have = {x["id"]: x for x in L["rows"]}
            new = [x["id"] for x in rows if x["id"] not in have]
            for x in rows:
                have[x["id"]] = {**x, "found": have.get(x["id"], x).get("found", x["found"])}
            save("leads", {**L, "rows": list(have.values())[-1500:]})
        return {"read": len(b.get("posts", [])), "new": len({x["id"] for x in board()} & set(new)), "fits": len({x["id"] for x in board()} & {x["id"] for x in rows}), "state": state()}
    if path == "/api/reply":
        x = next((x for x in load("leads")["rows"] if x["id"] == b.get("id")), None)
        if x and b.get("plain"):
            return {"text": reply.short(x, me()) if x["source"] == "X" else reply.plain(x, me())}
        return draft(str(b.get("id")))
    if path == "/api/check":
        m = me()
        x = next((x for x in load("leads")["rows"] if x["id"] == b.get("id")), {"title": "", "text": ""})
        text = style.tidy(str(b.get("text", "")))
        facts = json.dumps(m, ensure_ascii=False) + x["title"] + x["text"]
        return {"text": text, "notes": style.check(text, facts, "natural" if x.get("source") == "X" else "proposal")[:6]}
    if path == "/api/place":
        x = next(x for x in load("leads")["rows"] if x["id"] == b.get("id"))
        text = str(b.get("text", ""))[:5000]
        if re.search(r"\[[^\]\n]{2,}\]", text):
            raise RuntimeError("Some parts are still in [brackets]. Fill them in first.")
        with LOCK:
            d = load("drafts")
            d[x["id"]] = {**d.get(x["id"], {}), "text": text, "at": time.time()}
            save("drafts", d)
        return market.place(x, text)
    if path == "/api/client":
        with LOCK:
            rows, i = load("clients"), str(b.get("id"))
            c = next((c for c in rows if c["id"] == i), None)
            if b.get("remove"):
                rows = [r for r in rows if r["id"] != i]
            elif c:
                c.update({k: str(b[k])[:4000] for k in ("status", "note", "paid", "currency", "follow") if k in b})
            elif b.get("title"):
                rows.append({"id": f"own{int(time.time() * 1000)}", "title": str(b["title"])[:160], "who": str(b.get("who", ""))[:80], "url": "", "source": "Added by you", "trade": "", "sent": "", "date": today().isoformat(), "status": "talking", "follow": ""})
            else:
                x = next(x for x in load("leads")["rows"] if x["id"] == i)
                v = market.judge(x, me(), today())
                rows.append({**{k: x[k] for k in ("id", "title", "who", "url", "source")}, "trade": v[3] if v else "", "sent": str(b.get("text", ""))[:5000], "date": today().isoformat(), "status": "sent", "follow": (today() + dt.timedelta(3)).isoformat()})
            save("clients", rows)
        return state()
    if path == "/api/followup":
        return {"text": follow_up(next(c for c in load("clients") if c["id"] == b.get("id")))}
    if path == "/api/hide":
        with LOCK:
            save("hidden", (load("hidden") + [str(b["id"])])[-3000:])
        return state()
    if path == "/api/rate":
        p, m = b.get("profile") or {}, me()
        site = p.get("site")
        if site not in profiles.SITES:
            raise RuntimeError("This is not a profile page. Open your own profile first.")
        if p.get("own") is False:
            raise RuntimeError("This is someone else's profile. Open your own, then press Rate again.")
        r = profiles.rate(site, p, m, today())
        with LOCK:
            all_ = load("rates")
            r["before"] = all_.get(site, {}).get("score") if all_.get(site, {}).get("date") != r["date"] else all_[site].get("before")
            all_[site] = r
            save("rates", all_)
            m["handles"][site] = r["handle"]
            save("me", m)
        return state()
    if path == "/api/post":
        with LOCK:
            rows = load("posts")
            for p in rows:
                if p["id"] == b.get("id"):
                    if "text" in b:
                        p.update(text=str(b["text"])[:3000], size=profiles.size(str(b["text"])), edited=True)
                    if "done" in b:
                        p["done"], p["day"] = bool(b["done"]), today().isoformat() if b["done"] else ""
            if b.get("remove"):
                rows = [p for p in rows if p["id"] != b.get("id")]
            save("posts", rows)
        if b.get("more"):
            if not brain.ready():
                raise RuntimeError("New posts need my AI, and it is still on its way.")
            if not BUSY["posts"]:
                fill_posts(1)
        return state()
    if path == "/api/compose":
        return {"url": profiles.compose(str(b.get("site")), str(b.get("text", "")))}
    if path == "/api/scam":
        return {"signs": market.scam(str(b.get("text", ""))[:20000])}
    if path == "/api/pdf":
        m = me()
        c, _ = cv.tailor(cv.from_person(m), "", limit=8)
        target = Path.home() / "Documents" / "Kaamyab" / cv.file_name(m["name"] or "My", "CV")
        target.parent.mkdir(parents=True, exist_ok=True)
        pages = cv.to_pdf(cv.render(c, str(b.get("design", "modern"))), target)
        return {"file": str(target), "pages": pages}
    if path == "/api/wipe":
        if b.get("sure") != "DELETE":
            raise RuntimeError("Nothing was deleted.")
        with LOCK:
            for n in FILES:
                (DATA / f"{n}.json").unlink(missing_ok=True)
        return state()
    if path == "/api/bye":
        SEEN["bye"] = time.time()
        return {"ok": True}
    raise KeyError(path)


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, body, kind="application/json", code=200):
        b = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        for k, v in (("Content-Type", kind + ("; charset=utf-8" if "text" in kind or "json" in kind else "")), ("Content-Length", str(len(b))), ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"), ("X-Frame-Options", "SAMEORIGIN"),
                     ("Content-Security-Policy", "default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; script-src 'self'; frame-ancestors 'self'; base-uri 'none'; form-action 'none'")):
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(b)

    def allowed(self):
        """Only Kaamyab's own page may talk to it. Other websites and computers may not."""
        port = self.server.server_address[1]
        hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        origin = self.headers.get("Origin")
        return self.headers.get("Host") in hosts and (not origin or origin.removeprefix("http://") in hosts)

    def do_GET(self):
        if not self.allowed():
            return self.send({"error": "forbidden"}, code=403)
        p = urllib.parse.urlparse(self.path)
        if p.path in STATIC:
            return self.send((ROOT / STATIC[p.path][0]).read_bytes(), STATIC[p.path][1])
        if p.path == "/api/ping":
            SEEN.update(ping=time.time(), bye=0.0)
            return self.send({"ok": True, "code": VERSION})
        if p.path == "/api/state":
            return self.send(state())
        if p.path == "/cv":
            design = urllib.parse.parse_qs(p.query).get("design", ["modern"])[0]
            c, _ = cv.tailor(cv.from_person(me()), "", limit=8)
            return self.send(cv.render(c, design).encode(), "text/html")
        self.send({"error": "not found"}, code=404)

    def do_POST(self):
        if not self.allowed() or self.headers.get("Content-Type") != "application/json":
            return self.send({"error": "forbidden"}, code=403)
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if n > 14_000_000:
                return self.send({"error": "That file is too big. Use one under 10 MB."}, code=413)
            b = json.loads(self.rfile.read(n) or b"{}")
            if not isinstance(b, dict):
                raise ValueError
            self.send(act(self.path, b))
        except RuntimeError as e:
            self.send({"error": str(e)}, code=400)
        except (ValueError, StopIteration, KeyError, TypeError) as e:
            print("request:", self.path, type(e).__name__, e, file=sys.stderr)
            self.send({"error": "That did not work. Try again."}, code=400)


def main():
    port = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else PORT
    if sys.stderr is None or not sys.stderr:
        DATA.mkdir(parents=True, exist_ok=True)
        log = DATA / "log.txt"
        if log.exists() and log.stat().st_size > 1_000_000:
            log.unlink()
        sys.stderr = sys.stdout = open(log, "a", encoding="utf-8", buffering=1)
    http.server.ThreadingHTTPServer.allow_reuse_address = False
    try:
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler)
    except OSError:
        return  # already running
    brain.setup(ROOT / "engine", DATA / "ai")
    for size in brain.MODELS:  # a download that was stopped goes on by itself
        if (brain.HOME["models"] / f"{size}.part").exists() and not brain.installed():
            threading.Thread(target=brain.fetch, args=(size,), daemon=True).start()
            break
    threading.Thread(target=worker, daemon=True).start()
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        while "--stay" in sys.argv or not (SEEN["bye"] and time.time() - SEEN["bye"] > 6 or time.time() - SEEN["ping"] > 1200):
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    brain.stop()
    os._exit(0)


if __name__ == "__main__":
    main()
