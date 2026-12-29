"""Run from the project folder: python -m unittest discover tests"""
import base64, datetime as dt, io, json, os, re, sys, tempfile, threading, unittest, urllib.error, urllib.request, zipfile
from pathlib import Path
from unittest import mock
APP = Path(__file__).resolve().parents[1] / "app"
sys.path.insert(0, str(APP)); os.environ["KAAMYAB_DATA"] = tempfile.mkdtemp()
import brain, cv, main, market, person, profiles, reply, trades
D = dt.date(2026, 12, 29)
PEOPLE = {
 "video": ("Video Editor", "Premiere Pro", "Edited 12 wedding films", "[Hiring] Video editor for my travel channel", "I have 3 hours of clips and need a 10 minute video."),
 "motion": ("Motion Designer", "After Effects", "Animated a logo for a bank", "[Hiring] Animator for a 30 second explainer", "The script is ready."),
 "design": ("Graphic Designer", "Illustrator", "Designed menus for a cafe", "[Hiring] Logo designer for a bakery", "We need a logo and a sign."),
 "art": ("Illustrator", "Procreate", "Drew a children's book", "[Hiring] Looking for an artist for a character sheet", "Two characters, full body."),
 "photo": ("Photo Editor", "Lightroom", "Edited 300 product photos", "[Paid] Retouch 5 old family photos", "They are scratched."),
 "voice": ("Voice Over Artist", "Audacity", "Narrated two audiobooks", "[Hiring] Voice actor for a short game", "About 400 words, calm tone."),
 "writing": ("Content Writer", "Notion", "Wrote 20 articles about farming", "[Hiring] Blog writer for a garden shop", "Four posts of 800 words."),
 "social": ("Social Media Manager", "Canva", "Managed the Instagram page of a gym", "[Hiring] Social media manager for a dentist", "Three posts a week."),
 "web": ("Web Developer", "WordPress", "Built a shop for a florist", "[Hiring] WordPress website for a plumber", "Five pages and a form."),
 "ai": ("Automation Developer", "n8n", "Automated invoices for a clinic", "[Hiring] Build an n8n automation for my orders", "Orders come by email."),
 "data": ("Virtual Assistant", "Excel", "Cleaned a list of 2000 shops", "[Task] Data entry from PDF to Excel", "There are 40 pages."),
 "language": ("Translator", "Word", "Translated a cookbook", "[Hiring] English to Urdu translator for a leaflet", "Two pages."),
}
def who(k, **more):
    title, tool, did, *_ = PEOPLE[k]
    return person.clean({**person.EMPTY, "name": "Sam Reed", "trades": [k], "tools": tool, "country": "Kenya", "languages": "English, Urdu", "rate": "20", "links": "samreed.com", "work": [{"title": "Last job", "did": did, "link": ""}], **more})
def lead(title, text="", source="Reddit", **more):
    return {**market.lead(title, "u/buyer_1", text, "https://www.reddit.com/r/x/comments/abc/", source, D.isoformat()), **more}
class EveryTrade(unittest.TestCase):
    def test_cv_request_reply_and_profile(self):
        self.assertEqual(set(PEOPLE), set(trades.TRADES))
        for k, (title, tool, did, ask, text) in PEOPLE.items():
            with self.subTest(k):
                self.assertIn(k, person.quick(f"Sam Reed\n{title}\nNairobi, Kenya | sam@samreed.com\nLast job: {did}\nI use {tool}. {title} since 2020.")["trades"])
                m, x = who(k), lead(ask, text)
                v = market.judge(x, m, D); self.assertTrue(v, ask); self.assertEqual(v[3], k)
                t = reply.plain(x, m); self.assertIn(did[1:], t); self.assertIn("US$20 an hour", t); self.assertIn("samreed.com", t)
                for site, s in profiles.SITES.items(): b = profiles.bio(site, m); self.assertTrue(20 < len(b) <= s["bio"], (site, b)); self.assertTrue(profiles.says_job(b, m), b)
                for p in profiles.first_posts(m): self.assertLessEqual(p["size"], 280)
                self.assertTrue(market.places([k])); self.assertIn("function banner", (APP / "app.js").read_text("utf8")); self.assertRegex((APP / "app.js").read_text("utf8"), rf"\n  {k}\(c, w, h")
