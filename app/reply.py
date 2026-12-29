"""Reads a client's post, then writes a reply from what it says, for any kind of work.

The AI reads and suggests words. This file decides what may stay: your work, links and prices always come word for word from your saved
details, and a sentence that claims anything else is written again or left out.
"""
import re

import brain
import market
import person
import style
import trades

R = lambda p: re.compile(p, re.I)
READ = {"type": "object", "properties": {
    "poster": {"type": "string", "enum": ["client who will pay someone to do work", "worker who wants to be hired", "seller who offers a service", "something else"]},
    "wants": {"type": "string"}, "why": {"type": "string"}, "details": {"type": "array", "items": {"type": "string"}, "maxItems": 5},
    "must_live_in": {"type": "string"}, "reply_must_include": {"type": "array", "items": {"type": "string"}, "maxItems": 5}, "unclear": {"type": "array", "items": {"type": "string"}, "maxItems": 3}},
    "required": ["poster", "wants", "why", "details", "must_live_in", "reply_must_include", "unclear"]}
WRITE = {"type": "object", "properties": {"risk": {"type": "string"}, "opening": {"type": "string"}, "project": {"type": "integer"}, "plan": {"type": "string"}, "question": {"type": "string"}}, "required": ["risk", "opening", "project", "plan", "question"]}
SHORT = {"type": "object", "properties": {"risk": {"type": "string"}, "opening": {"type": "string"}, "project": {"type": "integer"}, "question": {"type": "string"}}, "required": ["risk", "opening", "project", "question"]}
CLIENT = R(r"\[(hiring|task|request)\]|\b(hiring|to hire|need(ed)?|wanted|looking for an? [\w ./-]{0,40}(developer|designer|writer|freelancer|engineer|expert|someone))\b")
ANYWHERE = R(r"\b(worldwide|anywhere|remote|global|international|any country|not (stated|specified|mentioned)|none|no|n/?a|unknown)\b|^\W*$")
PAST = R(r"\bI('ve| have| had)\b|\bI (built|made|worked|created|delivered|developed|designed|did|led|helped|shipped|ran|know|speciali[sz]e)\b|\bmy (experience|background|past|previous|clients?|team|expertise)\b|\b(we(?!( both)? (agree|start|know|can|both)\b)|our|us)\b|\byears\b")
WEAK_OPEN = R(r"^\W*(hi|hello|hey|dear|i|i'm|i'd|i'll|we|my|this|it sounds|sounds|great|thanks|thank you|looking for)\b|\b(you are|you're|you) (looking for|seeking|searching for|hiring|in need of)\b|^\W*you (?:need|want|have)\b|\b(your|the) (post|posting|listing|job)\b|\bI (read|saw|noticed|understand)\b")
SALES = R(r"\b(high[- ]quality|top[- ]notch|expert\w*|stunning|amazing|perfect\w*|professional|ensur\w+|effortless\w*|optimal|world[- ]class|bring .{0,20} to life|take .{0,30} next level|unlock|streamline|guarantee\w*|free of charge|for free|no cost)\b")
STOP = set("the a an and or to of in on for with your you their they is are be it that this from at as by need needs want wants looking hiring who can will would should have has not but into our my me we i".split())


def words(t):
    return {w[:6] for w in re.findall(r"[a-z0-9]{3,}", t.lower())} - {s[:6] for s in STOP}


def in_post(phrase, post):
    """True when most of a phrase really comes from the post, so a made-up detail is dropped."""
    w = words(phrase)
    return bool(w) and set(re.findall(r"\d+", phrase)) <= set(re.findall(r"\d+", post)) and len(w & words(post)) >= 0.6 * len(w)


