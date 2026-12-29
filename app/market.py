"""Finds public requests from clients, in the person's own line of work, that cost nothing to answer. It never sends anything."""
import concurrent.futures as cf
import datetime as dt
import hashlib
import html
import json
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

import trades

R = lambda p: re.compile(p, re.I)
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Kaamyab", "Accept-Encoding": "identity"}
WHO = r"(?:editors?|animators?|designers?|artists?|illustrators?|photographers?|actors?|narrators?|writers?|managers?|developers?|engineers?|freelancers?|someone|builders?|experts?|programmers?|assistants?|translators?|tutors?|specialists?|creators?|producers?|composers?|help)"
HIRING = R(r"\[?\bhiring\b\]?|\[(?:task|request|paid)\]|\b(?:needed|wanted|required)\b|\b(?:looking for|looking to hire|seeking|need|want|searching for|in search of)\b.{0,60}\b" + WHO + r"\b|\bcommission(?:ing)? (?:an? )?(?:\w+ )?(?:artist|piece|portrait|drawing|painting|illustration)\b|^\W*(?:i |we )?needs? (?:an? |some |my |our )")
SELLING = R(r"\[?for hire\]?|\[offer\]|\b(?:available (?:for|to)|i (?:build|offer|fix|edit|draw|design|write|create|animate|translate)|i'm an? [\w ]{3,40}(?:offering|available|looking for (?:work|clients))|we (?:build|offer|create|design|edit)|my (?:services|portfolio|rates|commissions)|commissions? (?:are )?open|hire me|taking on|open (?:to|for) (?:work|commissions?)|dm me for|our (?:team|services))\b")
JOB_SEEKER = R(r"\blooking for (?:my |an? |new |the |any |some )*(?:first |next |new |full[- ]time |part[- ]time |remote |entry[- ]level |junior )*(?:job|role|position|opportunit\w+|internship|referrals?|work|clients?)\b|\blooking for (?:(?!for |someone |to |with |anyone )[\w-]+ ){0,5}(?:jobs?|internships?)\b|\bneed (?:an? |some )?(?:\w+ )?(?:job|work|clients?|gigs?|advice|feedback|money)\b|\breferrals\b|\b(?:open|available) (?:to|for) (?:new )?(?:roles|opportunities|work|projects)\b|\bany(?:one|body) hiring\b|\bplease hire me\b")
ADVICE = R(r"^(?:how|why|what|is it|should i|do you|anyone else|tips|advice|rant)\b|\b(?:are you|if you|if you're|you're) (?:looking|need|in need)|\?? let'?s talk\b|#ad\b")
CLOSED = R(r"\b(?:(?:position|role|job|commission) (?:is|has been) (?:now )?(?:filled|closed|taken)|\[(?:closed|filled|done)\]|no longer (?:reviewing|accepting|looking))\b")
SKIP = R(r"\b(?:homework|my (?:exam|thesis|dissertation|essay|assignment)|take (?:my|the) (?:exam|test|class)|hack (?:into|an?|the)|bypass|captcha solv\w*|fake (?:reviews?|accounts?|id|documents?|passport)|buy reviews|(?:rent|sell) (?:your|an?) (?:upwork|account)|casino|betting|gambling|porn\w*|escorts?|onlyfans|nsfw|k\*nk|18\+|adult (?:site|content|website)|carding|phishing)\b")
FEES = R(r"\b(?:registration|joining|security|training|application|onboarding|processing) fees?\b|(?:\byou (?:must|need to|have to|should|will|'ll)(?: first)? |(?:^|[.!\n]\s*)(?:please )?)pay (?:a|the|an|your) (?:[\w$-]+ )?(?:fee|deposit)\b|\b(?:buy|purchase) (?:a|the|your) (?:starter )?(?:kit|membership|license) (?:to|before)\b|\brefundable deposit\b")
RISK = [(R(r"\b(?:telegram|whats\s?app|signal app)\b"), "Asks to chat outside the site. Scams often start like this"),
        (R(r"\b(?:free (?:sample|trial|test)|unpaid|volunteer|for exposure|without pay|no pay)\b"), "May want free work"),
        (R(r"\b(?:rev(?:enue)?[- ]?share|profit share|equity only|royalt(?:y|ies) only|paid (?:after|once) (?:it|the) (?:sells|earns))\b"), "Pays only if it earns money"),
        (R(r"\b(?:cheque|check) (?:in advance|to deposit)|\bbuy (?:the )?equipment\b|\bgift cards?\b|\bcrypto(?:currency)? only\b|\bsend (?:me )?your (?:id|passport|bank|password|login)\b"), "This is a common scam sign"),
        (R(r"\b(?:easy money|earn \$?\d+ (?:a|per) day|no experience (?:needed|required).{0,40}\$\d{3,})\b"), "Sounds too good to be true")]