class Titles(unittest.TestCase):
    def test_real_titles(self):
        for k, rows in json.loads((APP.parent / "tests" / "titles.json").read_text("utf8")).items():
            for t in rows:
                with self.subTest(t): self.assertEqual((trades.kind(t, "", [k] if k != "none" else list(trades.TRADES)), market.wants(t, "") or k == "none"), ("" if k == "none" else k, True))
    def test_not_clients(self):
        for t in ("Need advice on pricing my edits", "How do I find an artist?", "[For Hire] Artist, commissions open", "Need a job as an editor", "Do you need a logo? Let's talk", "Looking for a designer job"): self.assertFalse(market.wants(t, ""), t)
class Rules(unittest.TestCase):
    def test_drops(self):
        m = who("video")
        for t, b in (("[For Hire] Video editor", "My rates are low"), ("Looking for a video editor job", ""), ("New client request: a client needs a video editor", ""), ("[Hiring] Video editor", "You must first pay a registration fee of $20"), ("[Hiring] Video editor for my casino", ""), ("[Hiring] Video editor", "Must live in Texas"),
                     ("[Hiring] Senior video editor", ""), ("[Hiring] Hindi video editor", ""), ("[Hiring] Plumber", ""), ("[Hiring] Video editor", "The position is filled")):
            x = lead(t, b); self.assertFalse(market.wants(t, b) and market.judge(x, m, D), (t, b))
    def test_warns(self):
        v = market.judge(lead("[Hiring] Video editor", "Make a free sample first. Message me on Telegram."), who("video"), D); self.assertEqual(len(v[2]), 2)
    def test_scam(self):
        self.assertGreaterEqual(len(market.scam("Congrats you are hired! Pay a refundable deposit, then send the verification code and download our app.")), 4)
        self.assertEqual(market.scam("Hello, can you edit a two minute video for my shop? I pay $50."), [])
    def test_region(self):
        x = lead("Video Editor", "Contract", "Himalayas contracts", only=["Germany"]); self.assertIsNone(market.judge(x, who("video"), D)); self.assertTrue(market.judge(x, who("video", country="Germany"), D))
    def test_social(self):
        got = market.social([{"url": "https://www.reddit.com/r/a/comments/1x/", "title": "[Hiring] Video editor", "text": "x"}, {"url": "https://evil.com/comments/1x", "title": "[Hiring] Video editor"}, {"url": "javascript:alert(1)", "title": "[Hiring] Video editor"}, {"url": "https://www.reddit.com/r/a/comments/2x/", "title": "How do I get a job?"}], D)
        self.assertEqual(len(got), 1)