def read(x, home=""):
    """What the client says, in parts. Every part is checked against the post."""
    post = f"{x['title']}\n{x['text'][:6000]}"
    a = brain.ask("You read posts from the internet very carefully for a freelancer. Report only what the post says. If something is not in the post, leave it empty. Never guess.",
               f"<post>{post}</post>\nGive:\nposter = who wrote this. A client describes work they need done. A worker lists their own skills and asks for a job or referrals. A seller offers a service.\n"
               "wants = the finished thing they want, in one plain sentence.\nwhy = the problem behind it or the result they hope for, only if the post says it.\n"
               "details = up to 5 short exact facts from the post that matter for the work: length, size, style, tools, amounts, deadline, what already exists. Copy their words.\n"
               "must_live_in = the country or city the worker must live in, only if the post demands it.\n"
               "reply_must_include = each thing the post asks people to send or say when they reply, such as portfolio, rate or time zone.\n"
               "unclear = up to 3 decisions about the work that the post does not settle and that change how it is built.", READ)
    r = {k: (a.get(k) or [] if READ["properties"][k]["type"] == "array" else str(a.get(k) or "").strip()) for k in READ["properties"]}
    for k in ("details", "reply_must_include"):
        r[k] = [d for d in dict.fromkeys(str(d).strip(" .-") for d in r[k]) if d and in_post(d, post)]
    r["why"] = r["why"] if in_post(r["why"], post) else ""
    place = r["must_live_in"]
    r["must_live_in"] = "" if not NEAR.search(post) or ANYWHERE.search(place) or home and home.lower() in place.lower() or not in_post(place, post) else place
    r["unclear"] = [str(u).strip() for u in r["unclear"] if str(u).strip()]
    r["skip"] = ("" if CLIENT.search(x["title"]) and not market.JOB_SEEKER.search(x["title"]) else {"worker": "This person is looking for a job, not hiring", "seller": "This person is selling their own service"}.get(r["poster"].split()[0], "")) or (f"They want someone who lives in {r['must_live_in']}" if r["must_live_in"] else "")
    return r


def past_work(x, me):
    """Your real work, closest first, each with its own words and link."""
    post = x["title"] + "\n" + x["text"]
    k = trades.kind(x["title"], x["text"], me["trades"]) or (me["trades"] or ["design"])[0]
    want, near, rx = set(trades.tools_in(post)), words(post), trades.TRADES[k]["rx"]
    out = [{"say": w["did"].strip().rstrip("."), "name": w["title"], "link": w["link"].strip(), "all": w["title"] + " " + w["did"]} for w in me["work"] if w["did"].strip()]
    return k, sorted(out, key=lambda p: -(3 * bool(rx.search(p["all"])) + 2 * len(want & set(trades.tools_in(p["all"]))) + min(4, len(near & words(p["all"]))) + 2 * bool(p["link"])))


VERB = R(r"^(?:[a-z]+ed|built|made|wrote|drew|shot|led|cut|ran|did|won|sang|taught|grew|sold|kept)\b")


def as_i(p):
    """'Edited 40 videos' becomes 'I edited 40 videos'."""
    t = p["say"]
    return "I " + t[0].lower() + t[1:] if VERB.search(t) else t if re.match(r"I\b", t) else f"{p['name']}: {t[0].lower() + t[1:]}" if p["name"] else t


# Rules about style. When every try breaks only one of these, the sentence is still true and better than a gap.
SOFT = ("it tells them what they already", "its first step is only", "it only repeats", "it is too long")


def runs(t, n=5):
    w = re.findall(r"[a-z']+", t.lower())
    return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}


def copied(t, post):
    """True when the AI took a phrase from the examples it was shown."""
    return bool(runs(t) & (runs(" . ".join(EXAMPLES.values())) - runs(post) - runs("i'd start with the and send it to you so you can see")))


def answered(q, post):
    """True for 'How many clips?' when the post already gives the number."""
    m = re.search(r"\bhow (?:many|long|much)(?: \w+)?? (\w{4,})", q, re.I)
    return bool(m and re.search(r"\d[\d,.]*[ -](?:\w+[ -]){0,3}" + re.escape(m[1].lower().rstrip("s")), post.lower()))


NEAR = re.compile(r"\b(?:live|living|based|located|reside|residents?|locals?|locally|in[- ]person|on-?site|only|must be|citizens?|come to|nearby|near)\b", re.I)