LOCAL = R(r"\bon-?site\b(?! (?:visits?|seo|search))|\bhybrid\b|\bin[- ]person\b|\b(?:must|need to|have to) (?:live|reside|be (?:based|located|living)) in\b|\b(?:us|u\.s\.|usa|uk|eu|canada|india|australia)[- ](?:based|only)\b")
NO_AI = R(r"\b(?:no|without|not|zero|don'?t use|do not use)(?: any)?(?: use of)? (?:ai|a\.i\.|chat ?gpt|llms?)\b(?! (?:experience|knowledge|skills?|background))|\bnon-ai\b|\bhuman[- ](?:written|made|drawn)\b")
LANGS = R(r"\b(hindi|bengali|urdu|tamil|telugu|marathi|punjabi|arabic|persian|farsi|turkish|russian|ukrainian|polish|german|spanish|french|dutch|italian|portuguese|chinese|mandarin|japanese|korean|vietnamese|thai|indonesian|tagalog|swedish|danish|norwegian|finnish|greek|hebrew|romanian|czech|hungarian)\b")
SENIOR = R(r"\b(?:senior|sr\.?|staff|principal|head of|director|vp)\b")
SOCIAL = {"reddit.com": ("Reddit", r"/comments/\w+"), "x.com": ("X", r"/status/\d+"), "twitter.com": ("X", r"/status/\d+"), "facebook.com": ("Facebook", r"/(?:posts|permalink)/[\w.]+|story_fbid=\w+|multi_permalinks=\d+")}
FORUMS = {"web": [("Bubble forum", "https://forum.bubble.io/c/jobs-freelance/13.rss?order=created"), ("WeWeb forum", "https://community.weweb.io/c/jobs/22.rss?order=created"), ("WordPress Jobs", "https://jobs.wordpress.net/feed/")],
          "ai": [("n8n forum", "https://community.n8n.io/c/jobs/13.rss?order=created"), ("Make forum", "https://community.make.com/c/hire-help/74.rss?order=created")]}


def get(url, timeout=18):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read(8_000_000).decode("utf-8", "replace")


