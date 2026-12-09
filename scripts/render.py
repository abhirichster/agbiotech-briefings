"""Render every data/briefing_YYYY_MM_DD.json into briefings/*.html and rebuild index.html.

Usage: python3 scripts/render.py
Each daily page is fully self-contained (inline CSS and JS); only the Newsreader web font
is loaded from Google Fonts, with Georgia as the fallback.
"""
import datetime as dt
import html
import json
import pathlib
import re
from urllib.parse import urlparse

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = ROOT / "briefings"
SITE = "https://abhirichster.github.io/agbiotech-briefings/"
SECTIONS = [
    ("plant", "Plant Sciences", "Physiology, genomics, pathology and development"),
    ("biotech", "Biotechnology", "Gene editing, biologicals, regulation and industry"),
    ("ag", "Agriculture", "Crops, markets, policy and the prairie harvest"),
]
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link href="https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;0,6..72,600;1,6..72,400&display=swap" rel="stylesheet">')

CSS = r"""
:root{--paper:#f7f5ef;--paper-2:#efece3;--ink:#1c1e1a;--ink-2:#3b3f38;--muted:#6b7066;--rule:#d9d5c9;--rule-strong:#1c1e1a;--accent:#2f5d3a;--accent-ink:#244a2e;--accent-wash:#e4ebe1;--focus:#2f5d3a;
--serif:"Newsreader",Georgia,"Times New Roman",serif;--sans:system-ui,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--paper:#141613;--paper-2:#1b1e1a;--ink:#ecebe4;--ink-2:#c9c9c0;--muted:#979b91;--rule:#30342e;--rule-strong:#ecebe4;--accent:#8fc39a;--accent-ink:#a9d4b2;--accent-wash:#1f2b21;--focus:#8fc39a}}
:root[data-theme="dark"]{--paper:#141613;--paper-2:#1b1e1a;--ink:#ecebe4;--ink-2:#c9c9c0;--muted:#979b91;--rule:#30342e;--rule-strong:#ecebe4;--accent:#8fc39a;--accent-ink:#a9d4b2;--accent-wash:#1f2b21;--focus:#8fc39a}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%;scroll-padding-top:72px}
body{margin:0;background:var(--paper);color:var(--ink);font:18px/1.6 var(--serif);font-optical-sizing:auto;text-rendering:optimizeLegibility}
a{color:inherit}
a:focus-visible,button:focus-visible{outline:2px solid var(--focus);outline-offset:3px;border-radius:2px}
.wrap{max-width:1080px;margin:0 auto;padding:0 16px}
.sc{font:600 .72rem/1.2 var(--sans);letter-spacing:.12em;text-transform:uppercase}
.topbar{border-bottom:1px solid var(--rule)}
.topbar .wrap{display:flex;align-items:center;justify-content:space-between;gap:12px;height:48px}
.topbar a{text-decoration:none;color:var(--muted)} .topbar a:hover{color:var(--ink)}
.topbar nav{display:flex;align-items:center;gap:18px}
.theme{appearance:none;border:1px solid var(--rule);background:none;color:var(--muted);border-radius:999px;width:32px;height:32px;display:grid;place-items:center;cursor:pointer}
.theme:hover{color:var(--ink);border-color:var(--ink-2)}
.theme svg{width:16px;height:16px}
.mast{text-align:center;padding:36px 0 18px;border-bottom:3px double var(--rule-strong)}
.mast .name{margin:0;font:500 clamp(2.1rem,6vw,3.6rem)/1 var(--serif);letter-spacing:-.02em}
.mast .name a{text-decoration:none}
.mast .tag{margin:10px 0 0;font-style:italic;color:var(--muted);font-size:1rem}
.dateline{display:flex;flex-wrap:wrap;justify-content:center;gap:6px 18px;padding:10px 0;border-bottom:1px solid var(--rule);color:var(--muted)}
.lead{display:grid;grid-template-columns:minmax(0,1.7fr) minmax(0,1fr);gap:40px;padding:40px 0 36px;border-bottom:1px solid var(--rule)}
.kicker{color:var(--accent)}
.lead h2{margin:10px 0 14px;font:500 clamp(1.8rem,4.2vw,2.9rem)/1.08 var(--serif);letter-spacing:-.015em;text-wrap:balance}
.lead h2 a{text-decoration:none} .lead h2 a:hover{text-decoration:underline;text-decoration-thickness:1px;text-underline-offset:4px}
.lead .dek{margin:0;font-size:1.15rem;line-height:1.55;color:var(--ink-2)}
.lead .more{display:inline-block;margin-top:16px;color:var(--accent-ink);text-decoration:none}
.lead .more:hover{text-decoration:underline}
.also{border-left:1px solid var(--rule);padding-left:28px}
.also h3{margin:4px 0 14px;color:var(--muted)}
.also ul{list-style:none;margin:0;padding:0}
.also li{padding:12px 0;border-top:1px solid var(--rule);font-size:.98rem;line-height:1.5}
.also li:first-child{border-top:0;padding-top:0}
.also b{display:block;margin-bottom:3px;color:var(--accent);font:600 .7rem/1.2 var(--sans);letter-spacing:.12em;text-transform:uppercase}
.tabs{position:sticky;top:0;z-index:5;background:color-mix(in srgb,var(--paper) 92%,transparent);backdrop-filter:saturate(1.2) blur(8px);-webkit-backdrop-filter:saturate(1.2) blur(8px);border-bottom:1px solid var(--rule)}
.tabs [role=tablist]{display:flex;gap:28px;overflow-x:auto;scrollbar-width:none}
.tabs [role=tablist]::-webkit-scrollbar{display:none}
[role=tab]{appearance:none;background:none;border:0;border-bottom:2px solid transparent;margin-bottom:-1px;padding:16px 0 13px;font:500 1.08rem/1 var(--serif);color:var(--muted);cursor:pointer;white-space:nowrap}
[role=tab]:hover{color:var(--ink)}
[role=tab][aria-selected=true]{color:var(--ink);border-bottom-color:var(--accent)}
[role=tab] .n{margin-left:7px;font:600 .68rem/1 var(--sans);color:var(--accent);vertical-align:2px}
.panel{padding:30px 0 10px}
.panel>header{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:6px 20px;padding-bottom:14px;border-bottom:1px solid var(--rule-strong)}
.panel>header h2{margin:0;font:400 italic 1.9rem/1.1 var(--serif)}
.panel>header p{margin:0;color:var(--muted);font-size:.95rem}
.items{list-style:none;margin:0;padding:0}
.item{display:grid;grid-template-columns:56px minmax(0,1fr);gap:0 20px;padding:26px 0;border-bottom:1px solid var(--rule)}
.item .no{font:400 2rem/1 var(--serif);color:var(--accent);font-variant-numeric:oldstyle-nums;padding-top:4px}
.item .meta{display:flex;flex-wrap:wrap;gap:4px 14px;color:var(--muted)}
.item .meta time{font-variant-numeric:tabular-nums}
.item h3{margin:8px 0 8px;font:500 1.38rem/1.25 var(--serif);letter-spacing:-.005em;text-wrap:pretty;max-width:46ch}
.item h3 a{text-decoration:none;background-image:linear-gradient(currentColor,currentColor);background-size:0 1px;background-repeat:no-repeat;background-position:0 100%;transition:background-size .2s}
.item h3 a:hover{background-size:100% 1px}
.item p{margin:0;max-width:68ch;color:var(--ink-2)}
.item .src{display:inline-block;margin-top:10px;color:var(--accent-ink);text-decoration:none;font:500 .8rem/1.2 var(--sans)}
.item .src:hover{text-decoration:underline}
.colophon{display:grid;grid-template-columns:minmax(0,1.6fr) minmax(0,1fr);gap:32px;margin:40px 0 0;padding:26px 0 56px;border-top:3px double var(--rule-strong);color:var(--muted);font-size:.95rem}
.colophon h4{margin:0 0 8px;color:var(--ink)}
.colophon p{margin:0}
.issuenav{display:flex;flex-direction:column;gap:10px}
.issuenav a{display:block;padding:12px 14px;border:1px solid var(--rule);border-radius:6px;text-decoration:none;color:var(--ink)}
.issuenav a:hover{border-color:var(--accent);background:var(--accent-wash)}
.issuenav span{display:block;color:var(--muted)}
.feature{display:grid;grid-template-columns:minmax(0,1.7fr) minmax(0,1fr);gap:40px;padding:40px 0;border-bottom:1px solid var(--rule)}
.feature .stats{border-left:1px solid var(--rule);padding-left:28px;display:grid;gap:14px;align-content:start}
.feature .stats div{border-top:1px solid var(--rule);padding-top:12px}
.feature .stats div:first-child{border-top:0;padding-top:0}
.feature .stats strong{display:block;font:500 1.9rem/1 var(--serif);letter-spacing:0;text-transform:none;color:var(--ink)}
.month{padding:30px 0 0}
.month>h2{margin:0;padding-bottom:12px;border-bottom:1px solid var(--rule-strong);font:400 italic 1.6rem/1.1 var(--serif)}
.issue{display:grid;grid-template-columns:150px minmax(0,1fr);gap:4px 24px;padding:20px 0;border-bottom:1px solid var(--rule)}
.issue .when{color:var(--muted)}
.issue .when strong{display:block;margin-top:4px;font:500 1.05rem/1.2 var(--serif);letter-spacing:0;text-transform:none;color:var(--ink)}
.issue h3{margin:0;font:500 1.3rem/1.28 var(--serif);text-wrap:pretty}
.issue h3 a{text-decoration:none} .issue h3 a:hover{text-decoration:underline;text-underline-offset:3px;text-decoration-thickness:1px}
.issue p{margin:6px 0 0;color:var(--muted);font-size:.95rem}
@media (max-width:760px){
 body{font-size:17px}
 .lead,.feature,.colophon{grid-template-columns:1fr;gap:26px}
 .also,.feature .stats{border-left:0;padding-left:0;border-top:1px solid var(--rule);padding-top:20px}
 .item{grid-template-columns:34px minmax(0,1fr);gap:0 12px}
 .item .no{font-size:1.5rem}
 .issue{grid-template-columns:1fr}
 .tabs [role=tablist]{gap:18px}
 [role=tab]{font-size:.98rem}
 [role=tab] .n{margin-left:5px}
}
@media print{
 .tabs,.topbar,.issuenav,.theme{display:none!important}
 [role=tabpanel][hidden]{display:block!important}
 body{background:#fff;color:#000;font-size:11pt}
 .item{break-inside:avoid}
 .item h3 a::after{content:" (" attr(href) ")";font:8pt var(--sans);color:#555;word-break:break-all}
}
@media (prefers-reduced-motion:reduce){*{transition:none!important}}
"""