def problems(k, t, post, mine):
    """Why a sentence from the AI may not be used. Empty when it is fine."""
    out = []
    if not t:
        return ["it is empty"]
    if set(re.findall(r"\d+", t)) - set(re.findall(r"\d+", post)):
        out.append("it has a number that is not in the post")
    if re.search(r"https?://|www\.|\[|\]", t):
        out.append("it has a link or brackets")
    if PAST.search(t):
        out.append("it talks about the freelancer's past or a team")
    for m in [m for rx, _ in style.STOCK for m in rx.finditer(t)] + list(SALES.finditer(t)):
        out.append(f"it uses the sales word '{m[0]}'")
    new = [s for s in trades.tools_in(t) if s not in trades.tools_in(post) and s not in mine]
    if new:
        out.append(f"it names a tool nobody mentioned: {', '.join(new)}")
    if k == "question" and re.search(r"\b(budget|price|rate|pay|paid|negotia\w+|cost|time ?zone)\b", t, re.I):
        out.append("it asks about money or time zones. Ask about the work itself")
    if k == "plan" and re.search(r"\bI(?:'d| would) (?:start|begin) (?:by |with )(?:a |an |the |your )?(?:review|understand|analy[sz]|list|discuss|confirm|look|audit|check|ask|gather|research|call|meeting|setting up|specific)\w*", t, re.I):
        out.append("its first step is only looking or talking. Start with something the client can see or try")
    if k == "opening":
        own = words(t) - words(post)
        if len(own) < 4 or len(own) < .3 * len(words(t)):
            out.append("it tells them what they already wrote. Say what follows from it: what is hard, what usually breaks, or what decides if it works")
    if copied(t, post):
        out.append("it copies words from the example")
    if k == "question" and re.search(r"\b(?:can|could|will|do) you (?:draw|edit|write|design|make|build|animate|record|translate|develop|code|create|deliver|finish)\b", t, re.I):
        out.append("it asks the client to do the freelancer's work")
    if k == "question" and answered(t, post):
        out.append("the post already answers it")
    if k == "opening":
        if WEAK_OPEN.search(t):
            out.append("it announces the message or repeats that they are hiring, and does not talk about their situation")
        title = words(post.split("\n")[0])
        if len(title) > 2 and len(words(t) - title) < 3:
            out.append("it only repeats their title")
    if k == "question" and (t.count("?") != 1 or not t.endswith("?")):
        out.append("it must be exactly one question")
    if k == "plan" and not re.search(r"\bI('d|'ll| would| will| can)\b", t):
        out.append("it must say what I would do first, starting with 'I'd'")
    if len(t.split()) > {"opening": 45, "plan": 60, "question": 28}[k]:
        out.append("it is too long")
    return out


EXAMPLES = {
    "web": """for a bakery that wants an online cake order form.
opening: Taking cake orders in Instagram messages means one missed message is one lost cake. The pickup date matters most here, because two big orders on one morning is what causes trouble.
plan: I'd start with the order form, with cake size, message and pickup date, so you can try a real order on your phone first. After that I'd add a daily limit, so Friday can't get overbooked.
question: How many cakes can you make in one day?""",
    "video": """for a travel channel that wants a 10 minute video cut from 3 hours of clips.
opening: Three hours of clips for ten minutes means the hard part is choosing, and the boat ride you mention has to land in the first 20 seconds.
plan: I'd cut the first minute before anything else and send it to you, so we agree on the pace early. Then I'd build the rest around the three towns, with your voice kept clean over the wind.
question: Do you already have music you like?""",
    "art": """for a parent who wants pictures for a bedtime story about a shy fox.
opening: A shy fox is easy to draw sad by mistake, and then small children worry about him on every page. His ears and shoulders have to carry the shyness, so his face can stay friendly.
plan: I'd draw the fox alone in three moods first, and you pick the one your child would hug. Once he is right, I'd sketch all twelve pages small on one sheet, so you see the whole story before any colour.
question: Is there a toy or a pet he should look a little like?"""}
NEARBY = {"web": "web", "ai": "web", "data": "web", "social": "web", "video": "video", "motion": "video", "voice": "video", "photo": "video", "art": "art", "design": "art", "writing": "art", "language": "art"}


def shown(kind):
    """Two examples from other kinds of work. One from the same kind would be copied."""
    return "\n".join(f"Example {n}, {EXAMPLES[e]}" for n, e in enumerate([e for e in EXAMPLES if e != NEARBY.get(kind, "web")], 1))