def plain(s):
    s = re.sub(r"(?i)<br\s*/?>|</(p|li|div|h\d|tr)>", "\n", str(s or ""))
    return re.sub(r"\n{3,}", "\n\n", re.sub(r"[ \t]+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s)))).strip()


def day(v):
    try:
        if isinstance(v, (int, float)):
            return dt.datetime.fromtimestamp(v / 1000 if v > 1e11 else v).date().isoformat()
        if re.match(r"\d{4}-\d\d-\d\d", str(v)):
            return str(v)[:10]
        return dt.datetime.strptime(str(v)[5:16], "%d %b %Y").date().isoformat()
    except (ValueError, OSError):
        return ""


def pay_in(t):
    m = re.search(r"(?:US\s?)?[$€£]\s?\d[\d,.]*k?(?:\s?(?:-|–|to)\s?[$€£]?\s?\d[\d,.]*k?)?(?:\s?(?:/|per |an? )\s?(?:hr|hour|min(?:ute)?|word|video|image|piece|month|week|project|day|year|yr|clip|card|page|post|article)|\s(?:each|apiece))?", t or "", re.I)
    return m[0].strip(" .,") if m else ""


def lead(title, who, text, url, source, posted="", budget="", only=()):
    return {"id": hashlib.sha1(url.encode()).hexdigest()[:14], "title": " ".join(title.split())[:160], "who": who[:80], "text": text.strip()[:5000], "url": url, "source": source, "posted": posted, "budget": budget[:60], "only": list(only)[:12]}


def f_himalayas(q):
    d = json.loads(get("https://himalayas.app/jobs/api/search?" + urllib.parse.urlencode({"q": q, "employment_type": "Contractor"})))
    return [lead(x["title"], x["companyName"], plain(x["description"]), x["applicationLink"], "Himalayas contracts", day(x["pubDate"]),
                 f"{x['minSalary']} to {x['maxSalary']} {x.get('currency', '')} {x.get('salaryPeriod', '')}" if x.get("minSalary") else "", [str(c) for c in x.get("locationRestrictions") or []]) for x in d["jobs"]]


# Bluesky is mostly chat, so a post must say plainly that its writer, or a client, is looking now.
PLAINLY = R(r"\b(?:i'm|i am|we're|we are|we|client is|is|needs?|now) (?:currently |still |also |actively )*(?:looking for|need|hiring|seeking)\b|\bneeds? an? |\bhiring\b|\bopen call\b|\bpaid\b")
CHAT = R(r"\b(?:if (?:you|u|anyone|any|your)|anyone(?: is)?(?: ever)? looking|ever looking|look no|i'm free|i'm here|hire me|my (?:rates|work)|dm me|portfolio below)\b|\blooking for an? [\w ]{3,30}\?")


# Accounts that collect other people's requests to sell access to them. The client never sees an answer there.
MIDDLEMAN = R(r"\bnew client request\b|\bclients asked\b|\ba client (?:needs|wants|is (?:looking|seeking|searching))\b|\bclient needs a\b|\b(?:join|sign up|subscribe)\b.{0,40}\b(?:leads?|requests?|gigs)\b")


def f_bluesky(who):
    d = json.loads(get("https://api.bsky.app/xrpc/app.bsky.feed.searchPosts?" + urllib.parse.urlencode({"q": f'"looking for a{"n" if who[0] in "aeiou" else ""} {who}"', "limit": 50, "sort": "latest", "lang": "en"})))
    out = []
    for p in d["posts"]:
        t, a = p["record"].get("text", ""), p["author"]["handle"]
        if not p["record"].get("reply") and wants(t, "") and PLAINLY.search(t) and not CHAT.search(t) and not MIDDLEMAN.search(t):
            out.append(lead(t.replace("\n", " ")[:120], "@" + a, t, f"https://bsky.app/profile/{a}/post/{p['uri'].rsplit('/', 1)[1]}", "Bluesky", day(p["record"].get("createdAt")), pay_in(t)))
    return out


def f_feed(name, url):
    out, full = [], "{http://purl.org/rss/1.0/modules/content/}encoded"
    for i in ET.fromstring(get(url).strip()).iter("item"):
        t, body, link = plain(i.findtext("title")), plain(i.findtext(full) or i.findtext("description")), i.findtext("link")
        if link and (name.endswith("Jobs") or wants(t, body)):
            out.append(lead(t, i.findtext("{http://purl.org/dc/elements/1.1/}creator") or "", body, link, name, day(i.findtext("pubDate")), pay_in(body)))
    return out


def wants(title, text):
    """True when someone wants to pay for work. False when they sell their own, look for a job or only ask for advice."""
    said = f"{title}\n{text[:600]}"
    tagged = re.search(r"\[(?:hiring|task|request|paid)\]", title, re.I)
    if JOB_SEEKER.search(title + "\n" + text[:300]) or re.search(r"\[(?:for hire|offer)\]", title, re.I):
        return False
    if tagged:
        return True
    return bool(HIRING.search(said)) and not SELLING.search(said) and not ADVICE.search(title)


def fetch(mine):
    jobs = []
    for k in mine:
        t = trades.TRADES.get(k)
        if t:
            jobs += [(f"Himalayas: {q}", f_himalayas, (q,)) for q in t["search"]] + [(f"Bluesky: {t['who']}", f_bluesky, (t["who"],))] + [(n, f_feed, (n, u)) for n, u in FORUMS.get(k, [])]
    out, status = {}, []
    with cf.ThreadPoolExecutor(6) as pool:
        for (name, *_), f in [(j, pool.submit(j[1], *j[2])) for j in jobs]:
            try:
                rows = f.result()
                status.append({"name": name, "ok": True, "count": len(rows)})
                out.update({x["id"]: x for x in rows})
            except Exception as e:  # one site being down must not stop the others
                status.append({"name": name, "ok": False, "count": 0, "error": type(e).__name__})
    return list(out.values()), status


def social(posts, today):
    """Posts read from a Reddit, X or Facebook page that the user has open."""
    out = {}
    for p in posts:
        u = urllib.parse.urlparse(str(p.get("url", "")))
        name, rx = next((v for k, v in SOCIAL.items() if u.hostname and (u.hostname == k or u.hostname.endswith("." + k))), ("", ""))
        if u.scheme != "https" or not name or not re.search(rx, u.path + "?" + u.query):
            continue
        q = urllib.parse.urlencode([(k, v) for k, v in urllib.parse.parse_qsl(u.query) if k in ("story_fbid", "id", "multi_permalinks")])
        text, title = str(p.get("text", "")).strip(), " ".join(str(p.get("title", "")).split())
        if not wants(title or text[:200], text):
            continue
        if not title:
            lines = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text) if s.strip()]
            title = next((s for s in lines if len(s) > 14 and HIRING.search(s)), lines[0] if lines else "")[:140]
        x = lead(title, str(p.get("who") or ""), text or title, f"https://{u.hostname}{u.path}" + ("?" + q if q else ""), name, day(str(p.get("when") or "")), pay_in(title + "\n" + text[:700]))
        x["found"] = today.isoformat()
        out[x["id"]] = x
    return list(out.values())


