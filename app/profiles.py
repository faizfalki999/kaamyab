"""Rates your public profiles the way a client would look at them, and writes better texts from your real work.

It rates only what was on the page. Something it could not see is left out of the score and said openly.
"""
import datetime as dt
import re

import brain
import person
import style
import trades

R = lambda p: re.compile(p, re.I)
SITES = {"x": {"name": "X", "bio": 160, "login": "https://x.com/i/flow/login", "me": "https://x.com/home", "edit": "https://x.com/settings/profile", "banner": [1500, 500]},
         "reddit": {"name": "Reddit", "bio": 200, "login": "https://www.reddit.com/login", "me": "https://www.reddit.com/user/me/", "edit": "https://www.reddit.com/settings/profile", "banner": [1920, 384]},
         "facebook": {"name": "Facebook", "bio": 101, "login": "https://www.facebook.com/login", "me": "https://www.facebook.com/me", "edit": "https://www.facebook.com/me", "banner": [1640, 624]}}
VAGUE = R(r"\b(dreamer|believer|hustl\w+|entrepreneur|lover|enthusiast|just (?:a|here)|living (?:my|life)|ambitious|passionate|professional|expert|guru|ninja)\b")


def says_job(text, me):
    return any(trades.TRADES[k]["rx"].search(text or "") for k in me["trades"])


def recent(posts, today):
    days = []
    for p in posts or []:
        try:
            days.append((today - dt.date.fromisoformat(str(p.get("when", ""))[:10])).days)
        except ValueError:
            pass
    return min(days) if days else None


def rate(site, p, me, today):
    """{"score", "items", "unseen"}. Every item says what a client sees and the one thing to do."""
    items, unseen = [], []

    def add(name, most, got, tip):
        if got is None:
            unseen.append(name)
        else:
            items.append({"name": name, "got": round(most * float(got)), "of": most, "tip": "" if got >= 1 else tip})

    about, mine = p.get("about"), person.folio(me).lower().removeprefix("https://").removeprefix("www.").rstrip("/")
    who = trades.TRADES[me["trades"][0]]["who"] if me["trades"] else "freelancer"
    last, own = recent(p.get("posts"), today), p.get("posts")
    bio = None if about is None else (1 if says_job(about, me) and not VAGUE.search(about) else .6 if says_job(about, me) else 0)
    link = None if p.get("link") is None and about is None else (1 if mine and mine.split("/")[0] in f"{p.get('link', '')} {about or ''}".lower() else .6 if p.get("link") else 0)
    shows = None if not own else min(1, sum(1 for x in own if says_job(x.get("text", ""), me)) / 3)
    if site == "x":
        add("Profile picture", 10, p.get("photo"), "Add a clear picture of your face, or your logo.")
        add("Banner", 12, p.get("banner"), "The banner is empty. Use the one I made for you.")
        add("Bio says what you do", 22, bio, f"Say plainly that you are a {who}. My bio does that.")
        add("Link to your work", 18, link, "Add the link to your work in the website field.")
        add("Pinned post", 12, p.get("pinned"), "Pin one post that shows your best work.")
        add("Posted this week", 12, None if last is None else 1 if last <= 7 else .4 if last <= 30 else 0, "Post one of the posts I wrote. Regular posts show that you are active.")
        add("Posts show your work", 10, shows, "At least three posts should show something you made.")
        add("Place", 4, None if p.get("place") is None else bool(p["place"]), "Add your country, so clients know your time zone.")
    elif site == "reddit":
        k, d = p.get("karma"), p.get("days")
        add("Karma", 28, None if k is None else 1 if k >= 200 else .6 if k >= 50 else .2 if k >= 10 else 0, "Many hiring groups hide people with low karma. Leave a few honest, useful comments every day in groups about your work.")
        add("Account age", 18, None if d is None else 1 if d >= 60 else .5 if d >= 14 else 0, "The account is new. This gets better by itself. Send only two or three messages a day until then.")
        add("About text says what you do", 20, bio, "Put the text I wrote in your profile's About box.")
        add("Link to your work", 16, link, "Add your portfolio as a social link on your profile.")
        add("Active this week", 10, None if last is None else 1 if last <= 7 else .4 if last <= 30 else 0, "Answer two questions this week. Clients look at your last comments.")
        add("Posts show your work", 8, shows, "Share one finished piece on your own profile page.")
    else:
        add("Intro says what you do", 34, bio, "Change the short text under your name to the one I wrote.")
        add("Link to your work", 28, link, "Add your portfolio to the contact details on your profile.")
        add("Cover picture", 18, p.get("banner"), "Use the cover picture I made for you.")
        add("Posts show your work", 20, shows, "Share finished work where everyone can see it. Friends often know someone who needs you.")
    most = sum(i["of"] for i in items)
    score = round(100 * sum(i["got"] for i in items) / most) if most else 0
    items.sort(key=lambda i: i["got"] - i["of"])
    return {"site": site, "handle": str(p.get("handle", ""))[:80], "score": score, "items": items, "unseen": unseen, "sure": most >= 45, "date": today.isoformat(),
            "word": "Ready for clients" if score >= 80 else "Good, with gaps" if score >= 60 else "Clients may leave" if score >= 35 else "Not selling you yet"}


def join(parts, limit):
    """As many of the parts as fit, in order."""
    out = ""
    for p in parts:
        if p and len(out) + len(p) + bool(out) <= limit:
            out += (" " if out else "") + p
    return out