SYSTEM = """You write short replies to clients for a freelancer. The client is reading many replies, so yours must sound like one person who read their post and has already thought about the job.
{guide}
risk = think first: what usually goes wrong in exactly this kind of job, and what would that cost this client? Be concrete, like a person who has done it many times.
opening = one or two sentences about THEIR situation. Build it from the risk. Name the part of this job that matters most or usually goes wrong, using their own details. They know their own project, so do not describe it back to them. Say something true that they did not write: a consequence, a risk, or what decides if it works. Never say what they are looking for, never mention the post, never greet, never start with I.
project = the number of the one past project that would convince this client most.
plan = two or three sentences starting with "I'd". Say the first concrete step for this exact job, what the client gets to look at early, and how one named detail of theirs is handled. No general steps like "review the requirements".
question = one question they can answer in a few words, about a decision that changes the work. Never about money or files. Never ask what the post already answers.
Use contractions. Talk to them as "you". Never claim experience, results, prices or dates. Never use words like high-quality, professional, seamless, ensure or expert.
{examples}
Never copy words from the example."""


def think(x, r, projects, limit_x, me, k):
    post = f"{x['title']}\n{x['text'][:5000]}"
    mine = set(trades.tools_in("\n".join(p["all"] for p in projects) + "\n" + me["tools"]))
    facts = "\n".join(f"{k}: {v if isinstance(v, str) else '; '.join(v)}" for k, v in (("They want", r["wants"]), ("Why", r["why"]), ("Details", r["details"]), ("Not settled", r["unclear"])) if v)
    show = "\n".join(f"{n}. {p['name']}: {p['say']}." for n, p in enumerate(projects[:6], 1))
    ask = f"The freelancer does this work: {trades.TRADES[k]['name']}. Tools: {me['tools'] or 'not said'}.\n<post>{post}</post>\nWhat a careful reader found:\n{facts}\n\nPast projects of the freelancer, only for choosing the number:\n{show}"
    if limit_x:
        ask += "\n\nThis is a reply on X, so the opening is one sentence under 16 words and the question is under 10 words."
    system, keep, no, best = SYSTEM.replace("{guide}", style.guide("human-writing")).replace("{examples}", shown(k)), {}, "", 1
    need = ("opening", "question") if limit_x else ("opening", "plan", "question")
    spare = {}
    for go in range(4):
        a = brain.ask(system, ask + no, SHORT if limit_x else WRITE, 0.5 if go else 0.4)
        if go == 0 and isinstance(a.get("project"), int) and 1 <= a["project"] <= min(6, len(projects)):
            best = a["project"]
        bad = []
        for k in need:
            if k in keep:
                continue
            t = style.tidy(" ".join(str(a.get(k, "")).split())).replace("!", ".")
            why = problems(k, t, post, mine)
            if why:
                if all(w.startswith(SOFT) for w in why):
                    spare[k] = t
                bad.append(f"{k} \"{t[:200]}\" was refused because {', and '.join(why)}.")
            else:
                keep[k] = t
        if not bad:
            break
        no = "\n\nYour last try had mistakes. Write these parts again, in a different way:\n" + "\n".join(bad)
    return {**spare, **keep}, best - 1


def asked(r, me):
    """Answers to what they told people to include, only from your saved details."""
    out = []
    for want in r["reply_must_include"]:
        w = want.lower()
        if re.search(r"portfolio|work|example|sample|website|link|github|reel|rate|price|quote|cost|budget|charge", w):
            continue  # the reply always has them
        if re.search(r"time ?zone|location|country|where|based", w) and me["country"]:
            out.append(f"I'm in {me['country']}.")
        elif re.search(r"hours", w) and me["hours"]:
            out.append(f"I have {me['hours']} hours a week for this.")
        elif re.search(r"availab|start|when", w) and me["start"]:
            out.append("I can start right away." if re.search(r"now|right away|immediate|today", me["start"], re.I) else f"I can start {me['start'].lower()}.")
        elif not re.search(r"\b(dm|message|comment|email|contact|cv|resume)\b", w):
            out.append(f"[They ask for this, so answer it: {want}]")
    return " ".join(dict.fromkeys(out))