def judge(x, me, today):
    """(score, good, warnings, trade), or None when it is not for this person."""
    body = x["title"] + "\n" + x["text"]
    k = trades.kind(x["title"], x["text"], me["trades"])
    if not k or CLOSED.search(body) or SKIP.search(body) or FEES.search(body) or JOB_SEEKER.search(x["title"]) or MIDDLEMAN.search(body) or SENIOR.search(x["title"]):
        return None
    home, speaks = me.get("country", "").strip().lower(), me.get("languages", "").lower()
    if x.get("only") and home and not any(home == c.lower() or c.lower() in ("worldwide", "anywhere") for c in x["only"]):
        return None
    m = LOCAL.search(x["title"] + "\n" + x["text"][:600])
    if m and not (home and home in x["text"].lower()[max(0, m.start() - 80):m.end() + 160]):
        return None
    tongue = LANGS.search(x["title"])
    if tongue and tongue[1].lower() not in speaks:
        return None
    t = trades.TRADES[k]
    s, good, warn = 44, [t["name"]], [w for rx, w in RISK if rx.search(body)]
    s += 12 if t["rx"].search(x["title"]) else 0
    mine = {w.strip().lower() for w in me.get("tools", "").split(",") if w.strip()}
    if re.search(r"\b(?:tried|used) (?:ai|chat ?gpt)\b", body, re.I):
        warn.append("AI texts already disappointed them, so write this work yourself")
    asked = trades.tools_in(body)
    hit = [n for n in asked if n.lower() in mine]
    if hit:
        s += min(12, 5 * len(hit))
        good.append("Uses " + ", ".join(hit[:3]))
    elif asked and mine:
        warn.append(f"Mentions {asked[0]}, which you did not list")
        s -= 6
    if re.search(r"annual|year|annum|\byr", x["budget"], re.I) or re.search(r"\bfull[- ]time\b", x["title"], re.I):
        s -= 8
        warn.append("A long job, so pay comes later")
    elif re.search(r"\d", x["budget"]):
        s += 12
        good.append("Names a price")
    if x["source"] != "Himalayas contracts":
        s += 7
        good.append("Posted by the client")
    if x["posted"]:
        age = (today - dt.date.fromisoformat(x["posted"])).days
        s += 10 if age <= 1 else 5 if age <= 4 else 0 if age <= 14 else -14
        if age > 45:
            return None
        if age <= 1:
            good.append("New")
    if NO_AI.search(body):
        warn.append("They do not want AI used for this work")
    s -= 14 * len([w for w in warn if "scam" in w.lower() or "too good" in w or "free work" in w or "only if" in w])
    return max(0, min(99, s)), good, warn, k