class Truth(unittest.TestCase):
    def test_only_real_facts(self):
        text = "Ana Cruz\nWriter\nWrote 20 articles about farming."
        self.assertTrue(person.true_to("Wrote 20 articles about farming", text)); self.assertFalse(person.true_to("Wrote 200 articles about farming", text)); self.assertFalse(person.true_to("Managed a team of award winning journalists", text))
        fake = {"name": "Ana Cruz", "about": "Award winning author with 10 years of experience", "country": "", "languages": [], "tools": ["Photoshop"], "work": [{"title": "Farming articles", "did": "Wrote 20 articles about farming", "link": "https://made-up.com"}], "jobs": [], "education": ""}
        with mock.patch.object(brain, "ask", return_value=fake): a = person.careful(text)
        self.assertEqual((a["about"], a["tools"], a["work"][0]["link"]), ("", "", "")); self.assertEqual(a["work"][0]["did"], "Wrote 20 articles about farming")
    def test_posts_do_not_claim(self):
        with mock.patch.object(brain, "ask", return_value={"post": "Last week I helped my client grow sales by 40% with one simple edit."}): p = profiles.new_post(who("video"), 0); self.assertNotIn("client", p["text"]); self.assertIn("first five seconds", p["text"])
    def test_reply_reads(self):
        seq = [{"poster": "client", "wants": "a 10 minute travel video", "why": "", "details": ["3 hours of clips"], "must_live_in": "", "reply_must_include": ["time zone"], "unclear": ""}, {"opening": "Cutting 3 hours of clips down to 10 minutes is mostly choosing.", "plan": "I'd cut the first minute and send it to you, so we agree on the pace early.", "work": 1, "question": "Do you have music you like?"}]
        def fake(*a, **k): return seq[0] if "poster" in json.dumps(a[2]) else seq[1]
        with mock.patch.object(brain, "ask", side_effect=fake): a = reply.write(lead(PEOPLE["video"][3], PEOPLE["video"][4] + " Tell me your time zone."), who("video"))
        self.assertIn("3 hours", a["text"]); self.assertIn("I'm in Kenya.", a["text"]); self.assertNotIn("Pakistan", a["text"])
class Rules2(unittest.TestCase):
    def test_reply_rules(self):
        post = "[Hiring] Logo for a coffee van\nThe van is in Bristol. I need 4 clips per episode."
        self.assertIn("it copies words from the example", reply.problems("plan", "I'd make the logo. After that I'd add a daily limit, so you know.", post, set()))
        self.assertIn("the post already answers it", reply.problems("question", "How many clips do you want?", post, set())); self.assertEqual(reply.problems("question", "Which words go on the van door?", post, set()), [])
        said = {"poster": "client who will pay someone to do work", "wants": "a logo", "why": "", "details": [], "must_live_in": "Bristol", "reply_must_include": [], "unclear": []}
        with mock.patch.object(brain, "ask", return_value=said): self.assertEqual(reply.read(lead("[Hiring] Logo for a coffee van", "The van is in Bristol."))["skip"], ""); self.assertIn("Bristol", reply.read(lead("[Hiring] Logo", "You must live in Bristol."))["skip"])
    def test_tips(self):
        import tips
        self.assertEqual(set(tips.TIPS), set(trades.TRADES))
        for k, v in tips.TIPS.items():
            for t in v: self.assertLessEqual(profiles.size(t), 270); self.assertEqual(len(v), 6)
class Files(unittest.TestCase):
    def test_docx_txt_and_bad(self):
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w") as z: z.writestr("word/document.xml", "<w:p><w:t>Ana Cruz &amp; Co</w:t></w:p><w:p><w:t>" + "Writer in Peru. " * 6 + "</w:t></w:p>")
        self.assertIn("Ana Cruz & Co\n", person.text_of("a.docx", base64.b64encode(b.getvalue()).decode()))
        for n, d in (("a.png", b"\x89PNG" * 40), ("a.pdf", b"%PDF-1.4 broken"), ("a.txt", b"hi")):
            with self.assertRaises(RuntimeError): person.text_of(n, base64.b64encode(d).decode())
class Rating(unittest.TestCase):
    def test_good_and_bad(self):
        m = who("video"); post = {"text": "A video edit", "when": D.isoformat()}
        good = {"about": "Video editor. samreed.com", "link": "samreed.com", "photo": True, "banner": True, "pinned": True, "place": "Kenya", "posts": [post] * 3}
        self.assertEqual(profiles.rate("x", good, m, D)["score"], 100)
        r = profiles.rate("x", {"about": "", "link": "", "photo": False, "banner": False, "pinned": False, "posts": None}, m, D); self.assertEqual(r["score"], 0); self.assertIn("Posted this week", r["unseen"])
        self.assertFalse(profiles.rate("facebook", {"about": None, "link": None, "banner": True, "posts": None}, m, D)["sure"])
