"""Checks writing for things that sound fake, copied or untrue, and fixes the safe ones. Works without any AI.

Based on the guides in the skills folder. It cannot promise what an AI detector will say: those tools are often wrong both ways.
"""
import re
from pathlib import Path

import trades

R = lambda p: re.compile(p, re.I)
SKILLS = Path(__file__).resolve().parent / "skills"
SWAPS = [(R(p), b) for p, b in (
    (r"\butili[sz]e(s|d)?\b", r"use\1"), (r"\butili[sz]ing\b", "using"), (r"\bleveraging\b", "using"), (r"\bleverage(s|d)?\b", r"use\1"), (r"\bin order to\b", "to"), (r"\bdue to the fact that\b", "because"),
    (r"\bprior to\b", "before"), (r"\b(additionally|furthermore|moreover),\s*", "Also, "), (r"\bin the event that\b", "if"), (r"\bas well as\b", "and"), (r"\bcommence\b", "start"), (r"\bkindly\b", "please"),
    (r"\bdelve into\b", "look at"), (r"\bserves as\b", "is"), (r"\bI would love the opportunity to\b", "I would like to"), (r"\bI hope this (email|message|letter) finds you well[.,!]?\s*", ""))]
STOCK = [(R(p), why) for p, why in (
    (r"\b(delve|robust|seamless(ly)?|pivotal|crucial|comprehensive|cutting[- ]edge|state[- ]of[- ]the[- ]art|groundbreaking|game[- ]chang\w+|transformative|unparalleled|holistic|synergy|tapestry|testament|landscape|realm|elevate|foster(ing)?|unlock|empower\w*|world[- ]class|top[- ]notch|revolutioni[sz]\w+)\b", "Sounds like an advert or an AI. Say what it does instead"),
    (r"\b(excited|thrilled|passionate|honou?red|delighted|deeply impressed|impressed by|admire|enthusiastic)\b", "Everyone writes this. Give a real reason instead"),
    (r"\b(not (just|only|merely|simply)\b[^.\n]{3,80}\bbut|it'?s not (just|only|about)\b|more than just\b)", "A common AI sentence shape. Say the second half only"),
    (r"\b(I am writing to (express|apply|inform)|I came across your|look no further|perfect (fit|candidate|match)|proven track record|results[- ]driven|detail[- ]oriented|fast[- ]paced|hit the ground running|team player|please find (my |the )?(cv |resume )?attached|I (would|'d) (appreciate|welcome) the opportunity|move forward together|discuss how my (skills|experience|background)|resonates?|aligns? (perfectly|closely|well))\b", "Used in thousands of messages. Start with something specific"),
    (r"\b(in conclusion|to summari[sz]e|overall,|ultimately,|in today'?s\b[^.\n]{0,30}\bworld)\b", "Adds nothing. Cut it"),
    (r"\b(great question|certainly!|absolutely!|I'd be happy to help|as an AI)\b", "Sounds like a chatbot"),
    (r"\b(guarantee\w*|100 ?%|best (price|quality) )\b", "A promise you may not be able to keep"))]
PROMISE = R(r"\b(I (do |can |also )*(offer|provide)|I (have|had) \w+ years|years of experience|relocate|immediately|any ?time|free of charge|no extra cost|unlimited|deployed|in production|certified|24/7|money back)\b")
LIMITS = {"note": (0, 50), "first": (40, 150), "reply": (0, 130), "follow": (0, 90), "price": (0, 140), "job": (50, 190), "letter": (110, 300), "formal": (40, 260), "thanks": (0, 110), "proposal": (60, 230), "natural": (0, 9999)}


def guide(name):
    """The short version of one installed writing skill."""
    p = SKILLS / name / "short.md"
    return p.read_text("utf-8").strip() if p.exists() else ""


