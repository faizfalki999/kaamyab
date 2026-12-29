"""Learns who you are from your CV and your answers. A fact is kept only when it is really in the text you gave."""
import base64
import io
import re
import zipfile

import brain
import trades

R = lambda p: re.compile(p, re.I)
EMPTY = {"name": "", "about": "", "trades": [], "tools": "", "country": "", "languages": "English", "email": "", "phone": "", "links": "", "rate": "", "currency": "US$", "per": "hour", "hours": "", "start": "", "handles": {},
         "work": [], "jobs": [], "education": "", "goal": "", "done": False}
WORK = {"type": "object", "properties": {
    "name": {"type": "string"}, "about": {"type": "string"}, "country": {"type": "string"}, "languages": {"type": "array", "items": {"type": "string"}, "maxItems": 6}, "tools": {"type": "array", "items": {"type": "string"}, "maxItems": 20},
    "work": {"type": "array", "maxItems": 8, "items": {"type": "object", "properties": {"title": {"type": "string"}, "did": {"type": "string"}, "link": {"type": "string"}}, "required": ["title", "did", "link"]}},
    "jobs": {"type": "array", "maxItems": 6, "items": {"type": "object", "properties": {"title": {"type": "string"}, "org": {"type": "string"}, "dates": {"type": "string"}, "did": {"type": "string"}}, "required": ["title", "org", "dates", "did"]}},
    "education": {"type": "string"}}, "required": ["name", "about", "country", "languages", "tools", "work", "jobs", "education"]}
LINK = R(r"(?:https?://)?(?:www\.)?[a-z0-9][\w-]*(?:\.[\w-]+)*\.(?:com|net|org|io|app|dev|me|co|ai|tv|art|design|studio|pk|in|uk|de|fr|be)\b(?:/[\w./?=&%#@+-]*)?")
COUNTRIES = "Pakistan, India, Bangladesh, Sri Lanka, Nepal, Philippines, Indonesia, Malaysia, Vietnam, Thailand, Nigeria, Kenya, Ghana, South Africa, Egypt, Morocco, Algeria, Tunisia, Ethiopia, Uganda, Turkey, United Arab Emirates, Saudi Arabia, Qatar, Jordan, Lebanon, United States, Canada, Mexico, Brazil, Argentina, Colombia, Chile, Peru, United Kingdom, Ireland, France, Germany, Spain, Portugal, Italy, Netherlands, Belgium, Poland, Romania, Ukraine, Greece, Serbia, Sweden, Norway, Denmark, Finland, Australia, New Zealand, Japan, South Korea, China, Singapore".split(", ")


def text_of(name, data64):
    """The words in a CV file: PDF, Word or plain text."""
    raw, kind = base64.b64decode(data64), name.lower().rsplit(".", 1)[-1]
    try:
        if raw[:5] == b"%PDF-":
            from pypdf import PdfReader
            text = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(raw)).pages[:12])
        elif raw[:2] == b"PK" and kind == "docx":
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                if z.getinfo("word/document.xml").file_size > 20_000_000:
                    raise ValueError("too big")
                x = z.read("word/document.xml").decode("utf-8", "replace")
            text = re.sub(r"<[^>]+>", "", re.sub(r"</w:p>|<w:br[^>]*>|</w:tr>", "\n", re.sub(r"<w:tab[^>]*/>", " ", x)))
            text = text.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&apos;", "'")
        elif kind in ("txt", "md"):
            text = raw.decode("utf-8", "replace")
        else:
            raise RuntimeError("I can read PDF, Word (.docx) and text files. Save your CV as one of these, or paste the text.")
    except RuntimeError:
        raise
    except Exception:
        raise RuntimeError("I could not open that file. Try another copy, or paste the text of your CV.") from None
    text = re.sub(r"\n{3,}", "\n\n", re.sub(r"[ \t]+", " ", text)).strip()
    if len(text) < 60:
        raise RuntimeError("That file has no text I can read. It may be a picture. Paste the words of your CV instead.")
    return text[:20000]


