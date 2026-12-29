"""The kinds of work Kaamyab knows. Add a trade here and the search, the replies, the ratings and the posts all follow."""
import re

R = lambda p: re.compile(p, re.I)


def _t(name, who, work, offer, tools, asks, search, subs, color):
    return {"name": name, "who": who, "rx": R(r"\b(?:" + work + r")\b"), "offer": offer, "tools": tools.split(", "), "asks": asks, "search": search, "subs": subs, "color": color}


TRADES = {
    "video": _t("Video editing", "video editor", r"video ?(?:edit\w*|cutter|producer)|(?:edit\w*|cut) (?:\w+ ){0,3}(?:videos?|reels?|shorts|vlogs?|footage|podcasts?)|(?:reels?|shorts|tiktok|youtube|podcast|film|vlog|gameplay|long[- ]form|short[- ]form) (?:video )?editors?|post[- ]production|colou?r grad\w+|videographer|editors? for (?:my |our |an? |the )?(?:\w+ ){0,2}(?:channel|videos?|vlogs?|podcast|stream|shorts|reels?)",
                "I edit videos", "Premiere Pro, After Effects, DaVinci Resolve, Final Cut Pro, CapCut, Audition, Photoshop", "how long the finished video should be, and where people will watch it", ["video editor", "youtube editor"], ["VideoEditingJobs", "VideoEditors_forhire", "forhire", "CreatorServices"], "#d9432f"),
    "motion": _t("Animation and motion graphics", "animator", r"animat(?:or|ors|ion|ions|ed|e)|motion (?:graphics?|design\w*)|explainer videos?|lottie|storyboard\w*|vfx|after effects|visual effects|2d rig\w*|live2d",
                 "I make animation and motion graphics", "After Effects, Blender, Cinema 4D, Toon Boom, Moho, Illustrator, Spine, Unreal Engine", "how many seconds you need, and whether the script and voice are ready", ["motion designer", "animator"], ["animationcareer", "MotionDesign", "forhire", "HungryArtists"], "#7a3ff2"),
    "design": _t("Graphic design", "graphic designer", r"graphic design\w*|logos?|brand(?:ing| identity)|flyers?|posters?|banners?|thumbnails?|brochures?|packaging|presentation design\w*|pitch deck|slide ?decks?|infographics?|social media (?:graphics|designs?)|book covers?|figma|ui ?/? ?ux|(?:ui|ux) design\w*|visual design\w*|creative designer|(?:menu|label|sticker|card|sign|cover|poster|shirt|t-shirt|merch) design\w*|design(?:er)? (?:for )?(?:an? |my |our |the )?(?:\w+ )?(?:t-?shirts?|menus?|labels?|cards?|signs?|stickers?|invitations?)|designers? for",
                 "I do graphic design", "Photoshop, Illustrator, InDesign, Figma, Canva, Affinity, Procreate", "where it will be used, and which files you need at the end", ["graphic designer", "logo designer"], ["DesignJobs", "forhire", "slavelabour", "CreatorServices"], "#e0527d"),
    "art": _t("Illustration and 3D art", "illustrator", r"illustrat\w*|concept art\w*|character (?:art\w*|design\w*|sheet)|comic\w*|3d (?:art\w*|model\w*|render\w*|sculpt\w*)|digital art\w*|(?:art|artist) (?:commissions?|needed|wanted)|commission(?:ing)? an? (?:artist|piece)|pixel art\w*|tattoo design|(?<!voice )(?<!voice over )(?<!make-up )(?<!make up )(?<!makeup )(?<!nail )(?<!effects )(?<!motion )(?<!recording )(?<!hip hop )artists?(?! management)|(?:draw|paint|sketch)(?:ing)?|portraits?|commissioning?|figurines?",
              "I draw and make digital art", "Procreate, Photoshop, Clip Studio Paint, Blender, Maya, ZBrush, Substance Painter", "the size you need, and whether you have a picture of the style you like", ["illustrator", "3d artist"], ["HungryArtists", "artcommissions", "starvingartists", "forhire"], "#d17a12"),
    "photo": _t("Photo editing and photography", "photo editor", r"photo ?(?:edit\w*|retouch\w*|restor\w*|manipulat\w*)|retouch\w*|photograph(?:er|ers|y)|lightroom|background removal|product photos?|photoshop(?: \w+)?|(?:restore|fix|repair|colou?ri[sz]e|edit) (?:\w+ ){0,3}(?:photos?|pictures?)|remove (?:\w+ ){0,4}(?:background|photo|picture)",
                "I edit and retouch photos", "Lightroom, Photoshop, Capture One, Affinity Photo, Canva", "how many photos there are, and an example of the look you want", ["photo editor", "photographer"], ["PhotoshopRequest", "forhire", "slavelabour", "photography"], "#157f83"),
    "voice": _t("Voice and audio", "voice artist", r"voice ?-?(?:over|overs|actor|actors|acting|artist|artists|talent|recorder)|narrat(?:or|ors|ion|ing)|audiobooks?|dubbing|(?:podcast|audio|sound) (?:edit\w*|engineer\w*|design\w*|mix\w*|clean\w*)|mixing and mastering|music producer|composer|jingle",
                "I record and edit audio", "Audacity, Adobe Audition, Pro Tools, Logic Pro, Reaper, FL Studio, iZotope RX", "how many words or minutes it is, and the tone you want", ["voice over", "audio editor"], ["VoiceWork", "RecordThis", "forhire", "podcasting"], "#2a5bd7"),
    "writing": _t("Writing and editing", "writer", r"(?:copy|ghost|script|blog|content|article|technical|creative|ux|seo) ?writ(?:er|ers|ing)|writers?|copywrit\w*|proofread\w*|copy ?edit\w*|blog posts?|articles?|product descriptions?|newsletters?|(?:website|web|page) (?:content|copy|text)|scripts? for (?:youtube|videos?)|editors? for (?:my |our |an? |the )?(?:\w+ )?(?:novel|book|memoir|story|thesis|manuscript|essay|blog)|manuscripts?|resumes?|cover letters?",
                  "I write and edit", "Google Docs, Word, Notion, WordPress, Grammarly, Hemingway, Ahrefs", "who will read it, and how long it should be", ["content writer", "copywriter"], ["HireaWriter", "forhire", "slavelabour", "freelanceWriters"], "#a8741a"),
    "social": _t("Social media and marketing", "social media manager", r"social media(?: \w+)?|community manag\w*|content (?:creator|strateg\w*|calendar|manager)|instagram (?:manager|growth|marketing)|tiktok (?:manager|marketing)|(?:facebook|google|meta|tiktok) ads|digital market\w*|email market\w*|influencer|seo|marketing (?:help|assistant|manager|specialist|person|expert|strateg\w*)|marketer|ugc",
                 "I manage social media and marketing", "Meta Business Suite, Canva, Buffer, Google Ads, Google Analytics, Mailchimp, CapCut, Later", "which accounts you use now, and what you want more of: views, messages or sales", ["social media manager", "digital marketing"], ["forhire", "SocialMediaMarketing", "CreatorServices", "slavelabour"], "#c2386f"),
    "web": _t("Websites and apps", "web developer", r"web ?sites?|web ?pages?|landing pages?|wordpress|shopify|woo ?commerce|e-?commerce|online (?:store|shop)|web ?(?:design\w*|develop\w*|app\w*)|front-?end|back-?end|full[- ]?stack|mobile apps?|(?:build|make|develop|need) an app|react(?: native)?|flutter|next\.?js|node\.?js|laravel|php|python|javascript|software (?:develop\w*|engineer)|developers?|programmers?|webflow|wix|squarespace",
              "I build websites and apps", "React, Next.js, Node.js, Python, WordPress, Shopify, Flutter, Webflow, Figma, TypeScript, PHP", "what the first version must do, and what can wait", ["web developer", "shopify"], ["WebDeveloperJobs", "forhire", "jobbit", "hiring"], "#1a62c7"),
    "ai": _t("AI and automation", "automation developer", r"ai (?:agents?|automation\w*|chat ?bots?|developer|engineer|specialist|expert|tools?|integration\w*|video\w*|image\w*)|chat ?bots?|automat\w+|n8n|zapier|make\.com|scrap(?:er|ing|e)|llms?|gpt|prompt engineer\w*|voice agent|google (?:apps )?scripts?|machine learning",
             "I build automations and AI tools", "Python, OpenAI, Claude, n8n, Make.com, Zapier, LangChain, Google Sheets, Airtable", "which steps you do by hand now, and which apps they happen in", ["ai automation", "chatbot"], ["forhire", "WebDeveloperJobs", "n8n", "automation"], "#0b7d5a"),
    "data": _t("Data, research and office help", "virtual assistant", r"virtual assistant|data (?:entry|collection|cleaning|cleanup|extraction|analy\w*)|excel|spreadsheets?|google sheets|typing|type (?:up |out )?\d+|typist|(?:find|collect|copy|enter|list) (?:\w+ ){0,3}(?:data|emails?|addresses|contacts|leads|names|phone numbers)|(?:web|online|internet|market|product) research\w*|research(?:er| assistant| task)|transcri\w*|admin(?:istrative)? (?:assistant|help|support)|pdf (?:in)?to (?:word|excel)|lead lists?|bookkeep\w*",
               "I do data, research and office work", "Excel, Google Sheets, Word, Notion, Airtable, QuickBooks, Power BI, Trello", "how many rows or pages there are, and the format you want back", ["virtual assistant", "data entry"], ["VirtualAssistants", "forhire", "slavelabour", "DoneDirtCheap"], "#3f6a1f"),
    "language": _t("Translation and teaching", "translator", r"translat\w*|locali[sz]\w*|subtitl\w*|interpret(?:er|ers|ing)|tutor\w*|(?:language|spanish|french|german|arabic|urdu|hindi|chinese|japanese|korean|italian) (?:teacher|lessons?|coach)|(?:english|math|science|music|guitar|piano) (?:teacher|lessons?|coach)|conversation partner",
                   "I translate and teach", "Word, Google Docs, Subtitle Edit, Aegisub, memoQ, Trados, Zoom", "which languages or level you need, and how much text or how many hours there are", ["translator", "tutor"], ["TranslationStudies", "forhire", "tutor", "slavelabour"], "#c0631a"),
}
TOOLS = {}
for _k, _v in TRADES.items():
    for _n in _v["tools"]:
        TOOLS.setdefault(_n, R(r"(?<![\w.])" + re.escape(_n).replace(r"\ ", r"[ -]?") + r"(?![\w])"))