def tidy(text):
    """Fixes that never change the meaning. Links and quoted words stay as they are."""
    kept = []
    def hold(m):
        kept.append(m[0])
        return f"\x00{len(kept) - 1}\x00"
    t = str(text).replace("\r", "").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("\x00", "")
    t = re.sub(r"https?://\S+|\"[^\"\n]{1,300}\"", hold, t)
    t = re.sub(r"\*\*|__|^#+ *", "", t, flags=re.M)
    t = re.sub(r"(?<=\d) ?[–—] ?(?=\d)", "-", t)
    t = re.sub(r"\s*—\s*|\s+[–-]{1,2}\s+(?=\S)(?<!\n- )", ", ", t) if "—" in t or "–" in t else t
    for rx, b in SWAPS:
        t = rx.sub(lambda m, b=b: _case(m[0], m.expand(b)), t)
    t = re.sub(r"(^|\n|[.!?] )([a-z])", lambda m: m[1] + m[2].upper(), t)
    t = re.sub(r"[ \t]{2,}", " ", re.sub(r"!{2,}", "!", t))
    return re.sub(r"\x00(\d+)\x00", lambda m: kept[int(m[1])], re.sub(r"\n{3,}", "\n\n", t)).strip()


def _case(old, new):
    return new[:1].upper() + new[1:] if old[:1].isupper() and new else new


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text) if len(s.split()) > 2 and not s.lstrip().startswith("- ")]


def check(text, facts="", kind="natural", notes="", post=""):
    """Problems worth fixing before you send. facts is everything known to be true: your details, your notes and their post."""
    out, add = [], lambda q, why: out.append({"quote": q[:120], "why": why})
    for m in list(re.finditer(r"\[[^\]\n]{2,}\]", text))[:4]:
        add(m[0], "Fill this in")
    for rx, why in STOCK:
        for m in list(rx.finditer(text))[:2]:
            add(m[0], why)
    if facts:
        known = {n.replace(",", "") for n in re.findall(r"\d[\d,]*", facts)}
        for n in dict.fromkeys(re.findall(r"\d[\d,]*", text)):
            if n.replace(",", "").strip() not in known:
                add(n, "This number is not in your details or notes. Make sure it is true")
        for k in [k for k in trades.tools_in(text) if k not in trades.tools_in(facts)][:4]:
            add(k, "This skill is not in your details. Remove it unless it is true")
        for x in sentences(text):
            m = PROMISE.search(x)
            if m and not re.search(re.escape(m[0].split()[-1]), facts, re.I):
                add(x, "You did not say this in your notes. Keep it only if it is true")
    if kind == "reply" and post:
        for q in re.findall(r"[^.?!\n]{6,160}\?", post)[:6]:
            if re.search(r"\b(yes|yeah|haa?n|ji|sakta|sakti|i can)\b", notes, re.I) and re.match(r"\W*(hi|hello|hey)?\W*(can|could|will|would) you\b", q.strip(), re.I):
                continue
            words = {w[:5] for w in re.findall(r"[a-z]{4,}", q.lower())} - {"have", "will", "would", "could", "what", "when", "your", "does", "this", "that", "with", "also", "much", "long", "make", "need", "want", "can", "please", "build"}
            if words and 2 * sum(w not in notes.lower() for w in words) >= len(words):
                add(q.strip(), "They asked this and your notes do not answer it. Check what the message says")
    s = sentences(text)
    for x in [x for x in s if len(x.split()) > 34][:2]:
        add(" ".join(x.split()[:9]) + "...", "Very long sentence. Split it")
    starts = [x.split()[0].lower() for x in s]
    run = next((i for i in range(len(starts) - 3) if len(set(starts[i:i + 4])) == 1), None)
    if run is not None:
        add(" ".join(s[run].split()[:6]) + "...", "Four sentences in a row start with the same word. Join two of them")
    if text.count("!") > 1:
        add("!", "One exclamation mark is enough")
    if "—" in text:
        add("—", "Long dashes are a common AI sign. Use a comma or a full stop")
    lo, hi, n = *LIMITS.get(kind, (0, 9999)), len(text.split())
    if n > hi:
        add(f"{n} words", f"Long for this. Try under {hi}")
    elif n < lo and n:
        add(f"{n} words", "Very short. Add one real detail")
    return out
