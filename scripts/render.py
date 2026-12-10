"""Render every data/briefing_YYYY_MM_DD.json into briefings/*.html and rebuild index.html.

Usage: python3 scripts/render.py

One design system for the whole site: tokens and the shared shell live in CSS_BASE,
with CSS_INDEX for the archive landing page and CSS_ISSUE for a daily briefing.
Pages are self-contained (inline CSS and JS); only the web fonts are fetched.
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
    ("methods", "New Methods", "Tools, protocols, software and phenotyping"),
    ("seed", "Seed Technology", "Seed biology, treatments, quality and the seed trade"),
    ("diagnostics", "Disease Diagnostics", "Detecting, identifying and tracking plant pathogens"),
]

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;0,6..72,600;1,6..72,400;1,6..72,500&display=swap" rel="stylesheet">')

CSS_BASE = r"""
:root{--paper:#faf9f6;--surface:#fff;--surface-2:#f4f3ee;--border:#e5e4de;--border-hover:rgba(22,25,23,.4);--ink:#161917;--muted:#525a55;--accent:#133c2b;--accent-hover:#0e2e21;--accent-on:#fff;--accent-soft:rgba(19,60,43,.08);--leaf:#1e7a50;--leaf-soft:rgba(30,122,80,.1);--wheat:#b87d24;--wheat-soft:rgba(184,125,36,.12);--shadow:0 1px 2px rgba(22,25,23,.05);--shadow-md:0 4px 14px rgba(22,25,23,.07);--serif:"Newsreader",Georgia,serif;--sans:"Inter",system-ui,-apple-system,sans-serif;--mono:"JetBrains Mono",ui-monospace,SFMono-Regular,Menlo,monospace;--r-sm:6px;--r-md:8px;--r-lg:12px;--r-xl:16px}
[data-theme="dark"]{--paper:#111412;--surface:#181c19;--surface-2:#1e231f;--border:#272d29;--border-hover:rgba(236,236,232,.4);--ink:#ecece8;--muted:#99a29c;--accent:#2ea06b;--accent-hover:#36b87b;--accent-on:#07130d;--accent-soft:rgba(46,160,107,.15);--leaf:#2ea06b;--leaf-soft:rgba(46,160,107,.15);--wheat:#d49b3e;--wheat-soft:rgba(212,155,62,.15);--shadow:0 1px 2px rgba(0,0,0,.3);--shadow-md:0 4px 14px rgba(0,0,0,.35)}
*,*::before,*::after{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;min-height:100vh;display:flex;flex-direction:column;background:var(--paper);color:var(--ink);font-family:var(--sans);font-size:15px;line-height:1.55;-webkit-font-smoothing:antialiased;font-feature-settings:"cv02","cv03","cv04","cv11";transition:background .2s ease,color .2s ease}
a{color:inherit}
::selection{background:var(--leaf-soft);color:var(--accent)}
a:focus-visible,button:focus-visible,input:focus-visible{outline:2px solid var(--leaf);outline-offset:2px;border-radius:3px}
.wrap{max-width:1152px;margin:0 auto;padding:0 16px;width:100%}
@media (min-width:640px){.wrap{padding:0 24px}}
@media (min-width:1024px){.wrap{padding:0 32px}}
.mono{font-family:var(--mono)}
.site-header{position:sticky;top:0;z-index:40;background:color-mix(in srgb,var(--paper) 90%,transparent);backdrop-filter:blur(12px);-webkit-backdrop-filter:blur(12px);border-bottom:1px solid var(--border)}
.nav-inner{display:flex;align-items:center;justify-content:space-between;height:64px;gap:16px}
.brand{display:flex;align-items:center;gap:12px;text-decoration:none;flex-shrink:0}
.brand-mark{width:36px;height:36px;border-radius:var(--r-md);background:var(--accent);color:var(--accent-on);display:grid;place-items:center;box-shadow:var(--shadow);transition:background .15s ease;flex-shrink:0}
.brand:hover .brand-mark{background:var(--leaf)}
.brand-mark svg{width:20px;height:20px}
.brand-text{display:flex;flex-direction:column;line-height:1.1;min-width:0}
.brand-name{font-family:var(--serif);font-size:1.05rem;font-weight:600;letter-spacing:-.01em;white-space:nowrap}
.brand-sub{font-family:var(--mono);font-size:.63rem;letter-spacing:.1em;text-transform:uppercase;color:var(--muted);white-space:nowrap}
.nav-links{display:none;align-items:center;gap:28px;font-size:.875rem;font-weight:500;color:var(--muted)}
@media (min-width:860px){.nav-links{display:flex}}
.nav-links a{text-decoration:none;transition:color .15s ease}
.nav-links a:hover{color:var(--ink)}
.header-actions{display:flex;align-items:center;gap:8px}
.icon-btn{display:inline-grid;place-items:center;width:36px;height:36px;border-radius:var(--r-md);border:1px solid var(--border);background:var(--surface);color:var(--muted);cursor:pointer;transition:border-color .15s ease,color .15s ease}
.icon-btn:hover{border-color:var(--border-hover);color:var(--ink)}
.icon-btn svg{width:17px;height:17px}
.menu-btn{display:inline-grid}
@media (min-width:860px){.menu-btn{display:none}}
.icon-sun{display:none}
[data-theme="dark"] .icon-sun{display:block}
[data-theme="dark"] .icon-moon{display:none}
.mobile-menu{display:none;flex-direction:column;gap:2px;padding:8px 0 14px;border-top:1px solid var(--border)}
.mobile-menu.open{display:flex}
@media (min-width:860px){.mobile-menu.open{display:none}}
.mobile-menu a{padding:10px 12px;border-radius:var(--r-md);text-decoration:none;font-size:.9rem;font-weight:500;color:var(--muted)}
.mobile-menu a:hover{background:var(--surface);color:var(--ink)}
.btn{display:inline-flex;align-items:center;gap:8px;padding:10px 20px;border-radius:var(--r-md);background:var(--accent);color:var(--accent-on);font-size:.875rem;font-weight:500;text-decoration:none;border:none;cursor:pointer;box-shadow:var(--shadow);transition:background .15s ease}
.btn:hover{background:var(--accent-hover)}
.btn svg{width:16px;height:16px}
.btn-outline{display:inline-flex;align-items:center;justify-content:center;gap:8px;width:100%;padding:10px 16px;border-radius:var(--r-md);border:1px solid var(--border);background:transparent;color:var(--ink);font-size:.875rem;font-weight:500;text-decoration:none;cursor:pointer;transition:border-color .15s ease,color .15s ease}
.btn-outline:hover{border-color:var(--accent);color:var(--accent)}
.btn-outline svg{width:16px;height:16px}
.card{background:var(--surface);border:1px solid var(--border);border-radius:var(--r-lg);box-shadow:var(--shadow)}
.chip-issue{font-family:var(--mono);font-size:.7rem;font-weight:600;letter-spacing:.06em;text-transform:uppercase;color:var(--wheat);background:var(--wheat-soft);padding:4px 10px;border-radius:var(--r-sm)}
.chip-cat{font-size:.72rem;font-weight:500;color:var(--accent);background:var(--accent-soft);padding:4px 10px;border-radius:999px}
[data-theme="dark"] .chip-cat{color:var(--leaf)}
.chip-time{font-family:var(--mono);font-size:.72rem;color:var(--muted);margin-left:auto}
.meta-row{display:flex;flex-wrap:wrap;align-items:center;gap:10px;margin-bottom:18px}
.foot-note{display:flex;align-items:center;gap:8px;font-family:var(--mono);font-size:.72rem;color:var(--muted)}
.dot{width:8px;height:8px;border-radius:50%;background:var(--leaf);flex-shrink:0}
.sec-head{display:flex;flex-wrap:wrap;align-items:flex-end;justify-content:space-between;gap:16px;margin-bottom:28px}
.sec-title{font-family:var(--serif);font-size:clamp(1.65rem,3vw,2.1rem);font-weight:500;letter-spacing:-.02em;margin:0}
.sec-sub{margin:6px 0 0;font-size:.9rem;color:var(--muted);max-width:60ch}
.count-badge{font-family:var(--mono);font-size:.72rem;font-weight:500;padding:4px 10px;border-radius:999px;background:var(--surface);border:1px solid var(--border);color:var(--muted);white-space:nowrap}
.site-footer{margin-top:auto;border-top:1px solid var(--border);background:var(--surface)}
.footer-grid{display:grid;grid-template-columns:1fr;gap:28px;padding:48px 0}
@media (min-width:768px){.footer-grid{grid-template-columns:1.6fr 1fr 1fr}}
.footer-brand{display:flex;align-items:center;gap:10px;margin-bottom:12px}
.footer-brand span{font-family:var(--serif);font-size:1.1rem;font-weight:600}
.footer-about{margin:0;font-size:.85rem;line-height:1.65;color:var(--muted);max-width:56ch}
.footer-h{font-family:var(--mono);font-size:.68rem;font-weight:600;letter-spacing:.1em;text-transform:uppercase;color:var(--ink);margin:0 0 12px}
.footer-list{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:8px;font-size:.85rem;color:var(--muted)}
.footer-list a{text-decoration:none}
.footer-list a:hover{color:var(--accent)}
.footer-bar{border-top:1px solid var(--border);padding:18px 0;display:flex;flex-wrap:wrap;gap:8px 20px;justify-content:space-between;font-family:var(--mono);font-size:.72rem;color:var(--muted)}
@media (prefers-reduced-motion:reduce){*{transition:none!important;scroll-behavior:auto}}
"""

CSS_INDEX = r"""
.hero{display:grid;grid-template-columns:1fr;gap:28px;padding:40px 0 48px;border-bottom:1px solid var(--border)}
@media (min-width:1024px){.hero{grid-template-columns:2fr 1fr;gap:36px;align-items:stretch}}
.feature{padding:28px;display:flex;flex-direction:column;justify-content:space-between}
@media (min-width:640px){.feature{padding:34px}}
.feature-title{font-family:var(--serif);font-size:clamp(1.75rem,3.6vw,2.6rem);font-weight:500;line-height:1.15;letter-spacing:-.02em;margin:0 0 18px}
.feature-title a{text-decoration:none}
.feature-title a:hover{color:var(--accent)}
.feature-summary{font-size:1.02rem;line-height:1.65;color:var(--muted);margin:0 0 28px;max-width:62ch}
.feature-foot{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:14px;padding-top:22px;border-top:1px solid var(--border)}
.signals{padding:24px;display:flex;flex-direction:column;justify-content:space-between}
.signals-head{display:flex;align-items:center;justify-content:space-between;gap:10px;padding-bottom:14px;margin-bottom:18px;border-bottom:1px solid var(--border)}
.signals-head h2{font-family:var(--mono);font-size:.72rem;font-weight:600;letter-spacing:.12em;text-transform:uppercase;margin:0}
.signals-head span{font-family:var(--mono);font-size:.68rem;color:var(--muted)}
.signal-list{list-style:none;margin:0;padding:0;display:flex;flex-direction:column}
.signal{padding:16px 0;border-top:1px solid var(--border)}
.signal:first-child{border-top:none;padding-top:0}
.sig-tags{display:flex;align-items:center;gap:8px;margin-bottom:6px;flex-wrap:wrap}
.sig-tag{font-family:var(--mono);font-size:.63rem;font-weight:600;padding:2px 6px;border-radius:4px;background:var(--leaf-soft);color:var(--leaf);text-transform:uppercase;letter-spacing:.04em}
.sig-tag.wheat{background:var(--wheat-soft);color:var(--wheat)}
.sig-tag.neutral{background:var(--surface-2);color:var(--muted)}
.signal p{margin:0;font-size:.86rem;line-height:1.5}
.signals-foot{padding-top:20px;margin-top:20px;border-top:1px solid var(--border)}
.archive{padding:48px 0;scroll-margin-top:72px}
.toolbar{display:flex;flex-direction:column;gap:14px;padding:16px;margin-bottom:28px}
@media (min-width:1024px){.toolbar{flex-direction:row;align-items:center}}
.search-field{position:relative;flex-grow:1;max-width:none}
@media (min-width:1024px){.search-field{max-width:340px}}
.search-field svg{position:absolute;left:13px;top:50%;transform:translateY(-50%);width:16px;height:16px;color:var(--muted);pointer-events:none}
.search-field input{width:100%;padding:9px 14px 9px 38px;font-family:var(--sans);font-size:.875rem;border-radius:var(--r-md);border:1px solid var(--border);background:var(--paper);color:var(--ink);outline:none;transition:border-color .15s ease,box-shadow .15s ease}
.search-field input::placeholder{color:var(--muted)}
.search-field input:focus{border-color:var(--leaf);box-shadow:0 0 0 3px var(--leaf-soft)}
.pills{display:flex;flex-wrap:wrap;gap:8px}
.pill{font-size:.78rem;font-weight:500;padding:6px 12px;border-radius:999px;border:1px solid var(--border);background:var(--paper);color:var(--muted);cursor:pointer;transition:all .15s ease;font-family:var(--sans)}
.pill:hover{border-color:var(--border-hover);color:var(--ink)}
.pill.active{background:var(--accent);border-color:var(--accent);color:var(--accent-on)}
.pill .n{font-family:var(--mono);font-size:.7rem;opacity:.75;margin-left:5px}
.controls{display:flex;align-items:center;gap:8px;flex-shrink:0}
.sort-btn{display:inline-flex;align-items:center;gap:6px;padding:8px 12px;border-radius:var(--r-md);border:1px solid var(--border);background:var(--surface);color:var(--ink);font-family:var(--mono);font-size:.74rem;font-weight:500;cursor:pointer;transition:border-color .15s ease}
.sort-btn:hover{border-color:var(--border-hover)}
.sort-btn svg{width:14px;height:14px}
.viewswitch{display:inline-flex;padding:2px;border-radius:var(--r-md);border:1px solid var(--border);background:var(--surface)}
.vbtn{display:inline-flex;align-items:center;gap:6px;padding:6px 10px;border-radius:var(--r-sm);border:none;background:transparent;color:var(--muted);font-family:var(--sans);font-size:.76rem;font-weight:500;cursor:pointer;transition:all .15s ease}
.vbtn svg{width:14px;height:14px}
.vbtn span{display:none}
@media (min-width:640px){.vbtn span{display:inline}}
.vbtn.active{background:var(--accent);color:var(--accent-on)}
.month-group{margin-bottom:34px;scroll-margin-top:84px}
.month-head{display:flex;align-items:baseline;justify-content:space-between;gap:12px;font-family:var(--mono);font-size:.72rem;font-weight:600;letter-spacing:.1em;text-transform:uppercase;color:var(--muted);padding-bottom:8px;margin-bottom:14px;border-bottom:1px solid var(--border)}
.issues{display:grid;gap:12px;grid-template-columns:1fr}
.grid-view .issues{gap:14px}
@media (min-width:768px){.grid-view .issues{grid-template-columns:repeat(2,minmax(0,1fr))}}
.issue{display:flex;flex-direction:column;gap:12px;padding:18px 20px;background:var(--surface);border:1px solid var(--border);border-radius:var(--r-lg);text-decoration:none;box-shadow:var(--shadow);transition:border-color .15s ease,transform .15s ease,box-shadow .15s ease}
.issue:hover{border-color:var(--leaf);transform:translateY(-1px);box-shadow:var(--shadow-md)}
.issue-top{display:flex;align-items:center;gap:10px;font-family:var(--mono);font-size:.72rem;color:var(--muted)}
.issue-no{color:var(--accent);font-weight:600}
[data-theme="dark"] .issue-no{color:var(--leaf)}
.issue-date{margin-left:auto}
.issue-title{font-family:var(--serif);font-size:1.1rem;font-weight:500;line-height:1.32;margin:0;color:var(--ink)}
.issue-bot{display:flex;flex-wrap:wrap;align-items:center;gap:8px}
.tag{font-family:var(--mono);font-size:.67rem;color:var(--muted);background:var(--surface-2);border:1px solid var(--border);padding:2px 7px;border-radius:4px}
.issue-count{font-family:var(--mono);font-size:.71rem;color:var(--muted);margin-left:auto;white-space:nowrap}
.list-view .issue{flex-direction:row;align-items:center;gap:18px;padding:14px 18px}
.list-view .issue-top{flex-direction:column;align-items:flex-start;gap:2px;min-width:108px;flex-shrink:0}
.list-view .issue-date{margin-left:0}
.list-view .issue-title{flex:1;font-size:1.02rem}
.list-view .issue-bot{flex-shrink:0;justify-content:flex-end}
.list-view .issue-count{margin-left:0}
@media (max-width:680px){.list-view .issue{flex-direction:column;align-items:flex-start;gap:10px}.list-view .issue-top{flex-direction:row;align-items:center;width:100%}.list-view .issue-date{margin-left:auto}.list-view .issue-bot{width:100%}}
.empty{display:none;text-align:center;padding:64px 24px;background:var(--surface);border:1px solid var(--border);border-radius:var(--r-lg)}
.empty.show{display:block}
.empty-icon{width:48px;height:48px;border-radius:50%;background:var(--paper);border:1px solid var(--border);display:grid;place-items:center;margin:0 auto 16px;color:var(--muted)}
.empty-icon svg{width:20px;height:20px}
.empty h3{font-family:var(--serif);font-size:1.25rem;font-weight:500;margin:0 0 6px}
.empty p{font-size:.875rem;color:var(--muted);margin:0 0 20px}
.pillars{padding:0 0 64px;scroll-margin-top:80px}
.pillar-grid{display:grid;grid-template-columns:1fr;gap:14px}
@media (min-width:640px){.pillar-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (min-width:1024px){.pillar-grid{grid-template-columns:repeat(3,minmax(0,1fr))}}
.pillar{text-align:left;padding:20px;border-radius:var(--r-lg);background:var(--surface);border:1px solid var(--border);cursor:pointer;transition:border-color .15s ease;font-family:var(--sans)}
.pillar:hover{border-color:var(--leaf)}
.pillar-kicker{display:block;font-family:var(--mono);font-size:.68rem;color:var(--wheat);margin-bottom:8px;letter-spacing:.06em}
.pillar h3{font-family:var(--serif);font-size:1.1rem;font-weight:500;margin:0;transition:color .15s ease}
.pillar:hover h3{color:var(--accent)}
[data-theme="dark"] .pillar:hover h3{color:var(--leaf)}
.pillar p{font-size:.78rem;color:var(--muted);margin:6px 0 0;line-height:1.55}
.pillar-n{font-family:var(--mono);font-size:.7rem;color:var(--muted);margin-top:10px;display:block}
"""

CSS_ISSUE = r"""
.issue-hero{padding:40px 0 36px;border-bottom:1px solid var(--border)}
.lead-card{padding:28px}
@media (min-width:640px){.lead-card{padding:34px}}
.lead-title{font-family:var(--serif);font-size:clamp(1.7rem,3.4vw,2.5rem);font-weight:500;line-height:1.16;letter-spacing:-.02em;margin:0 0 18px}
.lead-title a{text-decoration:none}
.lead-title a:hover{color:var(--accent)}
.lead-summary{font-size:1.02rem;line-height:1.68;color:var(--muted);margin:0 0 26px;max-width:76ch}
.lead-metrics{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:26px}
.metric{font-family:var(--mono);font-size:.74rem;padding:5px 10px;border-radius:var(--r-sm);background:var(--surface-2);border:1px solid var(--border);color:var(--muted)}
.metric.caveat{background:var(--wheat-soft);border-color:var(--wheat);color:var(--wheat);font-weight:500}
.lead-foot{display:flex;flex-wrap:wrap;align-items:center;gap:14px;padding-top:22px;border-top:1px solid var(--border)}
.notes{padding:40px 0 8px}
.notes-grid{display:grid;grid-template-columns:1fr;gap:14px}
@media (min-width:900px){.notes-grid{grid-template-columns:repeat(3,minmax(0,1fr))}}
.note{padding:20px;background:var(--surface);border:1px solid var(--border);border-radius:var(--r-lg);box-shadow:var(--shadow)}
.note-kicker{display:inline-block;font-family:var(--mono);font-size:.66rem;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:var(--leaf);background:var(--leaf-soft);padding:3px 7px;border-radius:4px;margin-bottom:10px}
.note p{margin:0;font-size:.85rem;line-height:1.6;color:var(--muted)}
.tabstrip{position:sticky;top:64px;z-index:30;background:color-mix(in srgb,var(--paper) 92%,transparent);backdrop-filter:blur(12px);-webkit-backdrop-filter:blur(12px);border-bottom:1px solid var(--border);margin-top:40px}
.tabstrip-inner{display:flex;gap:4px;overflow-x:auto;scrollbar-width:none;padding:8px 0}
.tabstrip-inner::-webkit-scrollbar{display:none}
.tab{display:inline-flex;align-items:center;gap:8px;padding:8px 14px;border-radius:var(--r-md);border:1px solid transparent;background:transparent;color:var(--muted);font-family:var(--sans);font-size:.875rem;font-weight:500;cursor:pointer;white-space:nowrap;transition:all .15s ease}
.tab:hover{background:var(--surface);color:var(--ink)}
.tab.active{background:var(--accent);border-color:var(--accent);color:var(--accent-on)}
.tab .n{font-family:var(--mono);font-size:.72rem;opacity:.8}
.panel{padding:32px 0 0;scroll-margin-top:120px}
.panel-head{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:10px;padding-bottom:10px;margin-bottom:18px;border-bottom:1px solid var(--border)}
.panel-head h2{font-family:var(--serif);font-size:1.5rem;font-weight:500;margin:0}
.panel-head p{margin:0;font-size:.82rem;color:var(--muted)}
.items{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:12px}
.item{padding:20px 22px;background:var(--surface);border:1px solid var(--border);border-radius:var(--r-lg);box-shadow:var(--shadow);display:flex;flex-direction:column;gap:9px;transition:border-color .15s ease}
.item:hover{border-color:var(--border-hover)}
.item-top{display:flex;flex-wrap:wrap;align-items:center;gap:6px 12px;font-family:var(--mono);font-size:.72rem;color:var(--muted)}
.item-no{color:var(--leaf);font-weight:600}
.item-title{font-family:var(--serif);font-size:1.2rem;font-weight:500;line-height:1.3;margin:0;max-width:64ch}
.item-title a{text-decoration:none}
.item-title a:hover{color:var(--accent)}
.item-sum{margin:0;font-size:.93rem;line-height:1.65;color:var(--muted);max-width:84ch}
.item-src{align-self:flex-start;font-family:var(--mono);font-size:.73rem;color:var(--leaf);text-decoration:none}
.item-src:hover{text-decoration:underline}
.panel-empty{margin:0;padding:40px 24px;text-align:center;color:var(--muted);font-size:.875rem;background:var(--surface);border:1px dashed var(--border);border-radius:var(--r-lg)}
.issuenav{display:grid;grid-template-columns:1fr;gap:12px;margin:44px 0 56px}
@media (min-width:640px){.issuenav{grid-template-columns:repeat(3,1fr)}}
.navcard{display:flex;flex-direction:column;gap:3px;padding:14px 16px;background:var(--surface);border:1px solid var(--border);border-radius:var(--r-lg);text-decoration:none;transition:border-color .15s ease}
.navcard:hover{border-color:var(--leaf)}
.navcard .k{font-family:var(--mono);font-size:.66rem;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
.navcard .v{font-size:.9rem;font-weight:500}
@media print{
 .site-header,.tabstrip,.issuenav,.icon-btn{display:none!important}
 [role=tabpanel][hidden]{display:block!important}
 body{background:#fff;color:#000}
 .item,.lead-card,.note{break-inside:avoid;border-color:#ccc;box-shadow:none}
 .item-title a::after{content:" (" attr(href) ")";font:8pt var(--mono);color:#555;word-break:break-all}
}
"""

HEAD_JS = r"""
(function(){try{var s=localStorage.getItem('abt-theme');var t=s||(window.matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light');document.documentElement.setAttribute('data-theme',t)}catch(e){}})();
"""

SHELL_JS = r"""
(function(){
var btn=document.getElementById('themeToggle');
if(btn)btn.addEventListener('click',function(){
  var dark=document.documentElement.getAttribute('data-theme')==='dark';
  var t=dark?'light':'dark';
  document.documentElement.setAttribute('data-theme',t);
  btn.setAttribute('aria-label',dark?'Switch to dark theme':'Switch to light theme');
  try{localStorage.setItem('abt-theme',t)}catch(e){}
});
var mb=document.getElementById('menuBtn'),mm=document.getElementById('mobileMenu');
if(mb&&mm){
  mb.addEventListener('click',function(){
    var open=mm.classList.toggle('open');
    mb.setAttribute('aria-expanded',open?'true':'false');
  });
  mm.querySelectorAll('a').forEach(function(a){a.addEventListener('click',function(){mm.classList.remove('open');mb.setAttribute('aria-expanded','false')})});
}
})();
"""

INDEX_JS = r"""
const ISSUES = __ISSUES__;
const TOPICS = __TOPICS__;
const state = {topic: "All", query: "", view: "list", sort: "newest"};
const elPills = document.getElementById("pills");
const elOut = document.getElementById("archiveOut");
const elEmpty = document.getElementById("empty");
const elCount = document.getElementById("countBadge");
const elSearch = document.getElementById("search");
const elSort = document.getElementById("sortToggle");
const elSortLabel = document.getElementById("sortLabel");
const elList = document.getElementById("viewList");
const elGrid = document.getElementById("viewGrid");

function esc(s){
  return String(s).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;");
}
function filtered(){
  const topic = TOPICS.find((t) => t.key === state.topic);
  const q = state.query.trim().toLowerCase();
  let list = ISSUES.filter((i) => {
    if (topic && topic.tag && !i.tags.includes(topic.tag)) return false;
    if (!q) return true;
    return `no ${i.no} ${i.date} ${i.month} ${i.title} ${i.tags.join(" ")}`.toLowerCase().includes(q);
  });
  return state.sort === "newest" ? list : list.slice().reverse();
}
function renderPills(){
  elPills.innerHTML = TOPICS.map((t) => {
    const n = t.tag ? ISSUES.filter((i) => i.tags.includes(t.tag)).length : ISSUES.length;
    return `<button class="pill${state.topic === t.key ? " active" : ""}" type="button" role="tab" aria-selected="${state.topic === t.key}" data-topic="${esc(t.key)}">${esc(t.label)}<span class="n">${n}</span></button>`;
  }).join("");
}
function card(i){
  return `<a class="issue" href="briefings/briefing_${i.iso.replaceAll("-", "_")}.html"><div class="issue-top"><span class="issue-no">NO. ${i.no}</span><span class="issue-date">${esc(i.date)}</span></div><h3 class="issue-title">${i.html}</h3><div class="issue-bot">${i.tags.map((t) => `<span class="tag">${esc(t)}</span>`).join("")}<span class="issue-count">${i.items} items →</span></div></a>`;
}
function render(){
  const items = filtered();
  elCount.textContent = items.length === ISSUES.length ? `${ISSUES.length} issues` : `${items.length} of ${ISSUES.length} issues`;
  elEmpty.classList.toggle("show", items.length === 0);
  if (!items.length){ elOut.innerHTML = ""; return; }
  const groups = [];
  const seen = new Map();
  for (const i of items){
    if (!seen.has(i.monthId)){
      const g = {id: i.monthId, label: i.month, list: []};
      seen.set(i.monthId, g); groups.push(g);
    }
    seen.get(i.monthId).list.push(i);
  }
  elOut.innerHTML = groups.map((g) => `<section class="month-group" id="${g.id}"><div class="month-head"><span>${esc(g.label)}</span><span>${g.list.length} ${g.list.length === 1 ? "issue" : "issues"}</span></div><div class="issues">${g.list.map(card).join("")}</div></section>`).join("");
}
function setTopic(t){ state.topic = t; renderPills(); render(); }
window.jumpToTopic = function(t){
  setTopic(t);
  document.getElementById("archive").scrollIntoView({behavior: "smooth"});
};
elPills.addEventListener("click", (e) => {
  const b = e.target.closest("[data-topic]");
  if (b) setTopic(b.dataset.topic);
});
elSearch.addEventListener("input", (e) => { state.query = e.target.value; render(); });
elSort.addEventListener("click", () => {
  state.sort = state.sort === "newest" ? "oldest" : "newest";
  elSortLabel.textContent = state.sort === "newest" ? "Newest" : "Oldest";
  render();
});
function setView(v){
  state.view = v;
  elOut.classList.toggle("grid-view", v === "grid");
  elOut.classList.toggle("list-view", v === "list");
  elList.classList.toggle("active", v === "list");
  elGrid.classList.toggle("active", v === "grid");
  elList.setAttribute("aria-pressed", v === "list");
  elGrid.setAttribute("aria-pressed", v === "grid");
  try{ localStorage.setItem("abt-view", v); }catch(e){}
}
elList.addEventListener("click", () => setView("list"));
elGrid.addEventListener("click", () => setView("grid"));
document.getElementById("resetFilters").addEventListener("click", () => {
  state.topic = "All"; state.query = ""; elSearch.value = "";
  renderPills(); render();
});
document.addEventListener("keydown", (e) => {
  if (e.key === "/" && document.activeElement !== elSearch){ e.preventDefault(); elSearch.focus(); }
  else if (e.key === "Escape" && document.activeElement === elSearch){ elSearch.value = ""; state.query = ""; elSearch.blur(); render(); }
});
try{ setView(localStorage.getItem("abt-view") === "grid" ? "grid" : "list"); }catch(e){ setView("list"); }
renderPills();
render();
"""

ISSUE_JS = r"""
(function(){
var tabs=[].slice.call(document.querySelectorAll('[role=tab]'));
if(!tabs.length)return;
function show(t,focus){
  tabs.forEach(function(x){
    var on=x===t;
    x.setAttribute('aria-selected',on);
    x.classList.toggle('active',on);
    x.tabIndex=on?0:-1;
    document.getElementById('p-'+x.dataset.k).hidden=!on;
  });
  if(focus)t.focus();
  try{history.replaceState(null,'','#'+t.dataset.k)}catch(e){}
}
tabs.forEach(function(t,i){
  t.addEventListener('click',function(){show(t)});
  t.addEventListener('keydown',function(e){
    var j={ArrowRight:i+1,ArrowLeft:i-1,Home:0,End:tabs.length-1}[e.key];
    if(j===undefined)return;
    e.preventDefault();show(tabs[(j+tabs.length)%tabs.length],true);
  });
});
document.addEventListener('keydown',function(e){
  if(e.metaKey||e.ctrlKey||e.altKey||/input|textarea/i.test(e.target.tagName))return;
  var n=+e.key;if(n>=1&&n<=tabs.length)show(tabs[n-1]);
});
var h=(location.hash||'').slice(1);
tabs.forEach(function(t){if(t.dataset.k===h)show(t)});
})();
"""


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


def clip(text, limit=135):
    t = plain(text)
    parts = re.split(r"(?<=[.!?]) ", t)
    s = parts[0] if parts else t
    if len(s) > limit:
        s = s[: limit - 1].rstrip() + "…"
    return s


def clip_chars(text, limit=150):
    """Trim to a character budget at a word boundary. Unlike clip(), this ignores
    sentence ends, so a column of these stays visually even."""
    t = plain(text)
    if len(t) <= limit:
        return t
    cut = t[:limit].rsplit(" ", 1)[0].rstrip(" ,;:.")
    return cut + "…"


def month_slug(d):
    return d.strftime("%b-%Y").lower()


# key, short label, pillar name, pillar kicker, blurb, keywords matched against the lead headline
TAG_RULES = [
    ("gene-editing", "Gene Editing", "Gene Editing", "01 · PRECISION",
     "CRISPR, base and prime editing, and transgene-free trait engineering.",
     ["crispr", "base edit", "base-edit", "prime edit", "gene edit", "genome edit",
      "edited", "editor", "nuclease", "transposase", "cas9", "cas12", "cast",
      "deaminase", "multiplex", "transgenic", "knockout", "knock-out"]),
    ("immunity", "Immunity", "Disease & Immunity", "02 · DEFENCE",
     "Resistance genes, effectors, pathogens and the chemistry of plant defence.",
     ["resistance", "resistant", "immune", "immunity", "pathogen", "blight", "rust",
      "fungus", "fungal", "effector", "defence", "defense", "disease", "bacteri",
      "virus", "viral", "nematode", "mildew", "wilt", "fusarium", "blackleg", "nlr"]),
    ("cereals", "Cereals", "Cereals", "03 · STAPLES",
     "Wheat, rice, maize and barley: genomes, yield and grain quality.",
     ["wheat", "rice", "maize", "corn", "barley", "sorghum", " oat", "cereal",
      "rye", "millet", "hordeum"]),
    ("brassica", "Canola", "Brassica & Canola", "04 · PRAIRIES",
     "Canola and its relatives, the crop this briefing watches most closely.",
     ["canola", "brassica", "rapeseed", "oilseed rape", "mustard", "cabbage",
      "radish", "blackleg", "clubroot"]),
    ("stress", "Stress", "Drought & Stress", "05 · RESILIENCE",
     "Drought, heat, salt and cold, and how crops are being made to hold up.",
     ["drought", " heat ", "salt", "saline", " cold ", "frost", "water stress",
      "abiotic", "aluminium", "aluminum", "flood", "climate"]),
    ("policy", "Policy", "Policy & Ag", "06 · GOVERNANCE",
     "Regulation of edited crops, trade, and the numbers behind the farm economy.",
     ["usda", "policy", "regulation", "regulatory", "tariff", "approval", "approved",
      "trade", "statistics canada", "cfia", "wasde", " eu ", "european"]),
]


def issue_text(issue):
    """Match on the lead headline only, so each issue's tags reflect its marquee story
    rather than the full 30-item spread (which would hit nearly every topic)."""
    return " " + plain(issue["lead"].get("title", "")).lower() + " "


def issue_tags(issue):
    text = issue_text(issue)
    keys, labels = [], []
    for key, label, _name, _kick, _blurb, kws in TAG_RULES:
        if any(kw in text for kw in kws):
            keys.append(key)
            labels.append(label)
    return keys, labels[:3]


LEAF_SVG = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" '
            'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
            '<path d="M11 20A7 7 0 0 1 9.8 6.1C15.5 5 17 4.48 19 2c1 2 2 4.18 2 8 0 5.5-4.78 10-10 10z"/>'
            '<path d="M2 21c0-3 1.85-5.36 5.08-6C9.5 14.52 12 13 13 12"/></svg>')
SUN_SVG = ('<svg class="icon-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
           'stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/>'
           '<path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>')
MOON_SVG = ('<svg class="icon-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
            'stroke-linecap="round" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg>')


def header(prefix, active=""):
    def lk(href, label, key):
        cur = ' aria-current="page"' if key == active else ""
        return f'<a href="{href}"{cur}>{label}</a>'
    links = (lk(f"{prefix}index.html#latest", "Latest", "latest")
             + lk(f"{prefix}index.html#archive", "Archive", "archive")
             + lk(f"{prefix}index.html#topics", "Topics", "topics")
             + lk(f"{prefix}index.html#about", "About", "about"))
    return f"""<header class="site-header">
  <div class="wrap">
    <div class="nav-inner">
      <a class="brand" href="{prefix}index.html">
        <span class="brand-mark">{LEAF_SVG}</span>
        <span class="brand-text"><span class="brand-name">AgBioTech Briefing</span><span class="brand-sub">Daily &middot; Plant science &amp; ag</span></span>
      </a>
      <nav class="nav-links" aria-label="Primary">{links}</nav>
      <div class="header-actions">
        <button id="themeToggle" class="icon-btn" type="button" aria-label="Toggle colour theme">{SUN_SVG}{MOON_SVG}</button>
        <button id="menuBtn" class="icon-btn menu-btn" type="button" aria-label="Open menu" aria-expanded="false" aria-controls="mobileMenu">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M3 6h18M3 12h18M3 18h18"/></svg>
        </button>
      </div>
    </div>
    <nav id="mobileMenu" class="mobile-menu" aria-label="Mobile">{links}</nav>
  </div>
</header>"""


def footer(total_issues, total_items, first, latest_href, latest_label):
    return f"""<footer class="site-footer" id="about">
  <div class="wrap">
    <div class="footer-grid">
      <div>
        <div class="footer-brand"><span class="brand-mark">{LEAF_SVG}</span><span>AgBioTech Briefing</span></div>
        <p class="footer-about">A daily reading list of new research and news in plant sciences, biotechnology, agriculture, research methods, seed technology and plant disease diagnostics, with an emphasis on crop genomics and the Canadian prairies. Each source is dated and checked when compiled; summaries flag preprints, company-reported figures and model-system limits. Compiled automatically by Claude.</p>
      </div>
      <div>
        <h2 class="footer-h">Sections</h2>
        <ul class="footer-list"><li><a href="#latest">Latest issue</a></li><li><a href="#archive">Archive</a></li><li><a href="#topics">Coverage pillars</a></li></ul>
      </div>
      <div>
        <h2 class="footer-h">Record</h2>
        <ul class="footer-list"><li>{total_issues} issues published</li><li>{total_items} items reviewed</li><li>Since {fmt(first, False)}</li></ul>
      </div>
    </div>
    <div class="footer-bar">
      <span>Published daily at 9:00 CST</span>
      <span><a href="{latest_href}" style="text-decoration:none">Latest: {latest_label} &#8594;</a></span>
    </div>
  </div>
</footer>"""


def document(title, desc, canonical, css, body, js):
    return f"""<!doctype html>
<html lang="en" data-theme="light"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title><meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{canonical}"><meta property="og:title" content="{html.escape(title)}"><meta property="og:description" content="{html.escape(desc)}"><meta property="og:type" content="website">
<meta name="theme-color" content="#faf9f6" media="(prefers-color-scheme: light)"><meta name="theme-color" content="#111412" media="(prefers-color-scheme: dark)">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%23133c2b'/%3E%3Cpath d='M16 25c0-7 2-12 8-15-7 0-11 4-12 9-1-3-3-5-6-6 2 3 4 7 4 12z' fill='%23faf9f6'/%3E%3C/svg%3E">
{FONTS}
<script>{HEAD_JS}</script>
<style>{CSS_BASE}{css}</style></head><body>
{body}
<script>{SHELL_JS}{js}</script>
</body></html>"""


def metrics_html(lead):
    out = ""
    for p in lead.get("pills", []):
        if isinstance(p, dict):
            text, kind = p.get("text", ""), p.get("kind", "plain")
        else:
            text, kind = p, "plain"
        out += f'<span class="metric{" caveat" if kind == "warn" else ""}">{text}</span>'
    return f'<div class="lead-metrics">{out}</div>' if out else ""


ARROW_R = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
           'stroke-linejoin="round" aria-hidden="true"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>')
ARROW_D = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
           'stroke-linejoin="round" aria-hidden="true"><line x1="12" y1="5" x2="12" y2="19"/><polyline points="19 12 12 19 5 12"/></svg>')


def render_issue(data, no, total, prev, nxt, first_date, total_items_all):
    d = dt.date.fromisoformat(data["date"])
    lead = data["lead"]
    n_items = sum(len(v) for v in data["sections"].values())
    mins = max(1, round(words(data) / 230))
    keys, labels = issue_tags(data)
    cat = f'<span class="chip-cat">{labels[0]}</span>' if labels else ""
    lu = html.escape(lead["url"], quote=True)

    tabs, panels = [], []
    # Older issues predate the methods, seed and diagnostics sections; show only what an issue has.
    shown = [sec for sec in SECTIONS if sec[0] in data["sections"]]
    for j, (k, name, sub) in enumerate(shown):
        items = data["sections"].get(k, [])
        sel = "true" if j == 0 else "false"
        tabs.append(f'<button class="tab{" active" if j == 0 else ""}" role="tab" id="t-{k}" aria-controls="p-{k}" '
                    f'aria-selected="{sel}"{"" if j == 0 else " tabindex=-1"} data-k="{k}">{name}<span class="n">{len(items)}</span></button>')
        lis = []
        for i, it in enumerate(items, 1):
            idate = dt.date.fromisoformat(it["date"])
            u = html.escape(it["url"], quote=True)
            lis.append(f'<li class="item"><div class="item-top"><span class="item-no">{i:02d}</span>'
                       f'<span>{it["source"]}</span><time datetime="{it["date"]}">{fmt(idate, False)}</time></div>'
                       f'<h3 class="item-title"><a href="{u}" target="_blank" rel="noopener">{it["title"]}</a></h3>'
                       f'<p class="item-sum">{it["summary"]}</p>'
                       f'<a class="item-src" href="{u}" target="_blank" rel="noopener">Read at {html.escape(domain(it["url"]))} &#8599;</a></li>')
        inner = (f'<ol class="items">{"".join(lis)}</ol>' if lis
                 else '<p class="panel-empty">No items in this section for this issue.</p>')
        panels.append(f'<section class="panel" role="tabpanel" id="p-{k}" aria-labelledby="t-{k}"{"" if j == 0 else " hidden"}>'
                      f'<div class="panel-head"><h2>{name}</h2><p>{sub}</p></div>{inner}</section>')

    notes = "".join(f'<article class="note"><span class="note-kicker">{n["label"]}</span><p>{n["text"]}</p></article>'
                    for n in lead.get("notes", []))
    notes_block = (f'<section class="notes"><div class="sec-head"><div><h2 class="sec-title">Also in this issue</h2>'
                   f'<p class="sec-sub">What else the {n_items} items add up to.</p></div></div>'
                   f'<div class="notes-grid">{notes}</div></section>') if notes else ""

    nav = ""
    if prev:
        nav += f'<a class="navcard" href="{prev[0]}"><span class="k">Previous issue</span><span class="v">{prev[1]}</span></a>'
    nav += f'<a class="navcard" href="../index.html#archive"><span class="k">Archive</span><span class="v">All {total} briefings</span></a>'
    if nxt:
        nav += f'<a class="navcard" href="{nxt[0]}"><span class="k">Next issue</span><span class="v">{nxt[1]}</span></a>'

    body = f"""{header('../')}
<main>
  <section class="issue-hero"><div class="wrap">
    <article class="card lead-card">
      <div>
        <div class="meta-row">
          <span class="chip-issue">Issue {no:03d} &middot; {d:%b %Y}</span>
          {cat}
          <span class="chip-time">{mins} min read</span>
        </div>
        <h1 class="lead-title"><a href="{lu}" target="_blank" rel="noopener">{lead['title']}</a></h1>
        <p class="lead-summary">{lead['summary']}</p>
        {metrics_html(lead)}
      </div>
      <div class="lead-foot">
        <a class="btn" href="{lu}" target="_blank" rel="noopener">Read at {html.escape(domain(lead['url']))}{ARROW_R}</a>
        <span class="foot-note"><span class="dot"></span>{n_items} items &middot; {len(shown)} sections &middot; {fmt(d)}</span>
      </div>
    </article>
  </div></section>
  <div class="wrap">{notes_block}</div>
  <div class="tabstrip"><div class="wrap"><div class="tabstrip-inner" role="tablist" aria-label="Briefing sections">{''.join(tabs)}</div></div></div>
  <div class="wrap">
    {''.join(panels)}
    <nav class="issuenav" aria-label="Issues">{nav}</nav>
  </div>
</main>
{footer(total, total_items_all, first_date, '../index.html', f'No. {total}')}"""

    title = f"{plain(lead['title'])} | The AgBioTech Briefing, {fmt(d, False)}"
    return document(title, plain(lead["summary"])[:200], f"{SITE}briefings/briefing_{d:%Y_%m_%d}.html",
                    CSS_ISSUE, body, ISSUE_JS)


def render_index(issues):
    latest = issues[-1]
    d = dt.date.fromisoformat(latest["date"])
    first = dt.date.fromisoformat(issues[0]["date"])
    total_items = sum(sum(len(v) for v in i["sections"].values()) for i in issues)
    latest_items = sum(len(v) for v in latest["sections"].values())
    mins = max(1, round(words(latest) / 230))
    lp = f"briefings/briefing_{d:%Y_%m_%d}.html"
    n = len(issues)

    rows = []
    for no, issue in reversed(list(enumerate(issues, 1))):
        di = dt.date.fromisoformat(issue["date"])
        _keys, labels = issue_tags(issue)
        rows.append({
            "no": no, "date": f"{di:%a %-d %b}", "iso": issue["date"],
            "month": di.strftime("%B %Y"), "monthId": month_slug(di),
            "items": sum(len(v) for v in issue["sections"].values()),
            "tags": labels, "title": plain(issue["lead"]["title"]),
            "html": issue["lead"]["title"],
        })

    topics = [{"key": "All", "label": "All", "tag": None}]
    for _k, short, name, _kick, _blurb, _kw in TAG_RULES:
        topics.append({"key": name, "label": name, "tag": short})
    counts = {t["tag"]: sum(1 for r in rows if t["tag"] in r["tags"]) for t in topics if t["tag"]}

    pills = "".join(
        f'<button class="pill{" active" if t["key"] == "All" else ""}" type="button" role="tab" '
        f'aria-selected="{"true" if t["key"] == "All" else "false"}" data-topic="{html.escape(t["key"], quote=True)}">'
        f'{html.escape(t["label"])}<span class="n">{n if t["tag"] is None else counts[t["tag"]]}</span></button>'
        for t in topics)

    groups = []
    for r in rows:
        if not groups or groups[-1]["id"] != r["monthId"]:
            groups.append({"id": r["monthId"], "label": r["month"], "cards": []})
        groups[-1]["cards"].append(
            f'<a class="issue" href="briefings/briefing_{r["iso"].replace("-", "_")}.html">'
            f'<div class="issue-top"><span class="issue-no">NO. {r["no"]}</span>'
            f'<span class="issue-date">{r["date"]}</span></div>'
            f'<h3 class="issue-title">{r["html"]}</h3>'
            f'<div class="issue-bot">{"".join(f"<span class=\'tag\'>{html.escape(t)}</span>" for t in r["tags"])}'
            f'<span class="issue-count">{r["items"]} items &#8594;</span></div></a>')
    months_html = "".join(
        f'<section class="month-group" id="{g["id"]}"><div class="month-head"><span>{g["label"]}</span>'
        f'<span>{len(g["cards"])} {"issue" if len(g["cards"]) == 1 else "issues"}</span></div>'
        f'<div class="issues">{"".join(g["cards"])}</div></section>' for g in groups)

    sig_styles = ["", " wheat", " neutral"]
    signals = ""
    for i, note in enumerate(latest["lead"].get("notes", [])):
        signals += (f'<li class="signal"><div class="sig-tags">'
                    f'<span class="sig-tag{sig_styles[i % 3]}">{note["label"]}</span></div>'
                    f'<p>{clip_chars(note["text"], 155)}</p></li>')

    pillars = "".join(
        f'<button class="pillar" type="button" onclick="jumpToTopic(\'{name}\')">'
        f'<span class="pillar-kicker">{kick}</span><h3>{html.escape(name)}</h3>'
        f'<p>{html.escape(blurb)}</p>'
        f'<span class="pillar-n">{counts[short]} issue{"" if counts[short] == 1 else "s"}</span></button>'
        for _k, short, name, kick, blurb, _kw in TAG_RULES)

    _keys, labels = issue_tags(latest)
    cat = f'<span class="chip-cat">{labels[0]}</span>' if labels else ""

    data_js = (INDEX_JS
               .replace("__ISSUES__", json.dumps(rows, ensure_ascii=False).replace("</", "<\\/"))
               .replace("__TOPICS__", json.dumps(topics, ensure_ascii=False).replace("</", "<\\/")))

    body = f"""{header('', 'latest')}
<main>
  <section id="latest"><div class="wrap"><div class="hero">
    <article class="card feature">
      <div>
        <div class="meta-row">
          <span class="chip-issue">Issue {n:03d} &middot; {d:%b %Y}</span>
          {cat}
          <span class="chip-time">{mins} min read</span>
        </div>
        <h1 class="feature-title"><a href="{lp}">{latest['lead']['title']}</a></h1>
        <p class="feature-summary">{clip(latest['lead']['summary'], 340)}</p>
      </div>
      <div class="feature-foot">
        <a class="btn" href="{lp}">Read full briefing{ARROW_R}</a>
        <span class="foot-note"><span class="dot"></span>{latest_items} items &middot; sources dated and checked</span>
      </div>
    </article>
    <aside class="card signals" aria-label="Quick signals from the latest issue">
      <div>
        <div class="signals-head"><h2>Quick Signals</h2><span>{d:%d %b %Y}</span></div>
        <ul class="signal-list">{signals}</ul>
      </div>
      <div class="signals-foot"><a class="btn-outline" href="#archive">Explore full archive{ARROW_D}</a></div>
    </aside>
  </div></div></section>

  <section class="archive" id="archive"><div class="wrap">
    <div class="sec-head">
      <div>
        <div style="display:flex;align-items:center;gap:12px;flex-wrap:wrap">
          <h2 class="sec-title">The Archive</h2>
          <span class="count-badge" id="countBadge">{n} issues</span>
        </div>
        <p class="sec-sub">Every issue since {fmt(first, False)}, covering plant science, biotechnology, agriculture, new methods, seed technology and disease diagnostics.</p>
      </div>
      <div class="controls">
        <button class="sort-btn" id="sortToggle" type="button" title="Toggle sort order">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M3 6h18M7 12h10M11 18h2"/></svg>
          <span id="sortLabel">Newest</span>
        </button>
        <div class="viewswitch" role="group" aria-label="Archive view mode">
          <button class="vbtn active" id="viewList" type="button" aria-pressed="true">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/></svg><span>List</span>
          </button>
          <button class="vbtn" id="viewGrid" type="button" aria-pressed="false">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/></svg><span>Grid</span>
          </button>
        </div>
      </div>
    </div>
    <div class="card toolbar">
      <div class="search-field">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
        <input id="search" type="search" placeholder="Search issues or keywords&hellip;" autocomplete="off" aria-label="Search the archive">
      </div>
      <div class="pills" id="pills" role="tablist" aria-label="Filter by topic">{pills}</div>
    </div>
    <div id="archiveOut" class="list-view">{months_html}</div>
    <div class="empty" id="empty">
      <div class="empty-icon"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg></div>
      <h3>No matching issues</h3>
      <p>Try different keywords, or choose another topic.</p>
      <button class="btn" id="resetFilters" type="button">Reset filters</button>
    </div>
  </div></section>

  <section class="pillars" id="topics"><div class="wrap">
    <div class="sec-head">
      <div><h2 class="sec-title">Coverage Pillars</h2>
      <p class="sec-sub">The six threads the briefing follows. Choose one to filter the archive.</p></div>
      <span class="count-badge">{total_items} items reviewed</span>
    </div>
    <div class="pillar-grid">{pillars}</div>
  </div></section>
</main>
{footer(n, total_items, first, lp, f'No. {n}')}"""

    return document("The AgBioTech Briefing — plant sciences, biotechnology and agriculture, read daily",
                    "A daily reading list of new research and news in plant sciences, biotechnology, agriculture, research methods, seed technology and plant disease diagnostics, with an emphasis on crop genomics and the Canadian prairies.",
                    SITE, CSS_INDEX, body, data_js)


def main():
    files = sorted(DATA.glob("briefing_*.json"))
    issues = [json.loads(f.read_text(encoding="utf-8")) for f in files]
    OUT.mkdir(exist_ok=True)
    first = dt.date.fromisoformat(issues[0]["date"])
    total_items = sum(sum(len(v) for v in i["sections"].values()) for i in issues)
    for idx, data in enumerate(issues):
        def ref(j):
            if 0 <= j < len(issues):
                dj = dt.date.fromisoformat(issues[j]["date"])
                return (f"briefing_{dj:%Y_%m_%d}.html", f"No. {j + 1} · {fmt(dj, False)}")
            return None
        d = dt.date.fromisoformat(data["date"])
        (OUT / f"briefing_{d:%Y_%m_%d}.html").write_text(
            render_issue(data, idx + 1, len(issues), ref(idx - 1), ref(idx + 1), first, total_items),
            encoding="utf-8")
    (ROOT / "index.html").write_text(render_index(issues), encoding="utf-8")
    print(f"rendered {len(issues)} issues and index.html")


if __name__ == "__main__":
    main()