def places(mine):
    """Pages to open and scroll. Kaamyab reads what is on the screen."""
    q, out, seen = urllib.parse.quote, [], set()
    for k in mine:
        t = trades.TRADES.get(k)
        for sub in (t["subs"] if t else []):
            if sub not in seen:
                seen.add(sub)
                url = f"https://www.reddit.com/r/{sub}/search/?q={q('title:hiring OR title:task OR title:paid OR title:looking')}&restrict_sr=1&sort=new" if sub not in ("WebDeveloperJobs", "VideoEditingJobs", "HireaWriter", "PhotoshopRequest") else f"https://www.reddit.com/r/{sub}/new/"
                out.append({"site": "Reddit", "name": f"r/{sub}", "url": url})
    for k in mine:
        t = trades.TRADES.get(k)
        if t:
            w = t["who"]
            a = "an" if w[0] in "aeiou" else "a"
            out.append({"site": "X", "name": f"People who need {a} {w}", "url": "https://x.com/search?q=" + q(f'("looking for {a} {w}" OR "need {a} {w}" OR "hiring {a} {w}") -filter:replies') + "&f=live"})
            out.append({"site": "Facebook", "name": f"Posts that need {a} {w}", "url": "https://www.facebook.com/search/posts/?q=" + q(f"looking for {a} {w}")})
    return out


def scam(text):
    """Plain warning signs in a message or offer. No sign does not prove it is safe."""
    more = [(FEES, "They want you to pay first. Real clients pay you"), (R(r"\b(?:otp|verification code|one[- ]time code|6[- ]digit code)\b"), "They ask for a code. Never share codes"),
            (R(r"\b(?:password|log ?in details|remote access|anydesk|teamviewer)\b"), "They ask for access to your accounts or computer"), (R(r"\b(?:overpa(?:y|id)|send (?:back|the rest)|refund the difference)\b"), "Sending money back is a well-known scam"),
            (R(r"\.(?:exe|scr|bat|msi|apk)\b|\bdownload (?:this|the|our) (?:app|software|tool)\b"), "They want you to open or install something. This can be a virus"), (R(r"\b(?:urgent(?:ly)?|act now|only today|immediately hired|you(?:'re| are) hired)\b"), "They push you to hurry"),
            (R(r"\b(?:bit\.ly|tinyurl|t\.me/|wa\.me/)\S*"), "The link hides where it goes, or moves the chat elsewhere")]
    return list(dict.fromkeys(w for rx, w in more + RISK if rx.search(text)))


def place(x, text):
    """Where an approved reply goes. The site's own page opens, and the user presses its Send button."""
    u, q, who = urllib.parse.urlparse(x["url"]), urllib.parse.quote, x.get("who", "").strip()
    if x["source"] == "X":
        n = re.search(r"/status/(\d+)", u.path)
        return {"url": f"https://x.com/intent/post?in_reply_to={n[1]}&text={q(text)}" if n else x["url"], "look": True}
    if x["source"] == "Reddit":
        name = re.fullmatch(r"(?:/?u/)?([\w-]{3,20})", who)
        said = x["title"] + " " + x["text"]
        if name and not re.search(r"\b(?:comment|reply) (?:below|here|on this|with)|\b(?:leave|drop) a comment|\bno (?:dms?|pms?)\b", said, re.I):
            topic = re.sub(r"^(?:\[[^\]]*\]\s*)+", "", x["title"])
            return {"url": f"https://www.reddit.com/message/compose/?to={q(name[1])}&subject={q(topic[:90])}&message={q(text)}"}
    if "forum" in x["source"] and re.fullmatch(r"[\w.-]{2,60}", who):
        return {"url": f"{u.scheme}://{u.netloc}/new-message?username={q(who)}&title={q(x['title'][:90])}&body={q(text)}"}
    return {"url": x["url"]}
