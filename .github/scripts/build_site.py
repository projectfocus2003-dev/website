#!/usr/bin/env python3
"""Baut die Website für GitHub Pages.

Die Seite lädt ihre Inhalte im Browser per JavaScript aus content/*.json.
Suchmaschinen und KI-Tools (z. B. ChatGPT) führen oft kein JavaScript aus und
sähen dann eine fast leere Seite. Dieses Skript schreibt deshalb dieselben
Inhalte vorab fest in das HTML (index.html, impressum.html, datenschutz.html)
und ergänzt Beschreibung, Vorschau-Tags, robots.txt und sitemap.xml.

Die Originaldateien im Repository bleiben unverändert; das Ergebnis landet in
einem eigenen Ordner (Standard: _site), der dann veröffentlicht wird.
Das JavaScript der Seite funktioniert weiter wie bisher.

Offline-Schalter: Steht in content/site.json "offline": true (im Editor unter
"Allgemein"), wird nur eine schlichte Seite mit dem Namen und dem
"offline_text" veröffentlicht.
Projekte, Bilder, Texte und Links fehlen dann ganz im Ergebnis. Impressum und
Datenschutz bleiben erreichbar.

Aufruf: python3 .github/scripts/build_site.py [Zielordner]
"""
import datetime
import html
import json
import re
import shutil
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "_site").resolve()
SKIP = {".git", ".github", "_site", ".pages.yml", "README.md"}
OFFLINE_TEXT = "Bald wieder online."  # falls "offline_text" im Editor leer ist


def warn(msg):
    print(f"::warning::{msg}")


