#!/usr/bin/env python3
"""Builds the static portfolio from the project folders.

To add a project: duplicate a folder in progetti/, swap the images (01.jpg, 02.jpg … in order;
the first one is the cover) and edit testo.txt. Then run:  python3 build.py
(GitHub runs it automatically on every push, see .github/workflows/build.yml)
"""
import html, os, re, json
try:
    from PIL import Image
except ImportError:
    Image = None


def dims(path):
    if not Image: return ""
    try:
        with Image.open(path) as im: return f' width="{im.width}" height="{im.height}"'
    except Exception: return ""

ROOT = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.join(ROOT, "progetti")
PAGES = os.path.join(ROOT, "pagine")
MEDIA = (".jpg", ".jpeg", ".png", ".gif", ".webp", ".mp4")

SITE = {
    "name": "Giulia Vigna — Gomma Studio",
    "desc": "Giulia Vigna, graphic and motion designer based in Rome. Visual identity, editorial, motion and web design.",
    "menu": [("Info", "/info/"), ("Selected Works", "/works/"), ("Food & Beverage Project", "/food/")],
    "footer": [("Book a meeting", "https://zcal.co/gommastudio"), ("Contact", "/contact/"), ("Intro", "https://intro.giuliavigna.com/")],
    "social": [("Behance", "https://www.behance.net/Giulia_Vigna"), ("Instagram", "https://www.instagram.com/gomma__studio")],
    "email": "giu.vigna@gmail.com",
}


