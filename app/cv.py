"""CV maker: picks your real skills and projects that fit a job, and lays them out so hiring software can read them.

It never adds a skill you did not list, and never hides text. Missing keywords are shown to you, not put in the CV.
"""
import html
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import trades

EMPTY = {"name": "", "headline": "", "location": "", "phone": "", "email": "", "links": "", "summary": "",
         "skills": "", "work": [], "projects": [], "education": []}
ITEM = {"title": "", "org": "", "dates": "", "stack": "", "link": "", "bullets": ""}
DESIGNS = {
    "classic": ("Classic", "Centred name and serif text, like the well-known university career-office format."),
    "tech": ("Tech", "Compact and dense, like the one-page format popular with software engineers."),
    "modern": ("Modern", "Clean sans-serif text with a little colour. Good for most jobs."),
}

def clean(master):
    """Keep only known fields, as text."""
    out = {k: str(master.get(k, ""))[:4000] for k, v in EMPTY.items() if isinstance(v, str)}
    for k in ("work", "projects", "education"):
        out[k] = [{f: str(i.get(f, ""))[:3000] for f in ITEM} for i in (master.get(k) or [])[:30] if isinstance(i, dict)]
    return out


def found(text):
    return trades.tools_in(text)


def item_text(i):
    return "\n".join([i["title"], i["org"], i["stack"], i["bullets"]])


def all_text(m):
    return "\n".join([m["headline"], m["summary"], m["skills"]] + [item_text(i) for k in ("work", "projects", "education") for i in m[k]])


def tailor(master, job_text, picks=None, limit=4):
    """Return the CV for one job: best-fitting projects first, matching skills first in each group. Work history keeps its order."""
    m, want = clean(master), set(found(job_text))
    rank = sorted(range(len(m["projects"])), key=lambda n: (-len(want & set(found(item_text(m["projects"][n])))), n))
    chosen = [n for n in rank if n in picks] if picks is not None else rank[:limit]
    lines = []
    for line in m["skills"].splitlines():
        group, sep, rest = line.partition(":")
        if not sep:
            group, rest = "", line
        parts = [s.strip() for s in re.split(r",(?![^()]*\))", rest) if s.strip()]
        parts.sort(key=lambda s: 0 if want & set(found(s)) else 1)
        if parts:
            lines.append((group.strip(), parts))
    return {**m, "projects": [m["projects"][n] for n in chosen], "skills": lines}, chosen


def check(master, cv, job_text):
    """What a keyword search would find. 'left_out' is true of you but not in this CV. 'not_yours' must stay out unless true."""
    shown = all_text({**cv, "skills": "\n".join(", ".join(p) for _, p in cv["skills"])})
    want, inside, mine = found(job_text), set(found(shown)), set(found(all_text(clean(master))))
    problems = []
    for f, label in (("name", "your name"), ("email", "an email address"), ("phone", "a phone number"), ("location", "your city"), ("summary", "a short summary"), ("skills", "skills")):
        if not cv[f]:
            problems.append(f"Add {label}.")
    if cv["email"] and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[a-zA-Z]{2,}", cv["email"].strip()):
        problems.append("The email address looks wrong.")
    if not cv["education"]:
        problems.append("Add your education.")
    if re.search(r"\[[^\]\n]{2,}\]", shown + cv["name"] + cv["links"]):
        problems.append("Some text is still in [square brackets]. Replace it.")
    return {"in_cv": [k for k in want if k in inside], "left_out": [k for k in want if k in mine and k not in inside],
            "not_yours": [k for k in want if k not in mine], "problems": problems}


CSS = """
@page{size:A4;margin:0}*{box-sizing:border-box}html{background:#fff}body{margin:0;color:#111;font:10.3pt/1.36 Calibri,Arial,sans-serif;-webkit-print-color-adjust:exact}
.page{width:210mm;padding:14mm 16mm}h1,h2,h3,p,ul{margin:0}h1{font-size:20pt;line-height:1.15}h2{font-size:11.5pt;margin:9pt 0 4pt;padding-bottom:1.5pt;border-bottom:.8pt solid #333;break-after:avoid}
h3{font-size:10.6pt;break-after:avoid}.head{margin-bottom:2pt}.sub{color:#222}.item{margin-bottom:6pt;break-inside:avoid}.item p,.item li{orphans:2;widows:2}.row{display:flex;justify-content:space-between;gap:12pt}.row span{white-space:nowrap}
ul{padding-left:13pt}li{margin:1pt 0}a{color:inherit;text-decoration:none}
.classic{font-family:Georgia,"Times New Roman",serif;font-size:9.8pt}.classic .head{text-align:center}.classic h2{text-transform:none}
.tech{font-size:9.8pt;line-height:1.28}.tech .page{padding:11mm 14mm}.tech h2{margin:7pt 0 3pt}.tech .item{margin-bottom:4.5pt}.tech .head{text-align:center}
.modern h1,.modern h2{color:#0b5b4b}.modern h2{border-color:#0b5b4b}
.letter{font-size:11pt;line-height:1.5}.letter p{margin:0 0 9pt}.letter .head p{margin:0}.letter .head{margin-bottom:16pt}
@media screen{html{background:#ddd}.page{background:#fff;margin:12px auto;min-height:297mm;box-shadow:0 1px 6px #0003}}
@media print{.page{padding-top:0;padding-bottom:0}@page{margin:13mm 0}}
"""
E = lambda s: html.escape(str(s))


