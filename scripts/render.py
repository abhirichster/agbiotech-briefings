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
    ("immunity", "Immunity", "Disease & Immunity",
     ["resistance", "resistant", "immune", "immunity", "pathogen", "blight", "rust",
      "fungus", "fungal", "effector", "defence", "defense", "disease", "bacteri",
      "virus", "viral", "nematode", "mildew", "wilt", "fusarium", "blackleg", "nlr"]),
    ("cereals", "Cereals", "Cereals",
     ["wheat", "rice", "maize", "corn", "barley", "sorghum", " oat", "cereal",
      "rye", "millet", "hordeum"]),
    ("brassica", "Canola", "Brassica & Canola",
     ["canola", "brassica", "rapeseed", "oilseed rape", "mustard", "cabbage",
      "radish", "blackleg", "clubroot"]),
    ("stress", "Stress", "Drought & Stress",
     ["drought", " heat ", "salt", "saline", " cold ", "frost", "water stress",
      "abiotic", "aluminium", "aluminum", "flood", "climate"]),
    ("policy", "Policy", "Policy & Ag",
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
:root{--bg:#0d1114;--surface:#141a1f;--surface-2:#1a2229;--surface-hover:#202a33;--border:#25303a;--border-strong:#344351;--text:#e9eef2;--text-soft:#b9c5cf;--muted:#8694a2;--accent:#34d399;--accent-soft:rgba(52,211,153,.12);--accent-border:rgba(52,211,153,.35);--warn-bg:rgba(245,158,11,.12);--warn-border:rgba(245,158,11,.42);--warn-text:#fbbf24;--serif:"Newsreader",Georgia,"Times New Roman",serif;--sans:"Inter",-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;--mono:"JetBrains Mono",ui-monospace,SFMono-Regular,Menlo,monospace;--radius-lg:12px;--radius-md:8px;--radius-sm:5px}
[data-theme="light"]{--bg:#f6f7f4;--surface:#fff;--surface-2:#eef1ec;--surface-hover:#e5eae2;--border:#d9dfd7;--border-strong:#bcc6b9;--text:#151c17;--text-soft:#37433b;--muted:#5d6a61;--accent:#0f766e;--accent-soft:rgba(15,118,110,.09);--accent-border:rgba(15,118,110,.32);--warn-bg:#fef3c7;--warn-border:#d97706;--warn-text:#92400e}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--text);font-family:var(--sans);font-size:15px;line-height:1.55;-webkit-font-smoothing:antialiased}
a{color:inherit}
a:focus-visible,button:focus-visible,input:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.app-shell{max-width:1360px;margin:0 auto;padding:24px 28px 72px;display:grid;grid-template-columns:268px minmax(0,1fr);gap:32px;align-items:start}
.rail{position:sticky;top:24px;max-height:calc(100vh - 48px);overflow-y:auto;display:flex;flex-direction:column;gap:18px;padding-right:6px;scrollbar-width:thin;scrollbar-color:var(--border) transparent}
.brand-card{display:flex;flex-direction:column;gap:10px;padding-bottom:16px;border-bottom:1px solid var(--border)}
.brand-top{display:flex;justify-content:space-between;align-items:flex-start;gap:10px}
.brand-title{font-family:var(--serif);font-size:1.45rem;font-weight:600;line-height:1.12;letter-spacing:-.015em;margin:0;text-decoration:none}
.brand-tagline{font-size:.81rem;color:var(--muted);margin:0;line-height:1.4}
.theme-btn{flex-shrink:0;background:var(--surface);border:1px solid var(--border);color:var(--text-soft);border-radius:var(--radius-md);padding:6px 10px;font-family:var(--mono);font-size:.72rem;cursor:pointer;transition:background .15s ease,border-color .15s ease}
.theme-btn:hover{background:var(--surface-hover);border-color:var(--border-strong);color:var(--text)}
.stats-grid{display:grid;grid-template-columns:repeat(2,1fr);gap:8px}
.stat-box{background:var(--surface);border:1px solid var(--border);border-radius:var(--radius-md);padding:9px 11px}
.stat-num{display:block;font-family:var(--mono);font-size:1rem;font-weight:600;color:var(--text);line-height:1.2}
.stat-label{display:block;font-size:.71rem;color:var(--muted);margin-top:2px}
.stat-meta{grid-column:1 / -1;font-family:var(--mono);font-size:.7rem;color:var(--muted);background:var(--surface);border:1px solid var(--border);border-radius:var(--radius-md);padding:7px 11px;display:flex;justify-content:space-between}
.search-wrap{position:relative}
.rail-search{width:100%;background:var(--surface);border:1px solid var(--border);color:var(--text);border-radius:var(--radius-md);padding:9px 32px 9px 12px;font-family:var(--sans);font-size:.84rem;outline:none;transition:border-color .15s ease}
.rail-search::placeholder{color:var(--muted)}
.rail-search:focus{border-color:var(--accent)}
.search-kbd{position:absolute;right:9px;top:50%;transform:translateY(-50%);font-family:var(--mono);font-size:.68rem;color:var(--muted);border:1px solid var(--border);border-radius:4px;padding:1px 5px;pointer-events:none}
.rail-section{display:flex;flex-direction:column;gap:6px}
.rail-heading{font-family:var(--mono);font-size:.68rem;font-weight:600;letter-spacing:.09em;text-transform:uppercase;color:var(--muted);margin:0 0 2px}
.nav-list{display:flex;flex-direction:column;gap:2px}
.rail-btn{display:flex;justify-content:space-between;align-items:center;width:100%;background:transparent;border:1px solid transparent;color:var(--text-soft);padding:6px 10px;border-radius:6px;font-family:var(--sans);font-size:.84rem;text-decoration:none;cursor:pointer;text-align:left;transition:background .12s ease,color .12s ease}
.rail-btn:hover{background:var(--surface);color:var(--text)}
.rail-btn.active{background:var(--accent-soft);border-color:var(--accent-border);color:var(--text);font-weight:500}
.rail-count{font-family:var(--mono);font-size:.72rem;color:var(--muted)}
.rail-btn.active .rail-count{color:var(--accent);font-weight:600}
.rail-about{border-top:1px solid var(--border);padding-top:14px;font-size:.76rem;line-height:1.5;color:var(--muted)}
.rail-about strong{color:var(--text-soft);font-weight:500}
.stage{display:flex;flex-direction:column;gap:32px;min-width:0}
.hero-card{background:var(--surface);border:1px solid var(--border);border-radius:var(--radius-lg);display:grid;grid-template-columns:1.42fr 1fr;overflow:hidden}
.hero-lead{padding:28px 30px;display:flex;flex-direction:column;justify-content:space-between;gap:18px}
.hero-eyebrow{font-family:var(--mono);font-size:.72rem;font-weight:600;letter-spacing:.07em;text-transform:uppercase;color:var(--accent)}
.hero-title{font-family:var(--serif);font-size:clamp(1.55rem,2.2vw,2.05rem);font-weight:600;line-height:1.18;letter-spacing:-.015em;margin:10px 0 12px}
.hero-title a{text-decoration:none}
.hero-title a:hover{color:var(--accent)}
.hero-summary{margin:0;color:var(--text-soft);font-size:.94rem;line-height:1.6}
.hero-metrics{display:flex;flex-wrap:wrap;gap:8px}
.metric-pill{font-family:var(--mono);font-size:.74rem;padding:5px 10px;border-radius:var(--radius-sm);background:var(--surface-2);border:1px solid var(--border);color:var(--text-soft)}
.metric-pill.caveat{background:var(--warn-bg);border-color:var(--warn-border);color:var(--warn-text);font-weight:500}
.hero-actions{display:flex;flex-wrap:wrap;align-items:center;gap:12px;padding-top:4px}
.btn-primary{display:inline-flex;align-items:center;gap:6px;background:var(--accent);color:#07130d;font-family:var(--mono);font-size:.78rem;font-weight:600;letter-spacing:.03em;text-decoration:none;padding:10px 16px;border-radius:var(--radius-md);transition:opacity .15s ease}
[data-theme="light"] .btn-primary{color:#fff}
.btn-primary:hover{opacity:.9}
.btn-ghost{font-family:var(--mono);font-size:.76rem;color:var(--muted);text-decoration:none;padding:9px 12px;border-radius:var(--radius-md);border:1px solid var(--border);transition:border-color .15s ease,color .15s ease}
.btn-ghost:hover{border-color:var(--border-strong);color:var(--text)}
.hero-also{background:var(--surface-2);border-left:1px solid var(--border);padding:24px 24px 20px;display:flex;flex-direction:column;justify-content:space-between;gap:16px}
.also-header{display:flex;justify-content:space-between;align-items:baseline;font-family:var(--mono);font-size:.68rem;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);margin-bottom:12px}
.also-item{border-top:1px solid var(--border);padding-top:12px;margin-top:12px}
.also-item:first-of-type{border-top:none;padding-top:0;margin-top:0}
.also-kicker{display:inline-block;font-family:var(--mono);font-size:.66rem;font-weight:600;letter-spacing:.08em;color:var(--accent);margin-bottom:4px}
.also-item h3{margin:0 0 5px;font-size:.92rem;font-weight:600;line-height:1.35}
.also-item h3 a{text-decoration:none}
.also-item h3 a:hover{color:var(--accent)}
.also-item p{margin:0;font-size:.79rem;color:var(--muted);line-height:1.45}
.also-footer-link{font-family:var(--mono);font-size:.76rem;font-weight:500;color:var(--accent);text-decoration:none;padding-top:12px;border-top:1px solid var(--border)}
.also-footer-link:hover{text-decoration:underline}
.archive-toolbar{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;padding-bottom:12px;border-bottom:1px solid var(--border)}
.archive-title-group{display:flex;align-items:baseline;gap:12px}
.archive-heading{font-family:var(--mono);font-size:.82rem;font-weight:600;letter-spacing:.09em;text-transform:uppercase;margin:0}
.archive-status{font-family:var(--mono);font-size:.76rem;color:var(--muted)}
.toolbar-controls{display:flex;align-items:center;gap:8px}
.view-toggle{display:inline-flex;background:var(--surface);border:1px solid var(--border);border-radius:var(--radius-md);padding:2px}
.view-btn{background:transparent;border:none;color:var(--muted);font-family:var(--mono);font-size:.72rem;padding:5px 10px;border-radius:6px;cursor:pointer}
.view-btn.active{background:var(--surface-2);color:var(--text);font-weight:600}
.clear-btn{background:transparent;border:1px solid var(--border);color:var(--text-soft);font-family:var(--mono);font-size:.72rem;padding:6px 10px;border-radius:var(--radius-md);cursor:pointer}
.clear-btn:hover{border-color:var(--accent);color:var(--accent)}
.clear-btn[hidden]{display:none}
.months-container{display:flex;flex-direction:column;gap:30px;margin-top:20px}
.month-block{scroll-margin-top:24px}
.month-header{display:flex;justify-content:space-between;align-items:baseline;font-family:var(--mono);font-size:.76rem;font-weight:600;letter-spacing:.09em;text-transform:uppercase;color:var(--muted);padding-bottom:8px;margin:0 0 14px;border-bottom:1px solid var(--border)}
.issue-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}
.issue-card{background:var(--surface);border:1px solid var(--border);border-radius:10px;padding:16px 18px;text-decoration:none;display:flex;flex-direction:column;justify-content:space-between;gap:12px;transition:border-color .15s ease,background .15s ease,transform .15s ease}
.issue-card:hover{border-color:var(--accent);background:var(--surface-hover);transform:translateY(-1px)}
.issue-meta{display:flex;justify-content:space-between;align-items:center;font-family:var(--mono);font-size:.72rem;color:var(--muted)}
.issue-num{color:var(--accent);font-weight:600}
.issue-headline{font-family:var(--serif);font-size:1.08rem;font-weight:500;line-height:1.32;margin:0;color:var(--text)}
.issue-footer{display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap}
.tag-row{display:flex;flex-wrap:wrap;gap:5px}
.tag{font-family:var(--mono);font-size:.67rem;color:var(--text-soft);background:var(--surface-2);border:1px solid var(--border);padding:2px 7px;border-radius:4px}
.item-count{font-family:var(--mono);font-size:.71rem;color:var(--muted);margin-left:auto;white-space:nowrap}
.months-container.compact-view .issue-grid{grid-template-columns:1fr;gap:6px}
.months-container.compact-view .issue-card{flex-direction:row;align-items:center;padding:11px 15px;gap:16px}
.months-container.compact-view .issue-meta{flex-direction:column;align-items:flex-start;min-width:96px;flex-shrink:0}
.months-container.compact-view .issue-headline{font-size:.98rem;flex:1}
.months-container.compact-view .issue-footer{flex-shrink:0;justify-content:flex-end}
.empty-state{background:var(--surface);border:1px dashed var(--border-strong);border-radius:var(--radius-lg);padding:36px 24px;text-align:center;color:var(--muted)}
.empty-state p{margin:0 0 14px}
@media (max-width:1024px){
 .app-shell{grid-template-columns:1fr;gap:24px;padding:18px 18px 56px}
 .rail{position:static;max-height:none;overflow:visible;padding-right:0}
 .nav-list{flex-direction:row;flex-wrap:wrap;gap:6px}
 .rail-btn{width:auto;background:var(--surface);border-color:var(--border);gap:8px}
 .hero-card{grid-template-columns:1fr}
 .hero-also{border-left:none;border-top:1px solid var(--border)}
}
@media (max-width:680px){
 .issue-grid{grid-template-columns:1fr}
 .months-container.compact-view .issue-card{flex-direction:column;align-items:flex-start}
 .months-container.compact-view .issue-footer{width:100%;justify-content:space-between}
}
@media (prefers-reduced-motion:reduce){*{transition:none!important}}
"""

INDEX_FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
               '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
               '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500;600&family=Newsreader:ital,opsz,wght@0,6..72,500;0,6..72,600;1,6..72,400&display=swap" rel="stylesheet">')

INDEX_HEAD_JS = r"""
(function(){try{var s=localStorage.getItem('abt-theme');var t=s||(window.matchMedia('(prefers-color-scheme: light)').matches?'light':'dark');document.documentElement.setAttribute('data-theme',t)}catch(e){}})();
"""

INDEX_APP_JS = r"""
const ISSUES = __ISSUES__;
const TOPICS = __TOPICS__;
const issueUrl = (issue) => `briefings/briefing_${issue.iso.replaceAll("-", "_")}.html`;
const state = {topic: "All", query: "", view: "grid"};

const topicListEl = document.getElementById("topicList");
const monthJumpEl = document.getElementById("monthJumpList");
const monthsContainerEl = document.getElementById("monthsContainer");
const archiveStatusEl = document.getElementById("archiveStatus");
const searchInputEl = document.getElementById("searchInput");
const clearFiltersEl = document.getElementById("clearFilters");
const themeToggleEl = document.getElementById("themeToggle");

function applyTheme(theme){
  document.documentElement.setAttribute("data-theme", theme);
  themeToggleEl.textContent = theme === "dark" ? "☀ Light" : "☾ Dark";
  try{localStorage.setItem("abt-theme", theme)}catch(e){}
}
applyTheme(document.documentElement.getAttribute("data-theme") || "dark");
themeToggleEl.addEventListener("click", () => {
  applyTheme(document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark");
});

function escapeHtml(str){
  return String(str).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;");
}

function getFilteredIssues(){
  const topicObj = TOPICS.find((t) => t.key === state.topic);
  const q = state.query.trim().toLowerCase();
  return ISSUES.filter((issue) => {
    const matchesTopic = !topicObj || !topicObj.tag || issue.tags.includes(topicObj.tag);
    if (!matchesTopic) return false;
    if (!q) return true;
    const haystack = `no ${issue.no} ${issue.date} ${issue.month} ${issue.title} ${issue.tags.join(" ")}`.toLowerCase();
    return haystack.includes(q);
  });
}

function renderTopics(){
  topicListEl.innerHTML = TOPICS.map((topic) => {
    const count = topic.tag ? ISSUES.filter((i) => i.tags.includes(topic.tag)).length : ISSUES.length;
    const activeClass = state.topic === topic.key ? " active" : "";
    return `<button class="rail-btn${activeClass}" type="button" data-topic="${escapeHtml(topic.key)}"><span>${escapeHtml(topic.label)}</span><span class="rail-count">${count}</span></button>`;
  }).join("");
}

function renderArchive(){
  const filtered = getFilteredIssues();
  const hasFilters = state.topic !== "All" || state.query.trim() !== "";
  clearFiltersEl.hidden = !hasFilters;
  archiveStatusEl.textContent = `${filtered.length} of ${ISSUES.length} issues`;

  const groups = [];
  const seen = new Map();
  for (const issue of filtered){
    if (!seen.has(issue.monthId)){
      const group = {id: issue.monthId, label: issue.month, issues: []};
      seen.set(issue.monthId, group);
      groups.push(group);
    }
    seen.get(issue.monthId).issues.push(issue);
  }

  monthJumpEl.innerHTML = groups.length
    ? groups.map((g) => `<a class="rail-btn" href="#${g.id}"><span>${escapeHtml(g.label)}</span><span class="rail-count">${g.issues.length}</span></a>`).join("")
    : `<span class="rail-count" style="padding:6px 10px">No matching months</span>`;

  if (!groups.length){
    monthsContainerEl.innerHTML = `<div class="empty-state"><p>No issues match <strong>${escapeHtml(state.query || state.topic)}</strong>.</p><button class="clear-btn" type="button" id="emptyReset">Reset search &amp; topic</button></div>`;
    document.getElementById("emptyReset").addEventListener("click", resetFilters);
    return;
  }

  monthsContainerEl.innerHTML = groups.map((group) => `<section id="${group.id}" class="month-block"><div class="month-header"><span>${escapeHtml(group.label)}</span><span>${group.issues.length} ${group.issues.length === 1 ? "issue" : "issues"}</span></div><div class="issue-grid">${group.issues.map((issue) => `<a class="issue-card" href="${issueUrl(issue)}"><div class="issue-meta"><span class="issue-num">NO. ${issue.no}</span><span>${escapeHtml(issue.date)}</span></div><h3 class="issue-headline">${issue.html}</h3><div class="issue-footer"><div class="tag-row">${issue.tags.map((t) => `<span class="tag">${escapeHtml(t)}</span>`).join("")}</div><span class="item-count">${issue.items} items →</span></div></a>`).join("")}</div></section>`).join("");
}

function resetFilters(){
  state.topic = "All";
  state.query = "";
  searchInputEl.value = "";
  renderTopics();
  renderArchive();
}

topicListEl.addEventListener("click", (e) => {
  const btn = e.target.closest("[data-topic]");
  if (!btn) return;
  state.topic = btn.dataset.topic;
  renderTopics();
  renderArchive();
});
searchInputEl.addEventListener("input", (e) => {state.query = e.target.value; renderArchive()});
clearFiltersEl.addEventListener("click", resetFilters);
document.querySelectorAll(".view-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    state.view = btn.dataset.view;
    document.querySelectorAll(".view-btn").forEach((b) => b.classList.toggle("active", b === btn));
    monthsContainerEl.classList.toggle("compact-view", state.view === "compact");
    try{localStorage.setItem("abt-view", state.view)}catch(e){}
  });
});
try{
  const savedView = localStorage.getItem("abt-view");
  if (savedView === "compact") document.querySelector('.view-btn[data-view="compact"]').click();
}catch(e){}
document.addEventListener("keydown", (e) => {
  if (e.key === "/" && document.activeElement !== searchInputEl){
    e.preventDefault();
    searchInputEl.focus();
  } else if (e.key === "Escape" && document.activeElement === searchInputEl){
    searchInputEl.value = "";
    state.query = "";
    searchInputEl.blur();
    renderArchive();
  }
});
renderTopics();
renderArchive();
"""


def month_slug(d):
    return d.strftime("%b-%Y").lower()


def issue_card(no, di, issue, labels):
    tags = "".join(f'<span class="tag">{html.escape(t)}</span>' for t in labels)
    n = sum(len(v) for v in issue["sections"].values())
    return (f'<a class="issue-card" href="briefings/briefing_{di:%Y_%m_%d}.html">'
            f'<div class="issue-meta"><span class="issue-num">NO. {no}</span><span>{di:%a %-d %b}</span></div>'
            f'<h3 class="issue-headline">{issue["lead"]["title"]}</h3>'
            f'<div class="issue-footer"><div class="tag-row">{tags}</div>'
            f'<span class="item-count">{n} items &#8594;</span></div></a>')


def render_index(issues):
    latest = issues[-1]
    d = dt.date.fromisoformat(latest["date"])
    first = dt.date.fromisoformat(issues[0]["date"])
    total_items = sum(sum(len(v) for v in i["sections"].values()) for i in issues)
    latest_items = sum(len(v) for v in latest["sections"].values())
    mins = max(1, round(words(latest) / 230))
    lp = f"briefings/briefing_{d:%Y_%m_%d}.html"

    # Newest first, grouped by month.
    ordered = list(reversed(list(enumerate(issues, 1))))
    rows, groups = [], []
    for no, issue in ordered:
        di = dt.date.fromisoformat(issue["date"])
        keys, labels = issue_tags(issue)
        rows.append({
            "no": no,
            "date": f"{di:%a %-d %b}",
            "iso": issue["date"],
            "month": di.strftime("%B %Y"),
            "monthId": month_slug(di),
            "items": sum(len(v) for v in issue["sections"].values()),
            "tags": labels,
            "title": plain(issue["lead"]["title"]),
            "html": issue["lead"]["title"],
        })
        if not groups or groups[-1]["id"] != month_slug(di):
            groups.append({"id": month_slug(di), "label": di.strftime("%B %Y"), "cards": [], "n": 0})
        groups[-1]["cards"].append(issue_card(no, di, issue, labels))
        groups[-1]["n"] += 1

    topics = [{"key": "All", "label": "All Issues", "tag": None}]
    for _key, short, chip, _kw in TAG_RULES:
        topics.append({"key": chip, "label": chip, "tag": short})

    counts = {t["tag"]: sum(1 for r in rows if t["tag"] in r["tags"]) for t in topics if t["tag"]}
    topic_html = ""
    for t in topics:
        n = len(rows) if t["tag"] is None else counts[t["tag"]]
        active = " active" if t["key"] == "All" else ""
        topic_html += (f'<button class="rail-btn{active}" type="button" data-topic="{html.escape(t["key"], quote=True)}">'
                       f'<span>{html.escape(t["label"])}</span><span class="rail-count">{n}</span></button>')

    jump_html = "".join(f'<a class="rail-btn" href="#{g["id"]}"><span>{g["label"]}</span>'
                        f'<span class="rail-count">{g["n"]}</span></a>' for g in groups)

    months_html = "".join(
        f'<section id="{g["id"]}" class="month-block"><div class="month-header"><span>{g["label"]}</span>'
        f'<span>{g["n"]} {"issue" if g["n"] == 1 else "issues"}</span></div>'
        f'<div class="issue-grid">{"".join(g["cards"])}</div></section>' for g in groups)

    metrics = ""
    for p in latest["lead"].get("pills", []):
        if isinstance(p, dict):
            text, kind = p.get("text", ""), p.get("kind", "plain")
        else:
            text, kind = p, "plain"
        cls = "metric-pill caveat" if kind == "warn" else "metric-pill"
        metrics += f'<span class="{cls}">{text}</span>'
    metrics_html = f'<div class="hero-metrics">{metrics}</div>' if metrics else ""

    also = ""
    for k, name, _sub in SECTIONS:
        its = latest["sections"].get(k, [])
        if not its:
            continue
        top = its[0]
        also += (f'<article class="also-item"><span class="also-kicker">{name.upper()}</span>'
                 f'<h3><a href="{lp}">{top["title"]}</a></h3>'
                 f'<p>{clip(top["summary"], 150)}</p></article>')

    data_js = (INDEX_APP_JS
               .replace("__ISSUES__", json.dumps(rows, ensure_ascii=False).replace("</", "<\\/"))
               .replace("__TOPICS__", json.dumps(topics, ensure_ascii=False).replace("</", "<\\/")))

    body = f"""<div class="app-shell">
  <aside class="rail" aria-label="Briefing navigation and filters">
    <div class="brand-card">
      <div class="brand-top">
        <a href="index.html" class="brand-title">The AgBioTech Briefing</a>
        <button id="themeToggle" class="theme-btn" type="button" aria-label="Toggle color theme">&#9728; Light</button>
      </div>
      <p class="brand-tagline">Plant sciences, biotechnology and agriculture, read daily</p>
    </div>
    <div class="stats-grid" aria-label="Archive statistics">
      <div class="stat-box"><span class="stat-num">{len(issues)}</span><span class="stat-label">Issues published</span></div>
      <div class="stat-box"><span class="stat-num">{total_items}</span><span class="stat-label">Items reviewed</span></div>
      <div class="stat-meta"><span>Daily &middot; 9:00 CST</span><span>Since {fmt(first, False)}</span></div>
    </div>
    <div class="search-wrap">
      <input id="searchInput" class="rail-search" type="search" placeholder="Filter by crop, gene, or topic&hellip;" autocomplete="off" aria-label="Filter issues by crop, gene, or topic">
      <span class="search-kbd" aria-hidden="true">/</span>
    </div>
    <nav class="rail-section" aria-label="Topic filters">
      <h2 class="rail-heading">Topics</h2>
      <div id="topicList" class="nav-list">{topic_html}</div>
    </nav>
    <nav class="rail-section" aria-label="Jump to month">
      <h2 class="rail-heading">Archive Jump</h2>
      <div id="monthJumpList" class="nav-list">{jump_html}</div>
    </nav>
    <footer id="about" class="rail-about"><strong>About:</strong> A daily reading list of new research and news in plant sciences, biotechnology and agriculture, with an emphasis on crop genomics and the Canadian prairies. Each source is opened and dated when compiled; summaries flag preprints, company-reported figures and model-system limits. Compiled automatically by Claude.</footer>
  </aside>
  <main class="stage">
    <section class="hero-card" aria-label="Latest issue">
      <div class="hero-lead">
        <div>
          <div class="hero-eyebrow">Latest Issue &middot; No. {len(issues)} &middot; {d:%a %-d %b %Y} &middot; {latest_items} items &middot; {mins} min read</div>
          <h1 class="hero-title"><a href="{lp}">{latest['lead']['title']}</a></h1>
          <p class="hero-summary">{clip(latest['lead']['summary'], 320)}</p>
        </div>
        {metrics_html}
        <div class="hero-actions">
          <a class="btn-primary" href="{lp}">Read Issue No. {len(issues)} &#8594;</a>
          <a class="btn-ghost" href="#archive">Browse {len(issues)} past issues &#8595;</a>
        </div>
      </div>
      <div class="hero-also">
        <div>
          <div class="also-header"><span>Also in Issue No. {len(issues)}</span><span>{len(SECTIONS)} Sections</span></div>
          {also}
        </div>
        <a class="also-footer-link" href="{lp}">See all {latest_items} items in Issue No. {len(issues)} &#8594;</a>
      </div>
    </section>
    <section id="archive" aria-label="Past issues archive">
      <div class="archive-toolbar">
        <div class="archive-title-group">
          <h2 class="archive-heading">Archive</h2>
          <span id="archiveStatus" class="archive-status">{len(issues)} of {len(issues)} issues</span>
        </div>
        <div class="toolbar-controls">
          <button id="clearFilters" class="clear-btn" type="button" hidden>Clear filters</button>
          <div class="view-toggle" role="group" aria-label="Archive layout">
            <button class="view-btn active" type="button" data-view="grid">Grid</button>
            <button class="view-btn" type="button" data-view="compact">Compact</button>
          </div>
        </div>
      </div>
      <div id="monthsContainer" class="months-container">{months_html}</div>
    </section>
  </main>
</div>"""

    return f"""<!doctype html>
<html lang="en" data-theme="dark"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>The AgBioTech Briefing &mdash; Plant sciences, biotechnology and agriculture, read daily</title>
<meta name="description" content="A daily reading list of new research and news in plant sciences, biotechnology and agriculture, with an emphasis on crop genomics and the Canadian prairies.">
<link rel="canonical" href="{SITE}"><meta property="og:title" content="The AgBioTech Briefing"><meta property="og:description" content="Daily briefings on plant sciences, biotechnology and agriculture."><meta property="og:type" content="website">
<meta name="theme-color" content="#f6f7f4" media="(prefers-color-scheme: light)"><meta name="theme-color" content="#0d1114" media="(prefers-color-scheme: dark)">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='6' fill='%2334d399'/%3E%3Cpath d='M16 25c0-7 2-12 8-15-7 0-11 4-12 9-1-3-3-5-6-6 2 3 4 7 4 12z' fill='%230d1114'/%3E%3C/svg%3E">
{INDEX_FONTS}
<script>{INDEX_HEAD_JS}</script>
<style>{INDEX_CSS}</style></head><body>
{body}
<script>{data_js}</script>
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