def quick(text):
    """What can be seen without any AI, so the talk can start at once."""
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    email = re.search(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", text)
    phone = re.search(r"(?<!\d)\+?\d[\d ()-]{8,16}\d(?!\d)", text)
    name = next((l for l in lines[:6] if re.fullmatch(r"[^\W\d_][^\d@:/|]{2,44}", l) and 2 <= len(l.split()) <= 5 and not R(r"\b(resume|curriculum|vitae|profile|summary|contact|editor|designer|developer|artist|manager|writer)\b").search(l)), "")
    links = [m for m in dict.fromkeys(m.rstrip("./") for m in LINK.findall(re.sub(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", " ", text)))]
    top_lines = " ".join(lines[:4])
    found = sorted(((8 * bool(v["rx"].search(top_lines)) + len(v["rx"].findall(text)) + 2 * len([t for t in v["tools"] if trades.TOOLS[t].search(text)]), k) for k, v in trades.TRADES.items()), reverse=True)
    top = found[0][0]
    return {"name": name.title() if name.isupper() else name, "email": email[0] if email else "", "phone": phone[0].strip() if phone else "", "links": "\n".join(links[:8]), "tools": ", ".join(trades.tools_in(text)),
            "trades": [k for n, k in found[:3] if n >= 3 and n >= top * .5], "work": pieces(lines[1:]), "languages": next((re.sub(r"\s*\([^)]*\)", "", m[1]).strip(" .") for l in lines if (m := re.match(r"languages?\s*[:\-]\s*(.{3,90})$", l, re.I))), ""),
            "country": next((c for c in COUNTRIES if re.search(r"\b" + c + r"\b", text)), "")}


DID = R(r"^(?:[A-Z][a-z]+ed|Built|Made|Wrote|Drew|Shot|Led|Cut|Ran|Grew|Sold|Taught)\b")


def pieces(lines):
    """Finished work that can be seen without AI: 'Name: Edited ...', or a line that starts with such a word under a short title."""
    out, title = [], ""
    for l in lines:
        t = l.lstrip("•-*· ").strip()
        a, sep, b = t.partition(": ")
        if sep and len(a) < 70 and DID.search(b):
            said, name = b, a
        elif DID.search(t) and title:
            said, name = t, title
        else:
            title = t if 3 < len(t) < 70 and not t.endswith(".") and not re.search(r"@|^(?:projects?|experience|work|skills?|education|summary|profile|languages?|contact)\b", t, re.I) else ""
            continue
        link = next(iter(LINK.findall(said)), "").rstrip("./")
        out.append({"title": name, "did": re.sub(r"\s{2,}", " ", said.replace(link, "") if link else said).strip(" ."), "link": link})
    return out[:6]


def true_to(value, text):
    """A line stays only when most of its words, and every number, are in the CV."""
    w = {x[:6] for x in re.findall(r"[^\W_]{3,}", value.lower())}
    have = {x[:6] for x in re.findall(r"[^\W_]{3,}", text.lower())}
    return bool(w) and set(re.findall(r"\d+", value)) <= set(re.findall(r"\d+", text)) and len(w & have) >= .7 * len(w)


def careful(text):
    """The full reading, by the AI, checked word by word against the CV."""
    a = brain.ask("You read a CV and copy facts out of it. Never add, guess or improve anything. Leave a field empty when the CV does not say it.",
                  f"<post>{text[:14000]}</post>\nGive:\nname\nabout = one or two sentences from the CV that say what the person does. No praise words.\ncountry\nlanguages = spoken languages only\ntools = programs and tools they use\n"
                  "work = finished projects or pieces for clients. title = its name, did = one sentence that starts with a past verb such as Edited, Designed or Built, link = its web address if the CV has one.\n"
                  "jobs = places they worked, with title, org, dates and one sentence on what they did\neducation = the highest one, on one line", WORK, 0.1, 2200)
    ok = lambda v: str(v or "").strip() if true_to(str(v or ""), text) else ""
    links = {l.rstrip("./").lower() for l in LINK.findall(text)}
    link = lambda v: str(v).strip() if str(v).strip().rstrip("./").lower() in links else ""
    work = [{"title": ok(i.get("title"))[:100], "did": ok(i.get("did"))[:400], "link": link(i.get("link", ""))} for i in a.get("work", [])]
    jobs = [{k: ok(i.get(k))[:300] for k in ("title", "org", "dates", "did")} for i in a.get("jobs", [])]
    return {"name": ok(a.get("name"))[:60], "about": ok(a.get("about"))[:500], "country": next((c for c in COUNTRIES if c.lower() == str(a.get("country", "")).strip().lower()), ""), "languages": ", ".join(l for l in map(ok, a.get("languages", [])) if l), "tools": ", ".join(t for t in map(ok, a.get("tools", [])) if t),
            "work": [w for w in work if w["title"] and w["did"]], "jobs": [j for j in jobs if j["title"]], "education": ok(a.get("education"))[:200]}


def clean(d):
    """Only known fields, in the right shape and size."""
    out = {k: (str(d.get(k, v))[:3000] if isinstance(v, str) else v) for k, v in EMPTY.items()}
    out["trades"] = [k for k in d.get("trades", []) if k in trades.TRADES][:4]
    out["work"] = [{k: str(i.get(k, ""))[:500] for k in ("title", "did", "link")} for i in d.get("work", [])[:12] if isinstance(i, dict)]
    out["jobs"] = [{k: str(i.get(k, ""))[:400] for k in ("title", "org", "dates", "did")} for i in d.get("jobs", [])[:10] if isinstance(i, dict)]
    h = d.get("handles") if isinstance(d.get("handles"), dict) else {}
    out["handles"] = {k: re.sub(r"[^\w./:-]", "", str(h.get(k, "")))[:120] for k in ("x", "reddit", "facebook", "linkedin", "instagram", "behance", "youtube") if h.get(k)}
    out["done"] = bool(d.get("done"))
    return out


def rate_text(me):
    return f"{me['currency']}{'' if me['currency'][-1:] in '$€£' else ' '}{me['rate']} {'an' if me['per'] == 'hour' else 'a'} {me['per']}" if str(me.get("rate", "")).strip() else ""


def folio(me):
    social = R(r"linkedin|facebook|instagram|x\.com|twitter|reddit|github")
    rows = [l.strip() for l in me["links"].splitlines() if l.strip()]
    return next((l for l in rows if not social.search(l)), rows[0] if rows else "")