THEME_JS = r"""
(function(){var r=document.documentElement,b=document.querySelector('.theme');
try{var t=localStorage.getItem('abt-theme');if(t)r.dataset.theme=t}catch(e){}
function dark(){return r.dataset.theme?r.dataset.theme==='dark':matchMedia('(prefers-color-scheme: dark)').matches}
function label(){if(b)b.setAttribute('aria-label',dark()?'Switch to light theme':'Switch to dark theme')}
label();if(b)b.addEventListener('click',function(){r.dataset.theme=dark()?'light':'dark';try{localStorage.setItem('abt-theme',r.dataset.theme)}catch(e){}label()});})();
"""

TABS_JS = r"""
(function(){var tabs=[].slice.call(document.querySelectorAll('[role=tab]'));if(!tabs.length)return;
function show(t,focus){tabs.forEach(function(x){var on=x===t;x.setAttribute('aria-selected',on);x.tabIndex=on?0:-1;document.getElementById('p-'+x.dataset.k).hidden=!on});
if(focus)t.focus();try{history.replaceState(null,'','#'+t.dataset.k)}catch(e){}}
tabs.forEach(function(t,i){t.addEventListener('click',function(){show(t);var bar=document.querySelector('.tabs');if(bar&&bar.getBoundingClientRect().top<=0)bar.scrollIntoView()});
t.addEventListener('keydown',function(e){var j={ArrowRight:i+1,ArrowLeft:i-1,Home:0,End:tabs.length-1}[e.key];if(j===undefined)return;e.preventDefault();show(tabs[(j+tabs.length)%tabs.length],true)})});
document.addEventListener('keydown',function(e){if(e.metaKey||e.ctrlKey||e.altKey||/input|textarea/i.test(e.target.tagName))return;var n=+e.key;if(n>=1&&n<=tabs.length)show(tabs[n-1])});
var h=(location.hash||'').slice(1);tabs.forEach(function(t){if(t.dataset.k===h)show(t)})})();
"""

