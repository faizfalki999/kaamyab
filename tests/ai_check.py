"""Real AI, made-up people and posts: python tests/ai_check.py <model folder> <what> [size]. Prints everything for a person to read."""
import sys, time, os, tempfile
from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(R / "app"), str(R / "tests")]; os.environ["KAAMYAB_DATA"] = tempfile.mkdtemp()
import brain, person, profiles, reply, market, datetime as dt
brain.setup(R / "app" / "engine", Path(sys.argv[1])); what = sys.argv[2]
if len(sys.argv) > 3: brain.STATE["size"] = sys.argv[3]
def who(k, tools, *work, **m): return person.clean({**person.EMPTY, "name": "Sam Reed", "trades": [k], "tools": tools, "country": "Kenya", "languages": "English", "rate": "20", "start": "now", "links": "samreed.com", "work": [dict(zip(("title", "did", "link"), w)) for w in work], **m})
V = who("video", "Premiere Pro, After Effects", ("Desi Kitchen", "Edited 40 long videos and 120 shorts for a cooking channel", "youtube.com/@desikitchen"), ("Lit Fest opener", "Animated a 20 second title sequence", ""))
G = who("design", "Illustrator, Figma", ("Tea menu", "Designed a menu for a tea house", "samreed.com/tea"))
W = who("writing", "Google Docs, WordPress", ("Farm blog", "Wrote 20 articles about small farms", "samreed.com/farm"))
POSTS = {"v": (V, "[Hiring] Editor for weekly podcast clips, $25 per clip", "I run a podcast about small business. Each episode is 70 minutes. I need 4 vertical clips per episode with captions, max 45 seconds. My last editor always picked boring moments. Episodes come out on Tuesdays. Please tell me your time zone.", "Reddit"),
 "g": (G, "[Hiring] Logo for a mobile coffee van", "I'm opening a coffee van in Bristol in spring. The logo goes on the van door, cups and Instagram. I like hand drawn things but not cartoons. Budget is 200 pounds.", "Reddit"),
 "w": (W, "Looking for a writer for our garden shop blog", "We sell seeds online. Need 4 posts a month about growing vegetables on balconies. We tried ChatGPT and customers noticed.", "WordPress Jobs"),
 "x": (V, "Need a video editor for a 2 minute wedding highlight, footage is 4 hours, paid", "Need a video editor for a 2 minute wedding highlight, footage is 4 hours, paid", "X"),
 "s": (G, "Looking for a job as graphic designer, any leads?", "I just graduated and need work.", "Reddit")}
t0 = time.time()
if what == "cv":
    t = "JOY WANJIRU\nVoice Over Artist, Nairobi\njoy@example.com\nI record calm English and Swahili narration from a treated home studio using Audacity and Reaper.\nSELECTED WORK\nNarrated the safety film for Coast Ferries, 6 minutes.\nTwo children's audiobooks for Tumaini Books: 'The Red Kite' and 'Moon Goat'.\nEXPERIENCE\nRadio presenter, Pwani FM, 2019-2022. Hosted the evening show.\nEDUCATION\nDiploma in Mass Communication, KIMC, 2018\nLanguages: English, Swahili"
    a = person.careful(t); [print(k, "=", v) for k, v in a.items()]
elif what == "posts":
    old = []
    for n in range(4):
        p = profiles.new_post(V if n % 2 else W, n, old); print("-", p and (p["kind"], p["text"])); old += [p["text"]] if p else []
else:
    for c in what:
        m, a, b, s = POSTS[c]; t = time.time(); r = reply.write(market.lead(a, "x", b, "https://x.com/a/status/1", s, dt.date.today().isoformat(), market.pay_in(a)), m)
        print(f"=== {a} ({time.time()-t:.0f}s)\nREAD {r['read']}\n--- \n{r['text']}\n")
print(f"{time.time()-t0:.0f}s with {brain.SERVER['size']}"); brain.stop()