class Server(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        c.s = main.http.server.ThreadingHTTPServer(("127.0.0.1", 0), main.Handler); c.p = c.s.server_address[1]; threading.Thread(target=c.s.serve_forever, daemon=True).start(); brain.setup(main.DATA / "none", main.DATA / "ai")
    @classmethod
    def tearDownClass(c): c.s.shutdown(); c.s.server_close()
    def call(self, path, body=None, **h):
        r = urllib.request.Request(f"http://127.0.0.1:{self.p}{path}", None if body is None else json.dumps(body).encode(), {"Content-Type": "application/json", **h})
        try:
            with urllib.request.urlopen(r) as a: return a.status, a.read()
        except urllib.error.HTTPError as e:
            with e: return e.code, e.read()
    def test_outsiders(self):
        for h in ({"Origin": "https://evil.com"}, {"Host": "evil.com"}): self.assertEqual(self.call("/api/state", **h)[0], 403); self.assertEqual(self.call("/api/me", {}, **h)[0], 403)
        self.assertEqual(self.call("/api/me", {}, **{"Content-Type": "text/plain"})[0], 403); self.assertEqual(self.call("/../main.py")[0], 404)
    def test_whole_day(self):
        self.call("/api/cv", {"text": "Sam Reed\nVideo Editor\nKenya\nLast job: Edited 12 wedding films\nPremiere Pro video editor"}); s = json.loads(self.call("/api/me", {"rate": "20", "done": True})[1]); self.assertEqual(s["me"]["trades"], ["video"]); self.assertTrue(s["posts"])
        now = dt.datetime.now().isoformat(); r = json.loads(self.call("/api/found", {"posts": [{"url": "https://www.reddit.com/r/a/comments/1x/", "title": "[Hiring] Video editor for my channel", "text": "3 hours of clips", "who": "u/buyer_1", "when": now}]})[1]); self.assertEqual(r["fits"], 1)
        i = r["state"]["leads"][0]["id"]; self.assertEqual(self.call("/api/place", {"id": i, "text": "Hi [fill this]"})[0], 400); self.assertIn("/message/compose/?to=buyer_1", json.loads(self.call("/api/place", {"id": i, "text": "Hi there"})[1])["url"])
        s = json.loads(self.call("/api/client", {"id": i, "text": "Hi there"})[1]); self.assertEqual((s["money"]["sent"], len(s["leads"])), (1, 0)); s = json.loads(self.call("/api/client", {"id": i, "status": "paid", "paid": "120", "currency": "US$"})[1]); self.assertEqual(s["money"]["paid"], {"US$": 120.0})
        self.assertIn("wrote to you about", json.loads(self.call("/api/followup", {"id": i})[1])["text"]); self.assertEqual(self.call("/api/rate", {"profile": {"site": "x", "own": False}})[0], 400); self.assertIn(b"Sam Reed", self.call("/cv")[1])
        self.assertEqual(self.call("/api/wipe", {"sure": "no"})[0], 400); self.call("/api/wipe", {"sure": "DELETE"}); self.assertEqual(main.me()["name"], "")
class Private(unittest.TestCase):
    def test_nothing_personal_inside(self):
        mine = APP.parent / "tests" / "private.txt"  # your own words to keep out of the app. This file is never uploaded.
        if not mine.exists(): self.skipTest("no private.txt")
        words = mine.read_text("utf8").strip()
        for f in [*APP.glob("*.py"), *APP.glob("*.js"), *APP.glob("*.html"), *APP.glob("*.cs"), *(APP / "window").glob("*.js"), *APP.parent.glob("*.cs"), *APP.parent.glob("*.txt")]:
            self.assertIsNone(re.search(words, f.read_text("utf8"), re.I), f.name)
if __name__ == "__main__": unittest.main()