def read_txt(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def parse_project(folder):
    """testo.txt: 'Key: value' lines at the top, then 'Descrizione:' and free text."""
    d = {"slug": re.sub(r"^\d+_", "", os.path.basename(folder)).replace("_", "-"), "folder": os.path.basename(folder),
         "title": os.path.basename(folder), "home": False, "desc": "", "videos": [], "captions": {}}
    t = os.path.join(folder, "testo.txt")
    if os.path.exists(t):
        txt = read_txt(t)
        head, _, desc = txt.partition("Descrizione:")
        for line in head.splitlines():
            k, _, v = line.partition(":")
            k, v = k.strip().lower(), v.strip()
            if k == "titolo": d["title"] = v
            elif k == "in homepage": d["home"] = v.lower() in ("sì", "si", "yes", "y", "true", "x")
        lines = []
        for line in desc.splitlines():
            m = re.match(r"\s*Video\s*(\d+)\s*:\s*(\S+)", line)
            c = re.match(r"\s*Didascalia\s*(\d+)\s*:\s*(.*)", line)
            if m: d["videos"].append((m.group(1), m.group(2)))
            elif c: d["captions"][c.group(1)] = c.group(2)
            else: lines.append(line)
        desc = "\n".join(lines).strip()
        d["desc"] = "" if desc in ("(nessuna)", "") else desc
    d["media"] = sorted(f for f in os.listdir(folder) if f.lower().endswith(MEDIA))
    return d


def esc(s): return html.escape(s, quote=True)


def paras(text):
    out = []
    for p in re.split(r"\n\s*\n", text.strip()):
        p = esc(p).replace("\n", "<br>")
        p = re.sub(r"\((https?://[^)\s]+)\)", r'(<a href="\1" target="_blank" rel="noopener">link</a>)', p)
        p = re.sub(r"([\w.+-]+@[\w-]+\.[\w.]+)", r'<a href="mailto:\1">\1</a>', p)
        out.append("<p>" + p + "</p>")
    return "\n".join(out)


def page(title, body, depth, cls=""):
    up = "../" * depth
    nav = "".join(f'<a href="{up}{h.strip("/")}/">{esc(n)}</a>' for n, h in SITE["menu"])
    foot = "".join(f'<a href="{h if h.startswith("http") else up + h.strip("/") + "/"}"{" target=_blank rel=noopener" if h.startswith("http") else ""}>{esc(n)}</a>' for n, h in SITE["footer"])
    soc = "".join(f'<a href="{h}" target="_blank" rel="noopener">{esc(n)}</a>' for n, h in SITE["social"])
    t = esc(title + " — " + SITE["name"] if title else SITE["name"])
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{t}</title><meta name="description" content="{esc(SITE['desc'])}">
<link rel="icon" href="{up}assets/favicon.png">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{up}assets/style.css"></head>
<body class="{cls}"><header><a class="brand" href="{up or './'}">Giulia Vigna<span> — Gomma Studio</span></a><nav>{nav}</nav></header>
<main>{body}</main>
<footer><nav>{foot}</nav><nav>{soc}</nav></footer></body></html>
"""


def grid(projects, depth):
    up = "../" * depth
    cards = []
    for p in projects:
        if not p["media"]: continue
        cover = next((m for m in p["media"] if not m.endswith(".mp4")), p["media"][0])
        cards.append(f'<a class="card" href="{up}works/{p["slug"]}/"><img loading="lazy" src="{up}progetti/{p["folder"]}/{cover}" alt="{esc(p["title"])}"><span>{esc(p["title"])}</span></a>')
    return '<div class="grid">' + "".join(cards) + "</div>"


def yt(url):
    m = re.search(r"(?:v=|youtu\.be/)([\w-]{6,})", url)
    return f'<div class="video"><iframe src="https://www.youtube-nocookie.com/embed/{m.group(1)}" allowfullscreen loading="lazy" title="video"></iframe></div>' if m else ""


def write(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


def main():
    projects = [parse_project(os.path.join(PROJ, f)) for f in sorted(os.listdir(PROJ)) if os.path.isdir(os.path.join(PROJ, f))]
    home = [p for p in projects if p["home"]] or projects
    write(os.path.join(ROOT, "index.html"), page("", grid(home, 0) + '<p class="more"><a href="works/">All works →</a></p>', 0, "home"))
    write(os.path.join(ROOT, "works/index.html"), page("Selected Works", "<h1>Selected Works</h1>" + grid(projects, 1), 1))
    for i, p in enumerate(projects):
        up = "../../"
        items = []
        vids = {n: u for n, u in p["videos"]}
        for m in p["media"]:
            n = m.split(".")[0].split("_")[0]
            src = f'{up}progetti/{p["folder"]}/{m}'
            if n in vids and "anteprima" in m:
                items.append(yt(vids[n])); continue
            if m.endswith(".mp4"):
                items.append(f'<video src="{src}" autoplay muted loop playsinline></video>')
            else:
                items.append(f'<img loading="lazy" src="{src}"{dims(os.path.join(PROJ, p["folder"], m))} alt="{esc(p["title"])}">')
            if n in p["captions"]: items.append(f'<p class="cap">{esc(p["captions"][n])}</p>')
        prev_p, next_p = projects[i - 1], projects[(i + 1) % len(projects)]
        body = (f'<article class="project"><h1>{esc(p["title"])}</h1>' + (f'<div class="desc">{paras(p["desc"])}</div>' if p["desc"] else "")
                + '<div class="media">' + "".join(items) + "</div>"
                + f'<nav class="pn"><a href="{up}works/{prev_p["slug"]}/">← {esc(prev_p["title"])}</a><a href="{up}works/{next_p["slug"]}/">{esc(next_p["title"])} →</a></nav></article>')
        write(os.path.join(ROOT, "works", p["slug"], "index.html"), page(p["title"], body, 2))
    for name, title in (("info", "Info"), ("food", "Food & Beverage Project")):
        f = os.path.join(PAGES, name + ".txt")
        if os.path.exists(f):
            txt = read_txt(f)
            txt = txt.split("\n", 1)[1] if txt.startswith(title) else txt
            write(os.path.join(ROOT, name, "index.html"), page(title, f'<article class="text"><h1>{esc(title)}</h1>{paras(txt)}</article>', 1))
    write(os.path.join(ROOT, "contact", "index.html"), page("Contact", f'<article class="text"><h1>Contact</h1><p>Say hi: <a href="mailto:{SITE["email"]}">{SITE["email"]}</a></p><p><a href="https://zcal.co/gommastudio" target="_blank" rel="noopener">Book a meeting →</a></p></article>', 1))
    write(os.path.join(ROOT, "404.html"), page("Not found", '<article class="text"><h1>Page not found</h1><p><a href="/">Back to the homepage</a></p></article>', 0))
    print(f"built {len(projects)} projects")


if __name__ == "__main__":
    main()