TOOLS["Premiere Pro"], TOOLS["After Effects"], TOOLS["DaVinci Resolve"] = R(r"\bpremi?ere?(?: pro)?\b"), R(r"\bafter ?effects\b"), R(r"\bda ?vinci\b")
# "Illustrator" is also a job, so the program counts only beside another program or with its maker's name.
_N = r"(?:photoshop|indesign|figma|canva|procreate|premiere(?: pro)?|after effects|affinity\w*|lightroom|corel\w*|blender|xd|acrobat)"
TOOLS["Illustrator"] = R(r"\badobe illustrator\b|\b" + _N + r"\s*(?:,|/|&|\||\+|and)\s*(?:and )?(?:adobe )?illustrator\b|\billustrator\s*(?:,|/|&|\||\+|and)\s*(?:and )?(?:adobe )?" + _N + r"\b|\b(?:in|using|with) illustrator\b|\bfonts? .{0,20}illustrator file|\billustrator files?\b")
TOOLS["Word"], TOOLS["Spine"], TOOLS["Later"], TOOLS["Buffer"] = R(r"\b(?:ms|microsoft) word\b|\bword (?:doc|file)"), R(r"\bspine (?:2d|pro|anim)"), R(r"\blater\.com\b"), R(r"\bbuffer\.com\b")
TOOLS["OpenAI"], TOOLS["Claude"], TOOLS["Maya"], TOOLS["React"] = R(r"\bopen ?ai\b|\bchat ?gpt\b"), R(r"\bclaude\b"), R(r"\b(?:autodesk )?maya\b"), R(r"\breact(?:\.?js)?\b(?! (?:to|quick|fast|well))")


def tools_in(text):
    return [k for k, rx in TOOLS.items() if rx.search(text or "")]


def kind(title, text, mine):
    """Which of your trades a request is for. The title decides. The text counts only when it says plainly what is needed."""
    hit = [(m.start(), k) for k in mine if k in TRADES and (m := TRADES[k]["rx"].search(title))]
    if hit:
        return min(hit)[1]
    others = any(v["rx"].search(title) for k, v in TRADES.items() if k not in mine)
    return "" if others else next((k for k in mine if k in TRADES and TRADES[k]["rx"].search(text[:350])), "")


def public():
    return [{"id": k, "name": v["name"], "who": v["who"], "tools": v["tools"], "color": v["color"]} for k, v in TRADES.items()]