def price(x, me):
    b = x.get("budget", "")
    if re.search(r"year|annual|annum|month", b, re.I):
        return ""
    if re.fullmatch(r"(US)?\s?[$€£]\s?\d[\d,.]*( ?(per|a|/) ?(video|image|word|piece|clip|card|page|post)| each)?", b):
        return f"{b[0].upper() + b[1:]} works for me."
    rate = person.rate_text(me)
    return f"My price is {rate}." if rate else ""


def secret(text):
    """Some clients hide a test, such as 'start your reply with BLUE', to see who read the post."""
    m = re.search(r"\b(?:start|begin|open)\b[^.\n]{0,40}\b(?:with|by (?:saying|writing|typing))\b(?: the)?(?: words?| phrase| code)?[ :]*[\"'“‘]?([A-Za-z0-9]+(?: [A-Za-z0-9]+){0,2}?)[\"'”’]?(?=[.,!\n\"'”’]| so | in | at | to |$)", text) or \
        re.search(r"\b(?:include|mention|write|use) the (?:word|phrase|code)[ :]*[\"'“‘]?([A-Za-z0-9]+)", text, re.I)
    return m[1] if m and m[1].split()[0].lower() not in ("a", "an", "your", "the", "our", "us", "this") else ""


def plain(x, me):
    """The reply without any AI. The parts in [brackets] are for the person to fill in."""
    k, work = past_work(x, me)
    proof = "\n".join("- " + as_i(p) + (f" ({p['link']})" if p["link"] else "") for p in work[:2])
    folio = person.folio(me)
    return "\n\n".join(t for t in ("Hi,", "[Say one specific thing you noticed in their request.]", f"{trades.TRADES[k]['offer']}. The closest things I have done:\n{proof}" if proof else trades.TRADES[k]["offer"] + ".",
                                    price(x, me), f"One question: [ask {trades.TRADES[k]['asks']}]", (me["name"] or "[your name]") + (f"\nMy work: {folio}" if folio else "")) if t)


def write(x, me):
    """The whole reply. Returns {"text", "read"}; read["skip"] says why this post is not worth a reply."""
    r = read(x, me["country"])
    if r["skip"]:
        return {"text": "", "read": r}
    k, work = past_work(x, me)
    on_x, folio = x.get("source") == "X", person.folio(me)
    said, n = think(x, r, work, on_x, me, k)
    if not said:  # start fresh once before giving the form with gaps
        said, n = think(x, r, work, on_x, me, k)
    p = work[n] if n < len(work) else None
    proof = f"{as_i(p)}{': ' + p['link'] if p['link'] else '.'}" if p else trades.TRADES[k]["offer"] + "."
    if on_x:
        return {"text": fit([said.get("opening", ""), proof, said.get("question", ""), f"My work: {folio}" if folio else ""]) or short(x, me, k), "read": r}
    if "opening" not in said and "plan" not in said:
        return {"text": plain(x, me), "read": r}
    word = secret(x["text"])
    first = word if word and re.search(r"\b(start|begin|open)\b", x["text"], re.I) else ""
    parts = [first, "Hi,", said.get("opening", ""), said.get("plan", ""), proof, " ".join(t for t in (price(x, me), asked(r, me)) if t), said.get("question", ""),
             (me["name"] or "[your name]") + (f"\nMore of my work: {folio}" if folio and folio not in proof else "")]
    return {"text": "\n\n".join(t for t in parts if t), "read": r}


def size(t):
    return len(person.LINK.sub("x" * 23, t))


def fit(parts):
    """X allows 280 characters and counts every link as 23."""
    for drop in ((), (1,), (2,), (1, 2)):
        t = " ".join(p for n, p in enumerate(parts) if p and n not in drop)
        if parts[0] and size(t) <= 275:
            return t
    return ""


def short(x, me, k=""):
    k, folio = k or past_work(x, me)[0], person.folio(me)
    t = f"Hi, {trades.TRADES[k]['offer'].replace('I ', 'I ', 1)}." + (f" My work: {folio}" if folio else "")
    return t + " Can I send you a message with the details?"