def short_folio(me):
    return re.sub(r"^https?://(www\.)?", "", person.folio(me)).rstrip("/")


def bio(site, me):
    ks = [trades.TRADES[k] for k in me["trades"]]
    if not ks:
        return ""
    who = ks[0]["who"][0].upper() + ks[0]["who"][1:] + (f" and {ks[1]['who']}" if len(ks) > 1 else "") + "."
    tools = [t.strip() for t in me["tools"].split(",") if t.strip()][:3]
    best = next((w["did"].strip().rstrip(".") + "." for w in me["work"] if 12 < len(w["did"]) < 90), "")
    tools = [x for x in tools if x.lower() not in best.lower()]
    use = f"I use {', '.join(tools[:-1]) + ' and ' + tools[-1] if len(tools) > 1 else tools[0]}." if tools else ""
    return join([who, best, use, "Open for new work.", f"Based in {me['country']}." if me["country"] and site != "facebook" else "", short_folio(me) if site == "reddit" else ""], SITES[site]["bio"])


def size(t):
    """How X counts: every link is 23."""
    return len(person.LINK.sub("x" * 23, t)) + len(re.findall(r"[ᄀ-ᇿ⺀-꓏가-힣\U0001F000-\U0001FFFF]", t))


def first_posts(me):
    """Posts that need no AI, because they only say what you already told Kaamyab."""
    import reply
    if not me["trades"]:
        return []
    t, folio, out = trades.TRADES[me["trades"][0]], short_folio(me), []
    rate_ = person.rate_text(me)
    out.append({"kind": "Pin this one", "text": join([f"Hi, I'm {me['name'].split()[0]}." if me["name"] else "", f"{t['offer']}.", "I'm open for new work.", f"My price is {rate_}." if rate_ else "", f"My work: {folio}" if folio else "", "Send me a message and tell me what you need."], 275)})
    for w in me["work"][:4]:
        said = reply.as_i({"say": w["did"].strip().rstrip("."), "name": w["title"]})
        out.append({"kind": "Your work", "text": join([said + ".", (f"See it here: {re.sub(r'^https?://', '', w['link'])}" if w["link"] else "")], 275), "pic": "Add a picture or a short clip of it"})
    tools = [x.strip() for x in me["tools"].split(",") if x.strip()]
    if len(tools) > 1:
        out.append({"kind": "A question", "text": f"People who do {t['name'][0].lower() + t['name'][1:]}: {tools[0]} or {tools[1]}? I use both, and I'd like to know which one you open first, and why."})
    out.append({"kind": "Your offer", "text": join([f"Do you need a {t['who']}?" if t["who"][0] not in "aeiou" else f"Do you need an {t['who']}?", f"Tell me {t['asks']}, and I'll tell you what I'd do first and what it costs.", folio], 275)})
    return [{**p, "text": p["text"], "size": size(p["text"])} for p in out if p["text"]]


CLAIM = R(r"\b(my (?:clients?|customers?|team|students?)|i(?:'ve| have) (?:worked|helped|made|built|edited|designed|seen)|(?:last|this) (?:week|month|year)|yesterday|years? of|we (?:helped|built)|studies show|research shows|statistics?|\d+ ?%)\b|#\w+")


def new_post(me, n, before=()):
    """One new post. The advice comes from tips.py and the AI only finds new words, so it cannot teach something wrong."""
    import tips
    pool = [(t, k) for i in range(6) for k in me["trades"] for t in [tips.TIPS[k][i]]]
    used = [words(b) for b in before]
    fresh = [(t, k) for t, k in pool if not any(len(words(t) & u) >= .45 * len(words(t)) for u in used)] or pool
    tip, bad = fresh[0][0], ""
    for i in range(3):
        a = brain.ask("You say one piece of advice again in your own words, for a freelancer's page. Keep the meaning exactly. Add no new facts, no reasons that are not there, no numbers, no hashtags, no emojis, no greeting and no praise. Use short, plain sentences.",
                      f"The advice: {tip}\nWrite it in one to three sentences, with a different first word and a different order." + (f"\nYour last try was wrong: {bad}." if bad else ""), brain.texts("post"), .6 + .15 * i, 200)
        text = style.tidy(re.sub(r"^\W*(?:the )?(?:advice|tip|post)\s*:\s*", "", a["post"], flags=re.I)).strip('" ')
        new = words(text) - words(tip)
        bad = ("it claims something about your past or uses a hashtag" if CLAIM.search(text) else "it adds a number" if set(re.findall(r"\d+", text)) - set(re.findall(r"\d+", tip)) else "it is too long" if size(text) > 270 else "it is too short" if len(text) < 40 else
               "it sounds like an advert" if any(rx.search(text) for rx, _ in style.STOCK) else "it left out the main point" if len(words(text) & words(tip)) < .4 * len(words(tip)) else "it adds things that are not in the advice" if len(new) > .6 * len(words(text)) else "")
        if not bad:
            return {"kind": "A tip", "text": text, "size": size(text)}
    return {"kind": "A tip", "text": tip, "size": size(tip)}


def words(t):
    return {w[:5] for w in re.findall(r"[a-z]{4,}", t.lower())}


def compose(site, text):
    import urllib.parse
    return {"x": "https://x.com/intent/post?text=" + urllib.parse.quote(text), "facebook": "https://www.facebook.com/", "reddit": "https://www.reddit.com/user/me/submit/?type=TEXT"}[site]