THEME_BTN = ('<button class="theme" type="button" aria-label="Toggle theme">'
             '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true">'
             '<path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg></button>')


def plain(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s))).strip()


def domain(url):
    d = urlparse(url).netloc.lower()
    return d[4:] if d.startswith("www.") else d


def fmt(d, long=True):
    return d.strftime("%A, %-d %B %Y") if long else d.strftime("%-d %b %Y")


def words(data):
    txt = plain(data["lead"]["summary"]) + " " + " ".join(plain(i["summary"]) for v in data["sections"].values() for i in v)
    return len(txt.split())


def page(title, desc, body, canonical, scripts):
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title><meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{canonical}"><meta property="og:title" content="{html.escape(title)}"><meta property="og:description" content="{html.escape(desc)}"><meta property="og:type" content="website">
<meta name="theme-color" content="#f7f5ef" media="(prefers-color-scheme: light)"><meta name="theme-color" content="#141613" media="(prefers-color-scheme: dark)">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='6' fill='%232f5d3a'/%3E%3Cpath d='M16 25c0-7 2-12 8-15-7 0-11 4-12 9-1-3-3-5-6-6 2 3 4 7 4 12z' fill='%23f7f5ef'/%3E%3C/svg%3E">
{FONTS}
<style>{CSS}</style></head><body>
{body}
<script>{THEME_JS}{scripts}</script></body></html>"""


def topbar(prefix):
    return (f'<div class="topbar"><div class="wrap"><a class="sc" href="{prefix}index.html">The AgBioTech Briefing</a>'
            f'<nav><a class="sc" href="{prefix}index.html#archive">Archive</a>{THEME_BTN}</nav></div></div>')


def masthead(prefix, tag="Plant sciences, biotechnology and agriculture, read daily"):
    return (f'<header class="mast"><p class="name"><a href="{prefix}index.html">The AgBioTech Briefing</a></p>'
            f'<p class="tag">{tag}</p></header>')


def render_issue(data, no, prev, nxt):
    d = dt.date.fromisoformat(data["date"])
    total = sum(len(v) for v in data["sections"].values())
    mins = max(1, round(words(data) / 230))
    lead = data["lead"]
    notes = "".join(f'<li><b>{n["label"]}</b>{n["text"]}</li>' for n in lead.get("notes", []))
    tabs, panels = [], []
    for j, (k, name, sub) in enumerate(SECTIONS):
        items = data["sections"].get(k, [])
        tabs.append(f'<button role="tab" id="t-{k}" aria-controls="p-{k}" aria-selected="{"true" if j == 0 else "false"}"'
                    f'{"" if j == 0 else " tabindex=\"-1\""} data-k="{k}">{name}<span class="n">{len(items)}</span></button>')
        lis = []
        for i, it in enumerate(items, 1):
            idate = dt.date.fromisoformat(it["date"])
            u = html.escape(it["url"], quote=True)
            lis.append(f'<li class="item"><div class="no" aria-hidden="true">{i}</div><div>'
                       f'<div class="meta sc"><span>{it["source"]}</span><time datetime="{it["date"]}">{fmt(idate, False)}</time></div>'
                       f'<h3><a href="{u}" target="_blank" rel="noopener">{it["title"]}</a></h3><p>{it["summary"]}</p>'
                       f'<a class="src" href="{u}" target="_blank" rel="noopener">Read at {html.escape(domain(it["url"]))} &#8599;</a></div></li>')
        panels.append(f'<section class="panel" role="tabpanel" id="p-{k}" aria-labelledby="t-{k}"{"" if j == 0 else " hidden"}>'
                      f'<header><h2>{name}</h2><p>{sub}</p></header><ol class="items">{"".join(lis)}</ol></section>')
    nav = []
    if nxt:
        nav.append(f'<a href="{nxt[0]}"><span class="sc">Next issue</span>{nxt[1]}</a>')
    if prev:
        nav.append(f'<a href="{prev[0]}"><span class="sc">Previous issue</span>{prev[1]}</a>')
    nav.append('<a href="../index.html#archive"><span class="sc">Archive</span>All briefings</a>')
    body = f"""{topbar('../')}