def linkify(s):
    def one(m):
        u = m[0]
        return f'<a href="{E(u if u.startswith("http") else "https://" + u)}">{E(u)}</a>'
    out, last = "", 0
    for m in re.finditer(r"(?<![@\w.])(https?://)?[a-z0-9-]+(\.[a-z0-9-]+)*\.(com|app|io|dev|org|net|pk|ai|me|co|tv|art|design|studio|in|uk|de|fr)\b(/[\w./#?=&%-]*)?", s, re.I):
        out += E(s[last:m.start()]) + one(m)
        last = m.end()
    return out + E(s[last:])


def head(m):
    contact = " | ".join(x.strip() for x in (m["location"], m["phone"], m["email"]) if x.strip())
    return (f'<div class="head"><h1>{E(m["name"])}</h1>' + (f'<p><b>{E(m["headline"])}</b></p>' if m["headline"] else "")
            + f'<p class="sub">{E(contact)}</p><p class="sub">{linkify(" | ".join(l.strip() for l in re.split(r"[\n|]", m["links"]) if l.strip()))}</p></div>')


def document(title, design, body):
    return f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{E(title)}</title><style>{CSS}</style></head><body class="{design if design in DESIGNS else "modern"}"><div class="page">{body}</div></body></html>'


def items(rows):
    out = ""
    for i in rows:
        name = E(i["title"]) + (f', {E(i["org"])}' if i["org"] else "")
        out += f'<div class="item"><div class="row"><h3>{name}</h3>' + (f'<span>{E(i["dates"])}</span>' if i["dates"] else "") + "</div>"
        if i["stack"]:
            out += f'<p class="sub">{E(i["stack"])}</p>'
        if i["link"]:
            out += f'<p class="sub">{linkify(i["link"])}</p>'
        b = [x.strip(" •-\t") for x in i["bullets"].splitlines() if x.strip(" •-\t")]
        out += ("<ul>" + "".join(f"<li>{linkify(x)}</li>" for x in b) + "</ul>" if b else "") + "</div>"
    return out


def render(cv, design="modern", projects_first=True):
    """One column, normal headings and real text, in the order a person reads it."""
    s = head(cv)
    if cv["summary"]:
        s += f'<h2>Summary</h2><p>{linkify(cv["summary"])}</p>'
    if cv["skills"]:
        s += "<h2>Skills</h2>" + "".join(f'<p>{f"<b>{E(g)}:</b> " if g else ""}{E(", ".join(p))}</p>' for g, p in cv["skills"])
    blocks = [("Projects", cv["projects"]), ("Work Experience", cv["work"])]
    for title, rows in (blocks if projects_first else blocks[::-1]) + [("Education", cv["education"])]:
        if rows:
            s += f"<h2>{title}</h2>" + items(rows)
    return document(f'{cv["name"]} CV', design, s)


def render_letter(master, text, design="modern"):
    m = clean(master)
    paras = "".join(f"<p>{linkify(p).replace(chr(10), '<br>')}</p>" for p in re.split(r"\n\s*\n", text.strip()) if p.strip())
    return document(f'{m["name"]} Cover Letter', design, f'<div class="letter">{head(m)}{paras}</div>')


def browser():
    """Edge comes with Windows. Chrome works the same way."""
    roots = [os.environ.get(k, "") for k in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA")]
    for tail in (r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe"):
        for r in roots:
            if r and (Path(r) / tail).exists():
                return str(Path(r) / tail)
    return next((p for p in map(shutil.which, ("msedge", "google-chrome", "chromium", "chrome")) if p), None)


def to_pdf(page, target):
    """Print a page to PDF with real, selectable text. Returns the number of pages."""
    exe = browser()
    if not exe:
        raise RuntimeError("Microsoft Edge or Chrome is needed to make the PDF.")
    target.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        src, out = Path(d) / "cv.html", Path(d) / "out.pdf"
        src.write_text(page, "utf-8")
        subprocess.run([exe, "--headless=new", "--disable-gpu", "--no-first-run", "--no-pdf-header-footer", f"--user-data-dir={Path(d) / 'p'}",
                        f"--print-to-pdf={out}", src.as_uri()], timeout=60, capture_output=True, check=False)
        if not out.exists():
            raise RuntimeError("The PDF could not be made. Close the old PDF if it is open and try again.")
        data = out.read_bytes()
    try:
        target.write_bytes(data)
    except FileNotFoundError:
        raise RuntimeError("The app's folder path is too long. Move the app to a shorter folder, such as Documents.") from None
    except PermissionError:
        raise RuntimeError("The old PDF is open. Close it and try again.") from None
    return len(re.findall(rb"/Type\s*/Page(?!s)", data))


def file_name(name, *parts):
    """Short, because Windows refuses very long paths."""
    n = name.split()
    parts = [" ".join(n[:1] + n[-1:]) if len(n) > 2 else name, *parts]
    return "_".join(filter(None, (re.sub(r"[^A-Za-z0-9]+", "_", p).strip("_")[:24] for p in parts))) + ".pdf"


def from_person(me):
    """Your saved details in the shape the pages above need."""
    row = lambda **k: {**ITEM, **k}
    return clean({"name": me["name"], "headline": " and ".join(trades.TRADES[k]["name"] for k in me["trades"][:2]), "location": me["country"], "phone": me["phone"], "email": me["email"], "links": me["links"], "summary": me["about"],
                  "skills": "\n".join(t for t in (("Tools: " + me["tools"]) if me["tools"] else "", ("Languages: " + me["languages"]) if me["languages"] else "") if t),
                  "projects": [row(title=w["title"], link=w["link"], bullets=w["did"]) for w in me["work"]], "work": [row(title=j["title"], org=j["org"], dates=j["dates"], bullets=j["did"]) for j in me["jobs"]],
                  "education": [row(title=me["education"])] if me["education"] else []})