def load(name, default):
    try:
        return json.loads((ROOT / "content" / name).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        warn(f"content/{name} konnte nicht gelesen werden: {e}")
        return default


# --- gleiche Hilfsfunktionen wie im JavaScript von index.html ---------------

def esc(s):
    return html.escape("" if s is None else str(s), quote=True).replace("&#x27;", "&#39;")


def fmt(d):
    parts = str(d or "").split("-")
    return f"{parts[2] if len(parts) > 2 else ''}.{parts[1] if len(parts) > 1 else ''}.{parts[0]}" if parts[0] else ""


def safe(u):
    return re.match(r"^https?://", str(u or "").strip(), re.I) is not None


def tiktok(u):
    return re.match(r"^https?://([\w-]+\.)*tiktok\.com(/|$)", str(u or "").strip(), re.I) is not None


def yt(u):
    m = re.search(r"(?:youtube\.com/(?:watch\?(?:.*&)?v=|shorts/|embed/|live/)|youtu\.be/)([\w-]{11})", str(u or ""))
    return m.group(1) if m else ""


def has(x):
    return bool(x.get("images")) or bool(yt(x.get("link"))) or bool(str(x.get("text") or "").strip())


def slugify(x, used):
    s = str(x.get("slug") or x.get("title") or "projekt").lower()
    s = unicodedata.normalize("NFD", s)
    s = re.sub(r"[\u0300-\u036f]", "", s).replace("ß", "ss")
    b = re.sub(r"[^a-z0-9]+", "-", s).strip("-") or "projekt"
    k, i = b, 2
    while k in used:
        k, i = f"{b}-{i}", i + 1
    used.add(k)
    return k


def js_date_key(x):
    return str(x["date"]) if "date" in x and x["date"] is not None else ("null" if "date" in x else "undefined")


# --- Bausteine ---------------------------------------------------------------

def project_list(projects):
    items = []
    for x in projects:
        inner = f'<span class="d">{esc(fmt(x.get("date")))}</span><span>{esc(x.get("title"))}</span>'
        link = x.get("link")
        if safe(link) and not yt(link):
            items.append(f'<li><a href="{esc(link)}" target="_blank" rel="noopener">{inner}</a></li>')
        elif has(x):
            # Nur der Beschreibungstext wird vorab eingefügt (zugeklappt).
            # Bilder und Videos lädt weiterhin erst das JavaScript beim Aufklappen.
            text = str(x.get("text") or "").strip()
            body = f'<div><div><p>{esc(x.get("text"))}</p></div></div>' if text else ""
            items.append(
                f'<li><a href="#{esc(x["slug"])}" data-s="{esc(x["slug"])}" aria-expanded="false">{inner}</a>'
                f'<div class="x">{body}</div></li>'
            )
        else:
            items.append(f'<li><div class="t">{inner}</div></li>')
    return f'<ul>{"".join(items)}</ul>'


def legal_text(t):
    def link(s):
        return re.sub(r"https?://[^\s<]+[^\s<.,;:!?)]",
                      lambda m: f'<a href="{m.group(0)}" target="_blank" rel="noopener">{m.group(0)}</a>', esc(s))
    out = []
    for b in re.split(r"\n\s*\n", str(t or "").strip()):
        out.append(f"<h2>{esc(b[3:].strip())}</h2>" if b.startswith("## ") else f"<p>{link(b)}</p>")
    return "".join(out)


def fill(page, pattern, content, label):
    """Setzt Inhalt in ein vorhandenes Element (per id gefunden) ein."""
    new, n = re.subn(pattern, lambda m: m.group(1) + content + m.group(3), page, count=1, flags=re.S)
    if not n:
        warn(f"{label} nicht gefunden, übersprungen")
    return new


def element(tag, id_):
    return rf'(<{tag}\b[^>]*\bid="{id_}"[^>]*>)(.*?)(</{tag}>)'


def head_tags(site, url):
    name = str(site.get("name") or "").strip()
    desc = " ".join(str(site.get("description") or site.get("concept") or "").split())
    tags = [f'<link rel="canonical" href="{esc(url)}">']
    if desc:
        tags.append(f'<meta name="description" content="{esc(desc)}">')
    tags += [
        '<meta property="og:type" content="website">',
        f'<meta property="og:url" content="{esc(url)}">',
        f'<meta property="og:title" content="{esc(name)}">',
        f'<meta property="og:site_name" content="{esc(name)}">',
        '<meta property="og:locale" content="de_DE">',
    ]
    if desc:
        tags.append(f'<meta property="og:description" content="{esc(desc)}">')
    tags.append('<meta name="twitter:card" content="summary">')
    return "\n".join(tags) + "\n"


def social_link(l):
    url, label = l.get("url"), l.get("label")
    if tiktok(url):
        return (f'<a class="tt" href="{esc(url)}" target="_blank" rel="noopener" '
                f'aria-label="{esc(label or "TikTok")}"></a>')
    return f'<a href="{esc(url)}" target="_blank" rel="noopener">{esc(label or url)}</a>'


def go_offline(site):
    """Entfernt alle Inhalte aus dem Ergebnis, nur Name und Rechtliches bleiben."""
    name = str(site.get("name") or "")
    text = str(site.get("offline_text") or "").strip() or OFFLINE_TEXT
    shutil.rmtree(OUT / "images", ignore_errors=True)
    (OUT / "content" / "projects.json").unlink(missing_ok=True)
    # rechtliches.js liest den Namen aus site.json, mehr wird nicht gebraucht
    (OUT / "content" / "site.json").write_text(
        json.dumps({"name": name}, ensure_ascii=False), encoding="utf-8")

    p = OUT / "index.html"
    page = p.read_text(encoding="utf-8")
    page = re.sub(r"<title>.*?</title>", lambda m: f"<title>{esc(name)}</title>", page, count=1, flags=re.S)
    page = page.replace("</head>", '<meta name="robots" content="noindex">\n</head>', 1)
    page = re.sub(r"<script\b.*?</script>\n?", "", page, flags=re.S)
    page = fill(page, element("a", "name"), esc(name), "Name (Kopfzeile)")
    page = fill(page, element("main", "m"), f'<p style="white-space:pre-line;max-width:60ch;margin:0">{esc(text)}</p>', "Offline-Text")
    page = page.replace('<a id="mail" href="#"></a>', "", 1)
    page = page.replace('<div class="c" id="concept"></div><nav class="l" id="links"></nav>', "", 1)
    page = fill(page, element("small", "copy"), f"© {datetime.date.today().year} {esc(name)}", "Copyright")
    p.write_text(page, encoding="utf-8")


# --- Bauen -------------------------------------------------------------------

def main():
    site = load("site.json", None)
    if site is None:
        # Ohne site.json ist unklar, ob die Seite offline sein soll: lieber nichts
        # veröffentlichen, dann bleibt der letzte Stand online bzw. offline.
        sys.exit("content/site.json ist nicht lesbar, es wird nichts veröffentlicht.")
    offline = site.get("offline") is True
    projects = list(load("projects.json", {}).get("projects") or [])
    legal = load("rechtliches.json", {})
    projects.sort(key=js_date_key, reverse=True)
    used = set()
    for x in projects:
        x["slug"] = slugify(x, used)

    cname = ROOT / "CNAME"
    domain = cname.read_text(encoding="utf-8").strip() if cname.exists() else ""
    base = f"https://{domain}/" if domain else ""
    name = str(site.get("name") or "")

    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(ROOT, OUT, ignore=lambda d, names: [n for n in names if Path(d) == ROOT and n in SKIP])

    # Startseite
    if offline:
        go_offline(site)
    else:
        p = OUT / "index.html"
        page = p.read_text(encoding="utf-8")
        page = re.sub(r"<title>.*?</title>", f"<title>{esc(name)}</title>", page, count=1, flags=re.S)
        if base:
            page = page.replace("</head>", head_tags(site, base) + "</head>", 1)
        page = fill(page, element("a", "name"), esc(name), "Name (Kopfzeile)")
        if site.get("email"):
            mail = str(site["email"])
            page, n = re.subn(r'<a id="mail" href="#"></a>',
                              f'<a id="mail" href="mailto:{esc(mail)}">{esc(mail)}</a>', page, count=1)
            if not n:
                warn("E-Mail-Feld nicht gefunden, übersprungen")
        page = fill(page, element("main", "m"), project_list(projects), "Projektliste")
        page = fill(page, element("div", "concept"), esc(site.get("concept")), "Konzepttext")
        links = "".join(social_link(l) for l in (site.get("links") or []) if safe(l.get("url")))
        page = fill(page, element("nav", "links"), links, "Links")
        page = fill(page, element("small", "copy"), f"© {datetime.date.today().year} {esc(name)}", "Copyright")
        p.write_text(page, encoding="utf-8")

    # Impressum und Datenschutz
    for key, title in (("impressum", "Impressum"), ("datenschutz", "Datenschutz")):
        p = OUT / f"{key}.html"
        if not p.exists():
            continue
        page = p.read_text(encoding="utf-8")
        page = fill(page, element("a", "name"), esc(name), f"Name ({key}.html)")
        page = fill(page, element("main", "m"), f"<h1>{esc(title)}</h1>{legal_text(legal.get(key))}", f"Text ({key}.html)")
        p.write_text(page, encoding="utf-8")

    # robots.txt und sitemap.xml
    if base:
        # Auch offline erlaubt: Google muss die Seite lesen können, um "noindex" zu sehen
        (OUT / "robots.txt").write_text("User-agent: *\nAllow: /\n" + ("" if offline else f"\nSitemap: {base}sitemap.xml\n"), encoding="utf-8")
    if base and not offline:
        (OUT / "sitemap.xml").write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            f"  <url><loc>{esc(base)}</loc></url>\n"
            "</urlset>\n", encoding="utf-8")

    print(f"Fertig{' (offline)' if offline else ''}: {OUT}")


if __name__ == "__main__":
    main()