<div class="wrap">
{masthead('../')}
<div class="dateline sc"><span>No. {no}</span><span>{fmt(d)}</span><span>{total} items</span><span>{mins} min read</span></div>
<article class="lead"><div><span class="kicker sc">Lead story</span>
<h2><a href="{html.escape(lead['url'], quote=True)}" target="_blank" rel="noopener">{lead['title']}</a></h2>
<p class="dek">{lead['summary']}</p>
<a class="more sc" href="{html.escape(lead['url'], quote=True)}" target="_blank" rel="noopener">Read at {html.escape(domain(lead['url']))} &#8599;</a></div>
<aside class="also" aria-label="Also in this issue"><h3 class="sc">Also in this issue</h3><ul>{notes}</ul></aside></article>
</div>
<nav class="tabs" aria-label="Sections"><div class="wrap"><div role="tablist" aria-label="Briefing sections">{''.join(tabs)}</div></div></nav>
<main class="wrap">{''.join(panels)}
<footer class="colophon"><div><h4 class="sc">Methods</h4><p>{data.get('methods', '')} Compiled automatically by Claude. Keys 1, 2 and 3 switch sections.</p></div>
<nav class="issuenav" aria-label="Issues">{''.join(nav)}</nav></footer>
</main>"""
    title = f"{plain(lead['title'])} | The AgBioTech Briefing, {fmt(d, False)}"
    desc = plain(lead["summary"])[:200]
    return page(title, desc, body, f"{SITE}briefings/briefing_{d:%Y_%m_%d}.html", TABS_JS)


def clip(text, limit=135):
    t = plain(text)
    parts = re.split(r"(?<=[.!?]) ", t)
    s = parts[0] if parts else t
    if len(s) > limit:
        s = s[: limit - 1].rstrip() + "…"
    return s


# (data-tag key, visible short label, chip label, [keywords matched against issue text])
TAG_RULES = [
    ("gene-editing", "Gene Editing", "Gene Editing",
     ["crispr", "base edit", "base-edit", "prime edit", "gene edit", "genome edit",
      "edited", "editor", "nuclease", "transposase", "cas9", "cas12", "cast",
      "deaminase", "multiplex", "transgenic", "knockout", "knock-out"]),
    ("immunity", "Immunity", "Disease &amp; Immunity",
     ["resistance", "resistant", "immune", "immunity", "pathogen", "blight", "rust",
      "fungus", "fungal", "effector", "defence", "defense", "disease", "bacteri",
      "virus", "viral", "nematode", "mildew", "wilt", "fusarium", "blackleg", "nlr"]),
    ("cereals", "Cereals", "Cereals",
     ["wheat", "rice", "maize", "corn", "barley", "sorghum", " oat", "cereal",
      "rye", "millet", "hordeum"]),
    ("brassica", "Canola", "Brassica &amp; Canola",
     ["canola", "brassica", "rapeseed", "oilseed rape", "mustard", "cabbage",
      "radish", "blackleg", "clubroot"]),
    ("stress", "Stress", "Drought &amp; Stress",
     ["drought", " heat ", "salt", "saline", " cold ", "frost", "water stress",
      "abiotic", "aluminium", "aluminum", "flood", "climate"]),
    ("policy", "Policy", "Policy &amp; Ag",
     ["usda", "policy", "regulation", "regulatory", "tariff", "approval", "approved",
      "trade", "statistics canada", "cfia", "wasde", " eu ", "european"]),
]


def issue_text(issue):
    """Match on the lead headline only, so each issue's tags reflect its marquee story
    rather than the full 30-item spread (which would hit nearly every topic)."""
    return " " + plain(issue["lead"].get("title", "")).lower() + " "


def issue_tags(issue):
    """Return (data-tag keys, visible short labels) derived by keyword matching."""
    text = issue_text(issue)
    keys, labels = [], []
    for key, label, _chip, kws in TAG_RULES:
        if any(kw in text for kw in kws):
            keys.append(key)
            labels.append(label)
    return keys, labels[:3]


INDEX_CSS = r"""
:root{--bg:#f8f7f3;--surface:#f2f0e8;--surface-hover:#ece9de;--card:#fdfcf9;--ink:#1a1a18;--ink-soft:#31312d;--muted:#626058;--rule:#d9d5c8;--rule-strong:#1a1a18;--accent:#1f5638;--accent-soft:#e6efe9;--warn-bg:#f6efe0;--warn-border:#d5bf90;--warn-ink:#6a4c13;--pill-bg:rgba(255,255,255,.72);--serif:"Newsreader",Georgia,"Times New Roman",serif;--sans:"Inter",-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;--max-w:1120px}
[data-theme="dark"]{--bg:#141412;--surface:#1c1c19;--surface-hover:#23231f;--card:#191916;--ink:#efede6;--ink-soft:#d2cfc4;--muted:#98958a;--rule:#2e2d28;--rule-strong:#d8d4c8;--accent:#59a87a;--accent-soft:#1a2d22;--warn-bg:#2a2417;--warn-border:#5a4923;--warn-ink:#e5c37b;--pill-bg:rgba(255,255,255,.04)}
*,*::before,*::after{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);font-family:var(--serif);font-size:17px;line-height:1.55;-webkit-font-smoothing:antialiased}
a{color:inherit}
a:focus-visible,button:focus-visible,input:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.container{width:100%;max-width:var(--max-w);margin:0 auto;padding:0 1.5rem}
.topbar{border-bottom:1px solid var(--rule);font-family:var(--sans);font-size:.78rem;letter-spacing:.04em}
.topbar-inner{display:flex;align-items:center;justify-content:space-between;gap:1rem;height:46px}
.brand-mini{font-family:var(--serif);font-weight:600;font-size:.95rem;letter-spacing:0;text-decoration:none}
.topbar-actions{display:flex;align-items:center;gap:1.15rem}
.topbar-link{text-decoration:none;text-transform:uppercase;font-weight:500;color:var(--muted);transition:color .15s ease}
.topbar-link:hover{color:var(--ink)}
.theme-btn{display:inline-flex;align-items:center;gap:.35rem;background:transparent;border:1px solid var(--rule);border-radius:999px;padding:.25rem .65rem;font-family:var(--sans);font-size:.72rem;font-weight:500;color:var(--muted);cursor:pointer;transition:border-color .15s ease,color .15s ease}
.theme-btn:hover{border-color:var(--ink);color:var(--ink)}
.masthead{padding:2rem 0 0;text-align:center}
.masthead-title{margin:0;font-size:clamp(2.1rem,4.4vw,3.25rem);font-weight:600;letter-spacing:-.02em;line-height:1.08}
.masthead-title a{text-decoration:none}
.masthead-tagline{margin:.45rem 0 1.25rem;font-style:italic;font-size:1.02rem;color:var(--muted)}
.masthead-bar{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:.5rem 1.5rem;padding:.55rem 0;border-top:2px solid var(--rule-strong);border-bottom:1px solid var(--rule-strong);font-family:var(--sans);font-size:.75rem;color:var(--muted);font-variant-numeric:tabular-nums}
.masthead-stats{display:flex;flex-wrap:wrap;gap:.9rem}
.masthead-stats strong{color:var(--ink);font-weight:600}
.hero-grid{display:grid;grid-template-columns:minmax(0,1.55fr) minmax(0,1fr);gap:2.5rem;padding:2rem 0 2.4rem;border-bottom:1px solid var(--rule);align-items:start}
.hero-kicker{display:flex;flex-wrap:wrap;align-items:center;gap:.5rem;margin:0 0 .7rem;font-family:var(--sans);font-size:.73rem;font-weight:600;letter-spacing:.07em;text-transform:uppercase;color:var(--accent)}
.hero-kicker .sep{color:var(--rule)}
.hero-kicker .muted-meta{color:var(--muted);font-weight:500;letter-spacing:.03em}
.hero-headline{margin:0 0 .85rem;font-size:clamp(1.65rem,3vw,2.35rem);font-weight:600;line-height:1.16;letter-spacing:-.015em}
.hero-headline a{text-decoration:none}
.hero-headline a:hover{color:var(--accent)}
.hero-deck{margin:0 0 1.1rem;max-width:60ch;font-size:1.06rem;line-height:1.58;color:var(--ink-soft)}
.meta-pills{display:flex;flex-wrap:wrap;gap:.45rem;margin:0 0 1.4rem}
.pill{display:inline-flex;align-items:center;font-family:var(--sans);font-size:.72rem;font-weight:500;line-height:1;letter-spacing:.01em;padding:.34rem .65rem;border-radius:999px;border:1px solid var(--rule);background:var(--pill-bg);color:var(--muted)}
.pill--accent{border-color:transparent;background:var(--accent-soft);color:var(--accent)}
.pill--warn{border-color:var(--warn-border);background:var(--warn-bg);color:var(--warn-ink)}
.hero-actions{display:flex;flex-wrap:wrap;align-items:center;gap:1rem}
.btn-primary{display:inline-flex;align-items:center;gap:.45rem;padding:.72rem 1.25rem;border-radius:4px;background:var(--ink);color:var(--bg);font-family:var(--sans);font-size:.78rem;font-weight:600;letter-spacing:.06em;text-transform:uppercase;text-decoration:none;transition:background .15s ease,transform .15s ease}
.btn-primary:hover{background:var(--accent);color:#fff}
.btn-primary .arrow{transition:transform .15s ease}
.btn-primary:hover .arrow{transform:translateX(3px)}
.btn-ghost{font-family:var(--sans);font-size:.78rem;font-weight:500;color:var(--muted);text-decoration:none;border-bottom:1px solid var(--rule);padding-bottom:2px;transition:color .15s ease,border-color .15s ease}
.btn-ghost:hover{color:var(--ink);border-color:var(--ink)}
.rail{border-left:1px solid var(--rule);padding-left:2rem}
.rail-heading{display:flex;align-items:baseline;justify-content:space-between;margin:0 0 1rem;padding-bottom:.5rem;border-bottom:1px solid var(--rule);font-family:var(--sans);font-size:.73rem;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
.rail-list{list-style:none;margin:0;padding:0;display:grid;gap:1rem}
.rail-item{padding-bottom:.95rem;border-bottom:1px dotted var(--rule)}
.rail-item:last-child{border-bottom:none;padding-bottom:0}
.rail-section-label{display:inline-block;margin-bottom:.2rem;font-family:var(--sans);font-size:.69rem;font-weight:600;letter-spacing:.06em;text-transform:uppercase;color:var(--accent)}
.rail-title{margin:0 0 .25rem;font-size:.98rem;font-weight:600;line-height:1.3}
.rail-title a{text-decoration:none}
.rail-title a:hover{color:var(--accent)}
.rail-note{margin:0;font-family:var(--sans);font-size:.78rem;line-height:1.48;color:var(--muted)}
.rail-footer-link{display:inline-block;margin-top:.9rem;font-family:var(--sans);font-size:.76rem;font-weight:600;color:var(--accent);text-decoration:none}
.rail-footer-link:hover{text-decoration:underline}
.archive-section{padding:2.25rem 0 3.5rem}
.archive-controls{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:.9rem 1.25rem;margin-bottom:1.75rem;padding-bottom:1.1rem;border-bottom:1px solid var(--rule)}
.archive-title-wrap{display:flex;align-items:baseline;gap:.7rem}
.archive-heading{margin:0;font-family:var(--sans);font-size:.8rem;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:var(--ink)}
.archive-count{font-family:var(--sans);font-size:.76rem;color:var(--muted);font-variant-numeric:tabular-nums}
.search-box{width:min(100%,320px);padding:.48rem .75rem;border:1px solid var(--rule);border-radius:4px;background:var(--card);color:var(--ink);font-family:var(--sans);font-size:.82rem;transition:border-color .15s ease}
.search-box::placeholder{color:var(--muted)}
.search-box:focus{border-color:var(--accent);outline:none}
.filter-chips{display:flex;flex-wrap:wrap;gap:.4rem;width:100%}
.chip{border:1px solid var(--rule);background:transparent;color:var(--muted);border-radius:999px;padding:.3rem .72rem;font-family:var(--sans);font-size:.74rem;font-weight:500;cursor:pointer;transition:all .15s ease}
.chip:hover{border-color:var(--ink);color:var(--ink)}
.chip.is-active{background:var(--ink);border-color:var(--ink);color:var(--bg)}
.month-group{margin-bottom:2.25rem}
.month-group[hidden]{display:none}
.month-heading{margin:0 0 .4rem;padding-bottom:.45rem;border-bottom:1.5px solid var(--rule-strong);font-family:var(--sans);font-size:.74rem;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
.archive-list{list-style:none;margin:0;padding:0}
.archive-item[hidden]{display:none}
.archive-row{display:grid;grid-template-columns:9.25rem minmax(0,1fr) 1.5rem;gap:.35rem 1.25rem;align-items:baseline;padding:.9rem .65rem;border-bottom:1px solid var(--rule);text-decoration:none;border-radius:4px;transition:background .15s ease}
.archive-row:hover{background:var(--surface-hover)}
.archive-meta{display:flex;align-items:baseline;gap:.55rem;font-family:var(--sans);font-size:.76rem;color:var(--muted);font-variant-numeric:tabular-nums;white-space:nowrap}
.issue-num{display:inline-block;min-width:3.1rem;font-weight:600;color:var(--ink)}
.archive-body{min-width:0}
.archive-headline{margin:0 0 .4rem;font-size:1.07rem;font-weight:500;line-height:1.32;color:var(--ink)}
.archive-row:hover .archive-headline{color:var(--accent)}
.tag-row{display:flex;flex-wrap:wrap;align-items:center;gap:.35rem}
.tag{font-family:var(--sans);font-size:.69rem;font-weight:500;padding:.16rem .5rem;border-radius:999px;border:1px solid var(--rule);background:var(--pill-bg);color:var(--muted)}
.tag--short{border-style:dashed;color:var(--muted)}
.archive-arrow{font-family:var(--sans);font-size:.9rem;color:var(--muted);text-align:right;transition:transform .15s ease,color .15s ease}
.archive-row:hover .archive-arrow{transform:translateX(3px);color:var(--accent)}
.empty-state{display:none;padding:2rem 1rem;text-align:center;font-family:var(--sans);font-size:.88rem;color:var(--muted);border:1px dashed var(--rule);border-radius:6px}
.site-footer{border-top:2px solid var(--rule-strong);padding:2rem 0 3rem;font-family:var(--sans);font-size:.82rem;color:var(--muted)}
.footer-grid{display:grid;grid-template-columns:minmax(0,1.8fr) auto;gap:1.5rem 2.5rem;align-items:start}
.footer-label{margin:0 0 .4rem;font-size:.72rem;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:var(--ink)}
.footer-about{margin:0;max-width:66ch;line-height:1.6}
.footer-latest{text-align:right}
.footer-latest a{font-weight:600;color:var(--ink);text-decoration:none}
.footer-latest a:hover{color:var(--accent)}
@media (max-width:880px){.hero-grid{grid-template-columns:1fr;gap:2rem}.rail{border-left:none;border-top:1px solid var(--rule);padding-left:0;padding-top:1.5rem}.footer-grid{grid-template-columns:1fr}.footer-latest{text-align:left}}
@media (max-width:640px){.container{padding:0 1rem}.masthead{padding-top:1.4rem}.masthead-bar{justify-content:center;text-align:center}.archive-row{grid-template-columns:minmax(0,1fr) 1.25rem;padding:.85rem .35rem}.archive-meta{grid-column:1 / -1}.search-box{width:100%}}
@media (prefers-reduced-motion:reduce){*{transition:none!important}}
"""

INDEX_FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
               '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
               '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;0,6..72,600;0,6..72,700;1,6..72,400&display=swap" rel="stylesheet">')

INDEX_HEAD_JS = r"""
(function(){try{var s=localStorage.getItem('abt-theme');var pd=window.matchMedia('(prefers-color-scheme: dark)').matches;if(s==='dark'||(!s&&pd)){document.documentElement.setAttribute('data-theme','dark')}else if(s==='light'){document.documentElement.setAttribute('data-theme','light')}}catch(e){}})();
"""

INDEX_THEME_JS = r"""
(function(){var btn=document.getElementById('themeToggle'),ic=document.getElementById('themeIcon'),lb=document.getElementById('themeLabel');
function sync(){var dark=document.documentElement.getAttribute('data-theme')==='dark';if(ic)ic.textContent=dark?'☀':'☾';if(lb)lb.textContent=dark?'Light':'Dark';if(btn)btn.setAttribute('aria-label',dark?'Switch to light theme':'Switch to dark theme')}
sync();if(btn)btn.addEventListener('click',function(){var dark=document.documentElement.getAttribute('data-theme')==='dark';document.documentElement.setAttribute('data-theme',dark?'light':'dark');try{localStorage.setItem('abt-theme',dark?'light':'dark')}catch(e){}sync()});})();
"""

INDEX_FILTER_JS = r"""
(function(){var searchInput=document.getElementById('archiveSearch'),chips=document.querySelectorAll('.chip'),items=document.querySelectorAll('.archive-item'),monthGroups=document.querySelectorAll('.month-group'),countLabel=document.getElementById('visibleCount'),emptyState=document.getElementById('emptyState');
if(!items.length)return;var activeFilter='all';
function run(){var q=(searchInput.value||'').trim().toLowerCase(),shown=0;
items.forEach(function(item){var tags=(item.dataset.tags||'').split(' ');var text=item.textContent.toLowerCase();var mt=activeFilter==='all'||tags.indexOf(activeFilter)>-1;var mq=!q||text.indexOf(q)>-1;var vis=mt&&mq;item.hidden=!vis;if(vis)shown++});
monthGroups.forEach(function(g){g.hidden=!g.querySelector('.archive-item:not([hidden])')});
if(countLabel)countLabel.textContent=shown+' of '+items.length+' issues';if(emptyState)emptyState.style.display=shown===0?'block':'none'}
chips.forEach(function(chip){chip.addEventListener('click',function(){chips.forEach(function(c){c.classList.remove('is-active')});chip.classList.add('is-active');activeFilter=chip.dataset.filter;run()})});
if(searchInput)searchInput.addEventListener('input',run);})();
"""

THEME_BTN_INDEX = ('<button class="theme-btn" id="themeToggle" type="button" aria-label="Toggle dark mode">'
                   '<span id="themeIcon" aria-hidden="true">☾</span><span id="themeLabel">Dark</span></button>')


def render_index(issues):
    latest = issues[-1]
    d = dt.date.fromisoformat(latest["date"])
    total_items = sum(sum(len(v) for v in i["sections"].values()) for i in issues)
    latest_items = sum(len(v) for v in latest["sections"].values())
    mins = max(1, round(words(latest) / 230))
    lp = f"briefings/briefing_{d:%Y_%m_%d}.html"
    first = dt.date.fromisoformat(issues[0]["date"])

    # Hero pills: optional lead.pills (list of strings or {text, kind}); omitted if absent.
    pills = ""
    for p in latest["lead"].get("pills", []):
        if isinstance(p, dict):
            text, kind = p.get("text", ""), p.get("kind", "plain")
        else:
            text, kind = p, "plain"
        cls = {"accent": "pill pill--accent", "warn": "pill pill--warn"}.get(kind, "pill")
        pills += f'<span class="{cls}">{text}</span>'
    pills_html = f'<div class="meta-pills" aria-label="Key findings and study limits">{pills}</div>' if pills else ""

    hero = f"""<article class="hero-main">
        <p class="hero-kicker"><span>Latest Issue &middot; No. {len(issues)}</span><span class="sep" aria-hidden="true">&middot;</span><span class="muted-meta">{d:%a %-d %b %Y} &middot; {latest_items} items &middot; {mins} min read</span></p>
        <h2 class="hero-headline"><a href="{lp}">{latest['lead']['title']}</a></h2>
        <p class="hero-deck">{clip(latest['lead']['summary'], 320)}</p>
        {pills_html}
        <div class="hero-actions"><a class="btn-primary" href="{lp}">Read Issue No. {len(issues)} <span class="arrow" aria-hidden="true">&#8594;</span></a><a class="btn-ghost" href="#archive">Browse {len(issues)} past issues &#8595;</a></div>
      </article>"""

    rail_items = ""
    for k, name, _sub in SECTIONS:
        its = latest["sections"].get(k, [])
        if not its:
            continue
        top = its[0]
        rail_items += (f'<li class="rail-item"><span class="rail-section-label">{name}</span>'
                       f'<h3 class="rail-title"><a href="{lp}">{top["title"]}</a></h3>'
                       f'<p class="rail-note">{clip(top["summary"], 150)}</p></li>')
    rail = f"""<aside class="rail" aria-label="Highlights inside Issue No. {len(issues)}">
        <div class="rail-heading"><span>Also in Issue No. {len(issues)}</span><span>{len(SECTIONS)} sections</span></div>
        <ul class="rail-list">{rail_items}</ul>
        <a class="rail-footer-link" href="{lp}">See all {latest_items} items in Issue No. {len(issues)} &#8594;</a>
      </aside>"""

    chips = '<button class="chip is-active" type="button" data-filter="all">All</button>' + "".join(
        f'<button class="chip" type="button" data-filter="{key}">{chip}</button>' for key, _lbl, chip, _kw in TAG_RULES)

    months = {}
    for no, i in reversed(list(enumerate(issues, 1))):
        di = dt.date.fromisoformat(i["date"])
        months.setdefault(di.strftime("%B %Y"), []).append((no, di, i))
    groups = []
    for m, lst in months.items():
        rows = ""
        for no, di, i in lst:
            keys, labels = issue_tags(i)
            n_items = sum(len(v) for v in i["sections"].values())
            tagrow = "".join(f'<span class="tag">{lbl}</span>' for lbl in labels)
            tagrow += f'<span class="tag tag--short">{n_items} items</span>'
            rows += (f'<li class="archive-item" data-tags="{" ".join(keys)}">'
                     f'<a class="archive-row" href="briefings/briefing_{di:%Y_%m_%d}.html">'
                     f'<div class="archive-meta"><span class="issue-num">No. {no}</span><span>{di:%a %-d %b}</span></div>'
                     f'<div class="archive-body"><h4 class="archive-headline">{i["lead"]["title"]}</h4>'
                     f'<div class="tag-row">{tagrow}</div></div>'
                     f'<span class="archive-arrow" aria-hidden="true">&#8594;</span></a></li>')
        slug = dt.datetime.strptime(m, "%B %Y").strftime("%Y-%m")
        groups.append(f'<div class="month-group" data-month="{slug}"><h3 class="month-heading">{m}</h3><ol class="archive-list">{rows}</ol></div>')

    body = f"""  <nav class="topbar" aria-label="Primary navigation">
    <div class="container topbar-inner">
      <a class="brand-mini" href="index.html">The AgBioTech Briefing</a>
      <div class="topbar-actions"><a class="topbar-link" href="#archive">Archive</a><a class="topbar-link" href="#about">About</a>{THEME_BTN_INDEX}</div>
    </div>
  </nav>
  <header class="masthead">
    <div class="container">
      <h1 class="masthead-title"><a href="index.html">The AgBioTech Briefing</a></h1>
      <p class="masthead-tagline">Plant sciences, biotechnology and agriculture, read daily</p>
      <div class="masthead-bar">
        <span>Updated {fmt(d)} &middot; Published daily at 9:00 CST</span>
        <div class="masthead-stats" aria-label="Publication totals"><span><strong>{len(issues)}</strong> issues</span><span><strong>{total_items}</strong> items reviewed</span><span>First issue <strong>{fmt(first, False)}</strong></span></div>
      </div>
    </div>
  </header>
  <main class="container">
    <section class="hero-grid" aria-label="Latest issue">
      {hero}
      {rail}
    </section>
    <section class="archive-section" id="archive" aria-label="Issue archive">
      <div class="archive-controls">
        <div class="archive-title-wrap"><h2 class="archive-heading">Archive</h2><span class="archive-count" id="visibleCount">{len(issues)} of {len(issues)} issues</span></div>
        <input type="search" id="archiveSearch" class="search-box" placeholder="Filter issues by crop, gene, or topic…" aria-label="Filter archive issues">
        <div class="filter-chips" role="group" aria-label="Filter by topic">{chips}</div>
      </div>
      {''.join(groups)}
      <div class="empty-state" id="emptyState">No issues match that filter. Try clearing the search box or switching back to <strong>All</strong>.</div>
    </section>
  </main>
  <footer class="site-footer" id="about">
    <div class="container footer-grid">
      <div><h2 class="footer-label">About</h2><p class="footer-about">A daily reading list of new research and news in plant sciences, biotechnology and agriculture, with an emphasis on crop genomics and the Canadian prairies. Each source is opened and dated when compiled; summaries flag preprints, company-reported figures and model-system limits. Compiled automatically by Claude.</p></div>
      <div class="footer-latest"><p class="footer-label">Latest Issue</p><a href="{lp}">No. {len(issues)} &middot; {fmt(d)} &#8594;</a></div>
    </div>
  </footer>"""

    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>The AgBioTech Briefing &mdash; Plant sciences, biotechnology and agriculture, read daily</title>
<meta name="description" content="A daily reading list of new research and news in plant sciences, biotechnology and agriculture, with an emphasis on crop genomics and the Canadian prairies.">
<link rel="canonical" href="{SITE}"><meta property="og:title" content="The AgBioTech Briefing"><meta property="og:description" content="Daily briefings on plant sciences, biotechnology and agriculture."><meta property="og:type" content="website">
<meta name="theme-color" content="#f8f7f3" media="(prefers-color-scheme: light)"><meta name="theme-color" content="#141412" media="(prefers-color-scheme: dark)">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='6' fill='%231f5638'/%3E%3Cpath d='M16 25c0-7 2-12 8-15-7 0-11 4-12 9-1-3-3-5-6-6 2 3 4 7 4 12z' fill='%23f8f7f3'/%3E%3C/svg%3E">
{INDEX_FONTS}
<script>{INDEX_HEAD_JS}</script>
<style>{INDEX_CSS}</style></head><body>
{body}
<script>{INDEX_THEME_JS}{INDEX_FILTER_JS}</script>
</body></html>"""


def main():
    files = sorted(DATA.glob("briefing_*.json"))
    issues = [json.loads(f.read_text(encoding="utf-8")) for f in files]
    OUT.mkdir(exist_ok=True)
    for idx, data in enumerate(issues):
        no = idx + 1
        def ref(j):
            if 0 <= j < len(issues):
                dj = dt.date.fromisoformat(issues[j]["date"])
                return (f"briefing_{dj:%Y_%m_%d}.html", f"No. {j + 1}, {fmt(dj, False)}")
            return None
        d = dt.date.fromisoformat(data["date"])
        (OUT / f"briefing_{d:%Y_%m_%d}.html").write_text(render_issue(data, no, ref(idx - 1), ref(idx + 1)), encoding="utf-8")
    (ROOT / "index.html").write_text(render_index(issues), encoding="utf-8")
    print(f"rendered {len(issues)} issues and index.html")


if __name__ == "__main__":
    main()
