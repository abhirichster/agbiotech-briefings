"""Render every data/briefing_YYYY_MM_DD.json into briefings/*.html and rebuild index.html.

Usage: python3 scripts/render.py

Hybrid design system combining:
- Field Broadsheet editorial warmth, typography, clickable signals & key margin metrics
- BioIntel Workbench 120-item triage tools: epistemic badges/filters, evidence breakdown,
  compact/editorial density toggle, 1-click BibTeX/Markdown copy, and global reading queue
- Botanical Atlas intelligence layers: proportional Coverage Pulse bar, auto-extracted
  Species & Gene spotlight from <i> tags, and a Recent Issue Timeline Scrubber

Pages remain 100% self-contained static HTML (inline CSS and JS; only web fonts fetched).
"""
from collections import Counter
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

# key, title, subtitle, short label, domain accent hex
SECTIONS = [
    ("plant", "Plant Sciences", "Physiology, genomics, pathology and development", "Plant Sci", "#1b7a50"),
    ("biotech", "Biotechnology", "Gene editing, biologicals, regulation and industry", "Biotech", "#b46d18"),
    ("ag", "Agriculture", "Crops, markets, policy and the prairie harvest", "Agriculture", "#8f5f24"),
    ("methods", "New Methods", "Tools, protocols, software and phenotyping", "Methods", "#2463a8"),
    ("seed", "Seed Technology", "Seed biology, treatments, quality and the seed trade", "Seed Tech", "#6b4c9a"),
    ("diagnostics", "Disease Diagnostics", "Detecting, identifying and tracking plant pathogens", "Diagnostics", "#b33939"),
]
SECTION_MAP = {s[0]: s for s in SECTIONS}

FONTS = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">'
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
    '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700'
    '&family=JetBrains+Mono:wght@400;500;600'
    '&family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;0,6..72,600;1,6..72,400;1,6..72,500'
    '&display=swap" rel="stylesheet">'
)

# =============================================================================
# SHARED CSS (Broadsheet tokens, Masthead, Queue Drawer, Toast, Footer)
# =============================================================================
CSS_BASE = r"""
:root{
  --paper:#f8f6f0;--surface:#fffdf9;--surface-2:#f1ede3;--border:#e1dbc9;--border-hover:rgba(22,26,23,.38);--rule:#161a17;
  --ink:#161a17;--muted:#555e57;
  --accent:#133c2b;--accent-hover:#0d2d20;--accent-on:#fff;--accent-soft:rgba(19,60,43,.09);
  --leaf:#1b7a50;--leaf-soft:rgba(27,122,80,.11);
  --wheat:#a66a12;--wheat-soft:#fbf0da;--wheat-bd:#e6c88a;
  --pre-ink:#4e348c;--pre-bg:#ede9fa;--pre-bd:#cfc3f0;
  --ara-ink:#115e46;--ara-bg:#e2f3ec;--ara-bd:#b3dccb;
  --claim-ink:#992b22;--claim-bg:#fae5e3;--claim-bd:#ecbeba;
  --shadow:0 1px 2px rgba(22,26,23,.05);--shadow-md:0 6px 20px rgba(22,26,23,.08);
  --serif:"Newsreader","Iowan Old Style",Georgia,serif;
  --sans:"Inter",system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;
  --mono:"JetBrains Mono","SF Mono",ui-monospace,SFMono-Regular,Menlo,monospace;
  --r-sm:6px;--r-md:9px;--r-lg:13px;--r-xl:16px;
}
[data-theme="dark"]{
  --paper:#101411;--surface:#171c18;--surface-2:#1f2621;--border:#2a332c;--border-hover:rgba(238,234,225,.38);--rule:#4c594f;
  --ink:#eeeae1;--muted:#9ba49c;
  --accent:#36b87b;--accent-hover:#45cb8c;--accent-on:#06160e;--accent-soft:rgba(54,184,123,.15);
  --leaf:#36b87b;--leaf-soft:rgba(54,184,123,.15);
  --wheat:#edb85c;--wheat-soft:rgba(237,184,92,.14);--wheat-bd:rgba(237,184,92,.35);
  --pre-ink:#c8baf8;--pre-bg:rgba(154,130,232,.16);--pre-bd:rgba(154,130,232,.36);
  --ara-ink:#6ee0b3;--ara-bg:rgba(54,184,123,.14);--ara-bd:rgba(54,184,123,.34);
  --claim-ink:#f6a29a;--claim-bg:rgba(235,108,96,.16);--claim-bd:rgba(235,108,96,.36);
  --shadow:0 1px 2px rgba(0,0,0,.35);--shadow-md:0 8px 24px rgba(0,0,0,.45);
}
*,*::before,*::after{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;min-height:100vh;display:flex;flex-direction:column;background:var(--paper);color:var(--ink);font-family:var(--sans);font-size:15px;line-height:1.58;-webkit-font-smoothing:antialiased;font-feature-settings:"cv02","cv03","cv04","cv11";transition:background .2s ease,color .2s ease}
a{color:inherit}
::selection{background:var(--leaf-soft);color:var(--accent)}
a:focus-visible,button:focus-visible,input:focus-visible{outline:2px solid var(--leaf);outline-offset:2px;border-radius:4px}
.wrap{max-width:1180px;margin:0 auto;padding:0 16px;width:100%}
@media (min-width:640px){.wrap{padding:0 24px}}
@media (min-width:1024px){.wrap{padding:0 32px}}
.mono{font-family:var(--mono)}
.sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}

/* Masthead */
.site-header{position:sticky;top:0;z-index:40;background:color-mix(in srgb,var(--paper) 91%,transparent);backdrop-filter:blur(12px);-webkit-backdrop-filter:blur(12px);border-bottom:1px solid var(--border)}
.nav-inner{display:flex;align-items:center;justify-content:space-between;height:62px;gap:10px}
.brand{display:flex;align-items:center;gap:10px;text-decoration:none;min-width:0;flex:1 1 auto}
@media (min-width:860px){.brand{flex:0 0 auto}}
.brand-mark{width:34px;height:34px;border-radius:var(--r-md);background:var(--accent);color:var(--accent-on);display:grid;place-items:center;box-shadow:var(--shadow);transition:background .15s ease;flex-shrink:0}
.brand:hover .brand-mark{background:var(--leaf)}
.brand-mark svg{width:19px;height:19px}
.brand-text{display:flex;flex-direction:column;line-height:1.1;min-width:0;overflow:hidden}
.brand-name{font-family:var(--serif);font-size:1.05rem;font-weight:600;letter-spacing:-.015em;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.brand-sub{font-family:var(--mono);font-size:.62rem;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
@media (max-width:420px){.brand-sub{display:none}}
.nav-links{display:none;align-items:center;gap:26px;font-size:.875rem;font-weight:500;color:var(--muted)}
@media (min-width:860px){.nav-links{display:flex}}
.nav-links a{text-decoration:none;transition:color .15s ease}
.nav-links a:hover,.nav-links a[aria-current="page"]{color:var(--ink)}
.header-actions{display:flex;align-items:center;gap:6px;flex-shrink:0}
@media (min-width:640px){.header-actions{gap:8px}}
.icon-btn{display:inline-flex;align-items:center;justify-content:center;gap:5px;height:36px;min-width:36px;padding:0 8px;border-radius:var(--r-md);border:1px solid var(--border);background:var(--surface);color:var(--muted);cursor:pointer;font-family:var(--sans);font-size:.78rem;font-weight:500;transition:border-color .15s ease,color .15s ease,background .15s ease}
.icon-btn:hover{border-color:var(--border-hover);color:var(--ink)}
.icon-btn svg{width:16px;height:16px;flex-shrink:0}
.queue-btn .q-label{display:none}
@media (min-width:520px){.queue-btn .q-label{display:inline}}
.q-badge{font-family:var(--mono);font-size:.7rem;font-weight:600;padding:1px 6px;border-radius:999px;background:var(--surface-2);color:var(--muted)}
.q-badge.has-items{background:var(--accent);color:var(--accent-on)}
.menu-btn{display:inline-flex}
@media (min-width:860px){.menu-btn{display:none}}
.icon-sun{display:none}
[data-theme="dark"] .icon-sun{display:block}
[data-theme="dark"] .icon-moon{display:none}
.mobile-menu{display:none;flex-direction:column;gap:2px;padding:8px 0 14px;border-top:1px solid var(--border)}
.mobile-menu.open{display:flex}
@media (min-width:860px){.mobile-menu.open{display:none}}
.mobile-menu a{padding:10px 12px;border-radius:var(--r-md);text-decoration:none;font-size:.9rem;font-weight:500;color:var(--muted)}
.mobile-menu a:hover{background:var(--surface);color:var(--ink)}

/* Buttons & Chips */
.btn{display:inline-flex;align-items:center;gap:8px;padding:10px 18px;border-radius:var(--r-md);background:var(--accent);color:var(--accent-on);font-size:.86rem;font-weight:500;text-decoration:none;border:none;cursor:pointer;box-shadow:var(--shadow);transition:background .15s ease}
.btn:hover{background:var(--accent-hover)}
.btn svg{width:15px;height:15px}
.btn-outline{display:inline-flex;align-items:center;justify-content:center;gap:8px;width:100%;padding:9px 14px;border-radius:var(--r-md);border:1px solid var(--border);background:transparent;color:var(--ink);font-size:.84rem;font-weight:500;text-decoration:none;cursor:pointer;transition:border-color .15s ease,color .15s ease}
.btn-outline:hover{border-color:var(--accent);color:var(--accent)}
.btn-outline svg{width:15px;height:15px}
.card{background:var(--surface);border:1px solid var(--border);border-radius:var(--r-lg);box-shadow:var(--shadow)}
.chip-issue{font-family:var(--mono);font-size:.7rem;font-weight:600;letter-spacing:.06em;text-transform:uppercase;color:var(--wheat);background:var(--wheat-soft);border:1px solid var(--wheat-bd);padding:3px 9px;border-radius:var(--r-sm)}
.chip-cat{font-size:.72rem;font-weight:500;color:var(--accent);background:var(--accent-soft);padding:4px 10px;border-radius:999px}
[data-theme="dark"] .chip-cat{color:var(--leaf)}
.chip-time{font-family:var(--mono);font-size:.72rem;color:var(--muted);margin-left:auto}
.meta-row{display:flex;flex-wrap:wrap;align-items:center;gap:9px;margin-bottom:14px}
.foot-note{display:flex;align-items:center;gap:8px;font-family:var(--mono);font-size:.72rem;color:var(--muted)}
.dot{width:8px;height:8px;border-radius:50%;background:var(--leaf);flex-shrink:0}
.sec-head{display:flex;flex-wrap:wrap;align-items:flex-end;justify-content:space-between;gap:14px;margin-bottom:22px}
.sec-title{font-family:var(--serif);font-size:clamp(1.55rem,2.8vw,2rem);font-weight:500;letter-spacing:-.02em;margin:0}
.sec-sub{margin:5px 0 0;font-size:.88rem;color:var(--muted);max-width:62ch}
.count-badge{font-family:var(--mono);font-size:.72rem;font-weight:500;padding:4px 10px;border-radius:999px;background:var(--surface);border:1px solid var(--border);color:var(--muted);white-space:nowrap}

/* Epistemic Badges */
.ebadge{display:inline-flex;align-items:center;gap:4px;font-family:var(--mono);font-size:.67rem;font-weight:500;padding:2px 8px;border-radius:999px;line-height:1.4;white-space:nowrap}
.ebadge.peer{background:var(--leaf-soft);color:var(--leaf)}
.ebadge.preprint{background:var(--pre-bg);color:var(--pre-ink);border:1px solid var(--pre-bd)}
.ebadge.arabidopsis{background:var(--ara-bg);color:var(--ara-ink);border:1px solid var(--ara-bd)}
.ebadge.claim{background:var(--claim-bg);color:var(--claim-ink);border:1px solid var(--claim-bd)}
.ebadge.partial{background:var(--wheat-soft);color:var(--wheat);border:1px solid var(--wheat-bd)}
.ebadge.prairies{background:var(--wheat-soft);color:var(--wheat);border:1px solid var(--wheat-bd)}
.ebadge.news{background:var(--surface-2);color:var(--muted);border:1px solid var(--border)}

/* Coverage Pulse Bar (Atlas touch) */
.pulse-bar{display:flex;height:8px;border-radius:999px;overflow:hidden;gap:2px;background:var(--surface-2)}
.pulse-seg{display:block;height:100%;border:none;padding:0;cursor:pointer;transition:opacity .15s ease,transform .15s ease}
.pulse-seg:hover{opacity:.82}
.pulse-legend{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px 10px;margin-top:10px}
@media (min-width:520px){.pulse-legend{grid-template-columns:repeat(3,minmax(0,1fr))}}
.pulse-item{display:flex;align-items:center;gap:6px;background:none;border:none;padding:2px 0;text-align:left;cursor:pointer;font-family:var(--mono);font-size:.68rem;color:var(--muted);min-width:0}
.pulse-item:hover{color:var(--ink)}
.pulse-dot{width:8px;height:8px;border-radius:50%;flex-shrink:0}
.pulse-name{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.pulse-cnt{margin-left:auto;font-weight:600;color:var(--ink)}

/* Saved Reading Queue Drawer */
.drawer-backdrop{position:fixed;inset:0;background:rgba(10,14,11,.45);z-index:60;opacity:0;pointer-events:none;transition:opacity .18s ease}
.drawer-backdrop.open{opacity:1;pointer-events:auto}
.drawer{position:fixed;top:0;right:0;bottom:0;width:min(420px,100vw);background:var(--surface);border-left:1px solid var(--border);z-index:65;transform:translateX(100%);transition:transform .22s ease;display:flex;flex-direction:column;box-shadow:-12px 0 40px rgba(0,0,0,.18)}
.drawer.open{transform:translateX(0)}
.drawer-head{padding:16px 18px;border-bottom:1px solid var(--border);display:flex;align-items:flex-start;justify-content:space-between;gap:12px}
.drawer-head h2{font-family:var(--serif);font-size:1.18rem;font-weight:600;margin:0}
.drawer-head p{margin:3px 0 0;font-size:.76rem;color:var(--muted)}
.drawer-body{flex:1;overflow-y:auto;padding:14px 18px;display:flex;flex-direction:column;gap:10px}
.drawer-empty{text-align:center;padding:44px 16px;font-size:.82rem;color:var(--muted);line-height:1.6}
.q-item{padding:12px 13px;border-radius:var(--r-md);background:var(--paper);border:1px solid var(--border);display:flex;flex-direction:column;gap:6px}
.q-item-top{display:flex;align-items:center;justify-content:space-between;gap:8px;font-family:var(--mono);font-size:.67rem;color:var(--muted)}
.q-item-title{font-family:var(--serif);font-size:.96rem;font-weight:500;line-height:1.32;text-decoration:none}
.q-item-title:hover{color:var(--accent)}
.q-item-acts{display:flex;align-items:center;gap:12px;font-family:var(--mono);font-size:.69rem}
.q-item-acts button{background:none;border:none;padding:0;color:var(--leaf);cursor:pointer;font:inherit}
.q-item-acts button:hover{text-decoration:underline}
.q-item-acts .rm{margin-left:auto;color:var(--muted)}
.q-item-acts .rm:hover{color:var(--claim-ink)}
.drawer-foot{padding:14px 18px;border-top:1px solid var(--border);background:var(--paper);display:flex;flex-wrap:wrap;gap:8px}
.drawer-foot .btn{flex:1;justify-content:center;padding:9px 12px;font-size:.8rem}
.drawer-foot .btn-sm{padding:9px 12px;border-radius:var(--r-md);border:1px solid var(--border);background:var(--surface);color:var(--ink);font-family:var(--mono);font-size:.74rem;cursor:pointer}
.drawer-foot .btn-sm:hover{border-color:var(--border-hover)}

/* Toast */
.toast{position:fixed;bottom:20px;left:50%;transform:translateX(-50%) translateY(8px);z-index:80;padding:9px 16px;border-radius:999px;background:var(--ink);color:var(--paper);font-family:var(--mono);font-size:.74rem;box-shadow:var(--shadow-md);opacity:0;pointer-events:none;transition:opacity .18s ease,transform .18s ease}
.toast.show{opacity:1;transform:translateX(-50%) translateY(0)}

/* Footer */
.site-footer{margin-top:auto;border-top:1px solid var(--border);background:var(--surface)}
.footer-grid{display:grid;grid-template-columns:1fr;gap:28px;padding:44px 0}
@media (min-width:768px){.footer-grid{grid-template-columns:1.6fr 1fr 1fr}}
.footer-brand{display:flex;align-items:center;gap:10px;margin-bottom:12px}
.footer-brand span{font-family:var(--serif);font-size:1.1rem;font-weight:600}
.footer-about{margin:0;font-size:.84rem;line-height:1.65;color:var(--muted);max-width:56ch}
.footer-h{font-family:var(--mono);font-size:.68rem;font-weight:600;letter-spacing:.1em;text-transform:uppercase;color:var(--ink);margin:0 0 12px}
.footer-list{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:8px;font-size:.84rem;color:var(--muted)}
.footer-list a{text-decoration:none}
.footer-list a:hover{color:var(--accent)}
.footer-bar{border-top:1px solid var(--border);padding:16px 0;display:flex;flex-wrap:wrap;gap:8px 20px;justify-content:space-between;font-family:var(--mono);font-size:.72rem;color:var(--muted)}
@media (prefers-reduced-motion:reduce){*{transition:none!important;scroll-behavior:auto}}
"""

# =============================================================================
# INDEX / ARCHIVE PAGE CSS
# =============================================================================
CSS_INDEX = r"""
/* Recent Issue Timeline Scrubber (Atlas touch) */
.scrubber-wrap{border-bottom:1px solid var(--border);background:var(--surface)}
.scrubber{display:flex;align-items:center;gap:8px;padding:10px 0;overflow-x:auto;scrollbar-width:none}
.scrubber::-webkit-scrollbar{display:none}
.scrub-kicker{font-family:var(--mono);font-size:.67rem;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);white-space:nowrap;padding-right:6px;border-right:1px solid var(--border)}
.scrub-pill{display:inline-flex;align-items:center;gap:7px;padding:6px 11px;border-radius:var(--r-md);border:1px solid var(--border);background:var(--paper);text-decoration:none;white-space:nowrap;font-family:var(--mono);font-size:.71rem;color:var(--muted);transition:border-color .15s ease,color .15s ease,background .15s ease;flex-shrink:0}
.scrub-pill:hover{border-color:var(--leaf);color:var(--ink)}
.scrub-pill.latest{background:var(--accent);border-color:var(--accent);color:var(--accent-on)}
.scrub-pill .sn{font-weight:600}
.scrub-pill .sc{opacity:.78}

/* Broadsheet Front Page Hero */
.hero{display:grid;grid-template-columns:1fr;gap:24px;padding:34px 0 42px;border-bottom:1px solid var(--border)}
@media (min-width:1024px){.hero{grid-template-columns:1.85fr 1fr;gap:28px;align-items:stretch}}
.feature{padding:26px;display:flex;flex-direction:column;justify-content:space-between;gap:22px}
@media (min-width:640px){.feature{padding:32px}}
.feature-title{font-family:var(--serif);font-size:clamp(1.72rem,3.4vw,2.45rem);font-weight:500;line-height:1.15;letter-spacing:-.02em;margin:0 0 16px}
.feature-title a{text-decoration:none}
.feature-title a:hover{color:var(--accent)}
.feature-summary{font-size:.99rem;line-height:1.65;color:var(--muted);margin:0 0 18px;max-width:64ch}
.lead-metrics{display:flex;flex-wrap:wrap;gap:7px;margin-bottom:18px}
.metric{font-family:var(--mono);font-size:.72rem;padding:4px 10px;border-radius:var(--r-sm);background:var(--surface-2);border:1px solid var(--border);color:var(--muted)}
.metric.caveat{background:var(--wheat-soft);border-color:var(--wheat-bd);color:var(--wheat);font-weight:500}
.hero-pulse{padding:14px 16px;border-radius:var(--r-md);background:var(--paper);border:1px solid var(--border)}
.hero-pulse-head{display:flex;justify-content:space-between;align-items:center;font-family:var(--mono);font-size:.67rem;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);margin-bottom:8px}
.feature-foot{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:14px;padding-top:18px;border-top:1px solid var(--border)}

/* Clickable Quick Signals */
.signals{padding:22px;display:flex;flex-direction:column;justify-content:space-between}
.signals-head{display:flex;align-items:center;justify-content:space-between;gap:10px;padding-bottom:12px;margin-bottom:14px;border-bottom:1px solid var(--border)}
.signals-head h2{font-family:var(--mono);font-size:.7rem;font-weight:600;letter-spacing:.11em;text-transform:uppercase;margin:0}
.signals-head span{font-family:var(--mono);font-size:.68rem;color:var(--muted)}
.signal-list{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:10px}
.signal-link{display:block;padding:12px 13px;border-radius:var(--r-md);background:var(--paper);border:1px solid var(--border);text-decoration:none;transition:border-color .15s ease,transform .15s ease}
.signal-link:hover{border-color:var(--leaf);transform:translateY(-1px)}
.sig-tags{display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:6px}
.sig-tag{font-family:var(--mono);font-size:.63rem;font-weight:600;padding:2px 7px;border-radius:4px;background:var(--leaf-soft);color:var(--leaf);text-transform:uppercase;letter-spacing:.04em}
.sig-tag.wheat{background:var(--wheat-soft);color:var(--wheat)}
.sig-tag.neutral{background:var(--surface-2);color:var(--muted)}
.sig-jump{font-family:var(--mono);font-size:.66rem;color:var(--muted)}
.signal-link:hover .sig-jump{color:var(--leaf)}
.signal-link p{margin:0;font-size:.84rem;line-height:1.5;color:var(--muted)}
.signals-foot{padding-top:16px;margin-top:16px;border-top:1px solid var(--border)}

/* Archive Section */
.archive{padding:44px 0;scroll-margin-top:70px}
.toolbar{display:flex;flex-direction:column;gap:12px;padding:14px 16px;margin-bottom:24px}
@media (min-width:1024px){.toolbar{flex-direction:row;align-items:center}}
.search-field{position:relative;flex-grow:1;max-width:none}
@media (min-width:1024px){.search-field{max-width:340px}}
.search-field svg{position:absolute;left:12px;top:50%;transform:translateY(-50%);width:15px;height:15px;color:var(--muted);pointer-events:none}
.search-field input{width:100%;padding:9px 14px 9px 36px;font-family:var(--sans);font-size:.86rem;border-radius:var(--r-md);border:1px solid var(--border);background:var(--paper);color:var(--ink);outline:none;transition:border-color .15s ease,box-shadow .15s ease}
.search-field input::placeholder{color:var(--muted)}
.search-field input:focus{border-color:var(--leaf);box-shadow:0 0 0 3px var(--leaf-soft)}
.pills{display:flex;flex-wrap:wrap;gap:7px}
.pill{font-size:.76rem;font-weight:500;padding:6px 11px;border-radius:999px;border:1px solid var(--border);background:var(--paper);color:var(--muted);cursor:pointer;transition:all .15s ease;font-family:var(--sans)}
.pill:hover{border-color:var(--border-hover);color:var(--ink)}
.pill.active{background:var(--accent);border-color:var(--accent);color:var(--accent-on)}
.pill .n{font-family:var(--mono);font-size:.69rem;opacity:.75;margin-left:5px}
.controls{display:flex;align-items:center;gap:8px;flex-shrink:0}
.sort-btn{display:inline-flex;align-items:center;gap:6px;padding:8px 12px;border-radius:var(--r-md);border:1px solid var(--border);background:var(--surface);color:var(--ink);font-family:var(--mono);font-size:.73rem;font-weight:500;cursor:pointer;transition:border-color .15s ease}
.sort-btn:hover{border-color:var(--border-hover)}
.sort-btn svg{width:14px;height:14px}
.viewswitch{display:inline-flex;padding:2px;border-radius:var(--r-md);border:1px solid var(--border);background:var(--surface)}
.vbtn{display:inline-flex;align-items:center;gap:6px;padding:6px 10px;border-radius:var(--r-sm);border:none;background:transparent;color:var(--muted);font-family:var(--sans);font-size:.75rem;font-weight:500;cursor:pointer;transition:all .15s ease}
.vbtn svg{width:14px;height:14px}
.vbtn span{display:none}
@media (min-width:640px){.vbtn span{display:inline}}
.vbtn.active{background:var(--accent);color:var(--accent-on)}
.month-group{margin-bottom:32px;scroll-margin-top:84px}
.month-head{display:flex;align-items:baseline;justify-content:space-between;gap:12px;font-family:var(--mono);font-size:.71rem;font-weight:600;letter-spacing:.1em;text-transform:uppercase;color:var(--muted);padding-bottom:8px;margin-bottom:13px;border-bottom:1px solid var(--border)}
.issues{display:grid;gap:11px;grid-template-columns:1fr}
.grid-view .issues{gap:14px}
@media (min-width:768px){.grid-view .issues{grid-template-columns:repeat(2,minmax(0,1fr))}}
.issue{display:flex;flex-direction:column;gap:11px;padding:17px 19px;background:var(--surface);border:1px solid var(--border);border-radius:var(--r-lg);text-decoration:none;box-shadow:var(--shadow);transition:border-color .15s ease,transform .15s ease,box-shadow .15s ease}
.issue:hover{border-color:var(--leaf);transform:translateY(-1px);box-shadow:var(--shadow-md)}
.issue-top{display:flex;align-items:center;gap:10px;font-family:var(--mono);font-size:.71rem;color:var(--muted)}
.issue-no{color:var(--accent);font-weight:600}
[data-theme="dark"] .issue-no{color:var(--leaf)}
.issue-date{margin-left:auto}
.issue-title{font-family:var(--serif);font-size:1.08rem;font-weight:500;line-height:1.33;margin:0;color:var(--ink)}
.issue-bot{display:flex;flex-wrap:wrap;align-items:center;gap:7px}
.tag{font-family:var(--mono);font-size:.66rem;color:var(--muted);background:var(--surface-2);border:1px solid var(--border);padding:2px 7px;border-radius:4px}
.issue-mini-bar{display:inline-flex;width:44px;height:5px;border-radius:999px;overflow:hidden;gap:1px;vertical-align:middle}
.issue-count{font-family:var(--mono);font-size:.7rem;color:var(--muted);margin-left:auto;white-space:nowrap;display:inline-flex;align-items:center;gap:7px}
.list-view .issue{flex-direction:row;align-items:center;gap:16px;padding:14px 18px}
.list-view .issue-top{flex-direction:column;align-items:flex-start;gap:2px;min-width:104px;flex-shrink:0}
.list-view .issue-date{margin-left:0}
.list-view .issue-title{flex:1;font-size:1rem}
.list-view .issue-bot{flex-shrink:0;justify-content:flex-end}
.list-view .issue-count{margin-left:0}
@media (max-width:720px){.list-view .issue{flex-direction:column;align-items:flex-start;gap:9px}.list-view .issue-top{flex-direction:row;align-items:center;width:100%}.list-view .issue-date{margin-left:auto}.list-view .issue-bot{width:100%}}
.empty{display:none;text-align:center;padding:56px 24px;background:var(--surface);border:1px solid var(--border);border-radius:var(--r-lg)}
.empty.show{display:block}
.empty-icon{width:46px;height:46px;border-radius:50%;background:var(--paper);border:1px solid var(--border);display:grid;place-items:center;margin:0 auto 14px;color:var(--muted)}
.empty-icon svg{width:19px;height:19px}
.empty h3{font-family:var(--serif);font-size:1.22rem;font-weight:500;margin:0 0 6px}
.empty p{font-size:.86rem;color:var(--muted);margin:0 0 18px}
.pillars{padding:0 0 60px;scroll-margin-top:80px}
.pillar-grid{display:grid;grid-template-columns:1fr;gap:13px}
@media (min-width:640px){.pillar-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (min-width:1024px){.pillar-grid{grid-template-columns:repeat(3,minmax(0,1fr))}}
.pillar{text-align:left;padding:19px;border-radius:var(--r-lg);background:var(--surface);border:1px solid var(--border);cursor:pointer;transition:border-color .15s ease;font-family:var(--sans)}
.pillar:hover{border-color:var(--leaf)}
.pillar-kicker{display:block;font-family:var(--mono);font-size:.67rem;color:var(--wheat);margin-bottom:7px;letter-spacing:.06em}
.pillar h3{font-family:var(--serif);font-size:1.08rem;font-weight:500;margin:0;transition:color .15s ease}
.pillar:hover h3{color:var(--accent)}
[data-theme="dark"] .pillar:hover h3{color:var(--leaf)}
.pillar p{font-size:.78rem;color:var(--muted);margin:6px 0 0;line-height:1.55}
.pillar-n{font-family:var(--mono);font-size:.69rem;color:var(--muted);margin-top:10px;display:block}
"""

# =============================================================================
# DAILY ISSUE BRIEFING CSS (Broadsheet Hero + BioIntel Triage + Atlas Spotlight)
# =============================================================================
CSS_ISSUE = r"""
/* Dateline Strip */
.dateline{border-bottom:1px solid var(--border);background:var(--surface)}
.dateline-inner{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px 16px;padding:9px 0;font-family:var(--mono);font-size:.69rem;letter-spacing:.05em;text-transform:uppercase;color:var(--muted)}
.dateline-links{display:flex;align-items:center;gap:12px}
.dateline-links a{text-decoration:none;color:var(--muted)}
.dateline-links a:hover{color:var(--accent)}

/* 2-Column Broadsheet Issue Hero */
.issue-hero{padding:28px 0 32px;border-bottom:1px solid var(--border)}
.hero-grid{display:grid;grid-template-columns:1fr;gap:22px}
@media (min-width:1024px){.hero-grid{grid-template-columns:1.75fr 1fr;gap:26px;align-items:start}}
.lead-card{padding:26px}
@media (min-width:640px){.lead-card{padding:32px}}
.lead-title{font-family:var(--serif);font-size:clamp(1.65rem,3.2vw,2.4rem);font-weight:500;line-height:1.15;letter-spacing:-.02em;margin:0 0 16px}
.lead-title a{text-decoration:none}
.lead-title a:hover{color:var(--accent)}
.lead-summary{font-size:.99rem;line-height:1.68;color:var(--muted);margin:0 0 22px;max-width:74ch}
.lead-metrics{display:flex;flex-wrap:wrap;gap:7px;margin-bottom:22px}
.metric{font-family:var(--mono);font-size:.73rem;padding:4px 10px;border-radius:var(--r-sm);background:var(--surface-2);border:1px solid var(--border);color:var(--muted)}
.metric.caveat{background:var(--wheat-soft);border-color:var(--wheat-bd);color:var(--wheat);font-weight:500}
.lead-foot{display:flex;flex-wrap:wrap;align-items:center;gap:14px;padding-top:18px;border-top:1px solid var(--border)}

/* Hero Right Rail: Coverage Pulse + Clickable Signals */
.hero-side{display:flex;flex-direction:column;gap:14px}
.pulse-card{padding:16px 18px}
.pulse-head{display:flex;align-items:center;justify-content:space-between;gap:8px;font-family:var(--mono);font-size:.68rem;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);margin-bottom:10px}
.pulse-head strong{color:var(--accent)}
.signals-stack{display:flex;flex-direction:column;gap:10px}
.note-card{display:block;padding:14px 16px;background:var(--surface);border:1px solid var(--border);border-radius:var(--r-lg);box-shadow:var(--shadow);text-decoration:none;transition:border-color .15s ease,transform .15s ease}
.note-card:hover{border-color:var(--leaf);transform:translateY(-1px)}
.note-top{display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:7px}
.note-kicker{display:inline-block;font-family:var(--mono);font-size:.65rem;font-weight:600;letter-spacing:.07em;text-transform:uppercase;color:var(--leaf);background:var(--leaf-soft);padding:2px 7px;border-radius:4px}
.note-jump{font-family:var(--mono);font-size:.66rem;color:var(--muted)}
.note-card:hover .note-jump{color:var(--leaf)}
.note-card p{margin:0;font-size:.83rem;line-height:1.55;color:var(--muted)}

/* Sticky BioIntel Triage Command Dock */
.triage-dock{position:sticky;top:62px;z-index:30;background:color-mix(in srgb,var(--paper) 94%,transparent);backdrop-filter:blur(12px);-webkit-backdrop-filter:blur(12px);border-bottom:1px solid var(--border);padding:12px 0}
.triage-inner{display:flex;flex-direction:column;gap:10px}
.sec-pills{display:flex;flex-wrap:wrap;gap:6px}
@media (max-width:639px){.sec-pills{flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none;padding-bottom:2px}.sec-pills::-webkit-scrollbar{display:none}}
.stab{display:inline-flex;align-items:center;gap:7px;padding:7px 12px;border-radius:var(--r-md);border:1px solid var(--border);background:var(--surface);color:var(--muted);font-family:var(--sans);font-size:.82rem;font-weight:500;cursor:pointer;white-space:nowrap;transition:all .15s ease;flex-shrink:0}
.stab:hover{border-color:var(--border-hover);color:var(--ink)}
.stab.active{background:var(--accent);border-color:var(--accent);color:var(--accent-on)}
.stab .sdot{width:7px;height:7px;border-radius:50%;flex-shrink:0}
.stab.active .sdot{background:currentColor!important}
.stab .n{font-family:var(--mono);font-size:.7rem;opacity:.8}

/* Search + Epistemic Filter Row */
.filter-row{display:flex;flex-wrap:wrap;align-items:center;gap:8px}
.in-search{position:relative;flex:1 1 240px;min-width:220px}
.in-search svg{position:absolute;left:11px;top:50%;transform:translateY(-50%);width:14px;height:14px;color:var(--muted);pointer-events:none}
.in-search input{width:100%;padding:7px 12px 7px 32px;border-radius:var(--r-md);border:1px solid var(--border);background:var(--surface);color:var(--ink);font-family:var(--sans);font-size:.82rem;outline:none}
.in-search input:focus{border-color:var(--leaf);box-shadow:0 0 0 3px var(--leaf-soft)}
.ep-chips{display:flex;flex-wrap:wrap;align-items:center;gap:6px}
.ep-btn{display:inline-flex;align-items:center;gap:5px;padding:5px 10px;border-radius:999px;border:1px solid var(--border);background:var(--surface);color:var(--muted);font-family:var(--mono);font-size:.69rem;cursor:pointer;transition:all .15s ease;white-space:nowrap}
.ep-btn:hover{border-color:var(--border-hover);color:var(--ink)}
.ep-btn.active-peer{background:var(--accent);border-color:var(--accent);color:var(--accent-on)}
.ep-btn.active-pre{background:var(--pre-bg);border-color:var(--pre-bd);color:var(--pre-ink);font-weight:600}
.ep-btn.active-claim{background:var(--claim-bg);border-color:var(--claim-bd);color:var(--claim-ink);font-weight:600}
.ep-btn.active-ara{background:var(--ara-bg);border-color:var(--ara-bd);color:var(--ara-ink);font-weight:600}
.ep-btn.active-saved{background:var(--wheat-soft);border-color:var(--wheat-bd);color:var(--wheat);font-weight:600}
.density-switch{display:inline-flex;padding:2px;border-radius:var(--r-md);border:1px solid var(--border);background:var(--surface);margin-left:auto}
.dbtn{padding:4px 9px;border-radius:5px;border:none;background:transparent;color:var(--muted);font-family:var(--mono);font-size:.68rem;cursor:pointer}
.dbtn.active{background:var(--accent);color:var(--accent-on)}

/* Evidence Breakdown + Species/Gene Spotlight Strip */
.intel-strip{margin-top:20px;padding:14px 16px;display:flex;flex-direction:column;gap:12px}
.ev-row{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px}
.ev-title{font-family:var(--mono);font-size:.68rem;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
.ev-bar-wrap{display:flex;align-items:center;gap:10px;flex:1;max-width:460px;min-width:180px}
.ev-bar{flex:1;height:7px;border-radius:999px;overflow:hidden;display:flex;gap:1px;background:var(--surface-2)}
.ev-stats{display:flex;flex-wrap:wrap;gap:10px;font-family:var(--mono);font-size:.68rem;color:var(--muted)}
.ev-stats span{display:inline-flex;align-items:center;gap:5px}
.ev-sw{width:7px;height:7px;border-radius:2px;display:inline-block}
.spotlight-row{display:flex;flex-wrap:wrap;align-items:center;gap:6px;padding-top:10px;border-top:1px solid var(--border)}
.spot-kicker{font-family:var(--mono);font-size:.66rem;font-weight:600;letter-spacing:.07em;text-transform:uppercase;color:var(--muted);margin-right:4px}
.ent-pill{display:inline-flex;align-items:center;gap:5px;padding:3px 9px;border-radius:999px;border:1px solid var(--border);background:var(--paper);color:var(--ink);font-size:.76rem;font-style:italic;cursor:pointer;transition:all .15s ease}
.ent-pill:hover{border-color:var(--leaf)}
.ent-pill.active{background:var(--accent);border-color:var(--accent);color:var(--accent-on)}
.ent-pill .ec{font-family:var(--mono);font-style:normal;font-size:.65rem;opacity:.75}

/* Feed Status & Active Filter Banner */
.feed-bar{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px;margin:20px 0 12px;font-family:var(--mono);font-size:.72rem;color:var(--muted)}
.clear-btn{background:none;border:1px solid var(--border);border-radius:var(--r-sm);padding:3px 9px;font-family:var(--mono);font-size:.69rem;color:var(--ink);cursor:pointer}
.clear-btn:hover{border-color:var(--leaf);color:var(--leaf)}

/* Section Group & Item Cards */
.sec-block{margin-bottom:32px;scroll-margin-top:190px}
.sec-block[hidden]{display:none}
.panel-head{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:8px 14px;padding-bottom:9px;margin-bottom:14px;border-bottom:2px solid var(--border)}
.panel-head-l{display:flex;align-items:center;gap:9px}
.panel-dot{width:10px;height:10px;border-radius:50%;flex-shrink:0}
.panel-head h2{font-family:var(--serif);font-size:1.45rem;font-weight:500;margin:0}
.panel-head p{margin:0;font-size:.82rem;color:var(--muted)}
.items{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:11px}

.item{padding:19px 21px;background:var(--surface);border:1px solid var(--border);border-radius:var(--r-lg);box-shadow:var(--shadow);display:grid;grid-template-columns:1fr;gap:12px;transition:border-color .15s ease}
@media (min-width:760px){.item.has-metric{grid-template-columns:1fr auto;align-items:start;gap:18px}}
.item:hover{border-color:var(--border-hover)}
.item[hidden]{display:none}
.item-main{display:flex;flex-direction:column;gap:8px;min-width:0}
.item-top{display:flex;flex-wrap:wrap;align-items:center;gap:6px 9px;font-family:var(--mono);font-size:.71rem;color:var(--muted)}
.item-no{font-weight:600}
.item-title{font-family:var(--serif);font-size:1.18rem;font-weight:500;line-height:1.3;margin:0;max-width:68ch}
.item-title a{text-decoration:none}
.item-title a:hover{color:var(--accent)}
.item-sum{margin:0;font-size:.92rem;line-height:1.65;color:var(--muted);max-width:82ch}
.item-foot{display:flex;flex-wrap:wrap;align-items:center;gap:8px 14px;padding-top:4px;font-family:var(--mono);font-size:.71rem}
.item-src{color:var(--leaf);text-decoration:none;font-weight:500}
.item-src:hover{text-decoration:underline}
.act-link{background:none;border:none;padding:0;font:inherit;color:var(--muted);cursor:pointer}
.act-link:hover{color:var(--ink);text-decoration:underline}
.item-ents{display:flex;flex-wrap:wrap;gap:5px}
.item-ent{background:var(--surface-2);border:1px solid var(--border);border-radius:4px;padding:1px 6px;font-family:var(--sans);font-style:italic;font-size:.72rem;color:var(--muted);cursor:pointer}
.item-ent:hover{border-color:var(--leaf);color:var(--ink)}

/* Right-Margin Quantitative Metric & Bookmark */
.item-rail{display:flex;align-items:center;gap:8px;justify-content:space-between}
@media (min-width:760px){.item-rail{flex-direction:column;align-items:flex-end;justify-content:flex-start;min-width:118px}}
.stat-box{padding:6px 10px;border-radius:var(--r-md);background:var(--paper);border:1px solid var(--border);text-align:left}
@media (min-width:760px){.stat-box{text-align:right;max-width:155px}}
.stat-val{font-family:var(--mono);font-size:.76rem;font-weight:600;color:var(--ink);line-height:1.25}
.stat-lbl{font-family:var(--mono);font-size:.62rem;letter-spacing:.05em;text-transform:uppercase;color:var(--muted);margin-top:2px}
.save-btn{display:inline-flex;align-items:center;gap:5px;padding:6px 9px;border-radius:var(--r-md);border:1px solid var(--border);background:var(--paper);color:var(--muted);font-family:var(--mono);font-size:.69rem;cursor:pointer;transition:all .15s ease}
.save-btn:hover{border-color:var(--leaf);color:var(--ink)}
.save-btn.saved{background:var(--accent-soft);border-color:var(--leaf);color:var(--accent);font-weight:600}
.save-btn svg{width:14px;height:14px}
.save-btn.saved svg{fill:currentColor}

/* Compact Triage Mode (BioIntel 120-item speed mode) */
.compact-mode .items{gap:6px}
.compact-mode .item{padding:11px 15px;gap:6px;cursor:pointer}
.compact-mode .item-title{font-size:1rem}
.compact-mode .item-sum,.compact-mode .item-ents,.compact-mode .stat-lbl{display:none}
.compact-mode .item.expanded .item-sum,.compact-mode .item.expanded .item-ents{display:flex;display:block}
.compact-mode .item.expanded .item-ents{display:flex}
.compact-mode .item-main{cursor:pointer}
.compact-mode .stat-box{padding:3px 8px}

.panel-empty{margin:0;padding:36px 20px;text-align:center;color:var(--muted);font-size:.86rem;background:var(--surface);border:1px dashed var(--border);border-radius:var(--r-lg)}
.issuenav{display:grid;grid-template-columns:1fr;gap:12px;margin:40px 0 54px}
@media (min-width:640px){.issuenav{grid-template-columns:repeat(3,1fr)}}
.navcard{display:flex;flex-direction:column;gap:3px;padding:14px 16px;background:var(--surface);border:1px solid var(--border);border-radius:var(--r-lg);text-decoration:none;transition:border-color .15s ease}
.navcard:hover{border-color:var(--leaf)}
.navcard .k{font-family:var(--mono);font-size:.66rem;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
.navcard .v{font-size:.9rem;font-weight:500}

@media print{
  .site-header,.dateline,.triage-dock,.intel-strip,.feed-bar,.issuenav,.icon-btn,.save-btn,.act-link,.drawer,.drawer-backdrop,.toast{display:none!important}
  .sec-block[hidden],.item[hidden]{display:block!important}
  .compact-mode .item-sum{display:block!important}
  body{background:#fff;color:#000}
  .item,.lead-card,.note-card{break-inside:avoid;border-color:#ccc;box-shadow:none}
  .item-title a::after{content:" (" attr(href) ")";font:8pt var(--mono);color:#555;word-break:break-all}
}
"""

# =============================================================================
# SHARED JS (Theme + Mobile Menu + Global Saved Reading Queue Drawer + Toast)
# =============================================================================
HEAD_JS = r"""
(function(){try{var s=localStorage.getItem('abt-theme');var t=s||(window.matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light');document.documentElement.setAttribute('data-theme',t)}catch(e){}})();
"""

SHELL_JS = r"""
(function(){
var QUEUE_KEY='abt-queue-v1';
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

function escHtml(s){
  return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}
function loadQueue(){
  try{var raw=localStorage.getItem(QUEUE_KEY);return raw?JSON.parse(raw):[]}catch(e){return []}
}
function saveQueue(list){
  try{localStorage.setItem(QUEUE_KEY,JSON.stringify(list))}catch(e){}
}
var toastTimer=null;
function toast(msg){
  var el=document.getElementById('abtToast');
  if(!el)return;
  el.textContent=msg;
  el.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer=setTimeout(function(){el.classList.remove('show')},2200);
}
function copyText(txt,okMsg){
  if(navigator.clipboard&&navigator.clipboard.writeText){
    navigator.clipboard.writeText(txt).then(function(){toast(okMsg)}).catch(function(){fallbackCopy(txt,okMsg)});
  }else{fallbackCopy(txt,okMsg)}
}
function fallbackCopy(txt,okMsg){
  var ta=document.createElement('textarea');
  ta.value=txt;ta.style.position='fixed';ta.style.opacity='0';
  document.body.appendChild(ta);ta.select();
  try{document.execCommand('copy');toast(okMsg)}catch(e){toast('Copy failed')}
  document.body.removeChild(ta);
}
function formatBibtex(it){
  var slug=(it.id||'item').replace(/[^a-zA-Z0-9_]/g,'_');
  var yr=(it.date||'2026').slice(0,4);
  return '@article{agbiotech_'+slug+',\n  title = {'+it.title+'},\n  journal = {'+it.source+'},\n  year = {'+yr+'},\n  url = {'+it.url+'}\n}';
}
function renderQueueUI(){
  var q=loadQueue();
  var badge=document.getElementById('queueBadge');
  if(badge){
    badge.textContent=String(q.length);
    badge.classList.toggle('has-items',q.length>0);
  }
  var body=document.getElementById('queueBody');
  if(body){
    if(!q.length){
      body.innerHTML='<div class="drawer-empty">No saved papers yet.<br>Click <strong>Save</strong> on any briefing item to build a cross-issue reading list.</div>';
    }else{
      body.innerHTML=q.map(function(it){
        return '<div class="q-item"><div class="q-item-top"><span>'+escHtml(it.section)+' &middot; '+escHtml(it.source)+'</span><span>'+escHtml(it.issue||'')+'</span></div>'
          +'<a class="q-item-title" href="'+escHtml(it.url)+'" target="_blank" rel="noopener">'+escHtml(it.title)+'</a>'
          +'<div class="q-item-acts"><button type="button" data-qbib="'+escHtml(it.id)+'">BibTeX</button>'
          +'<button type="button" data-qmd="'+escHtml(it.id)+'">Markdown</button>'
          +'<button type="button" class="rm" data-qrm="'+escHtml(it.id)+'">Remove</button></div></div>';
      }).join('');
    }
  }
  document.querySelectorAll('.save-btn[data-id]').forEach(function(b){
    var has=q.some(function(x){return x.id===b.dataset.id});
    b.classList.toggle('saved',has);
    b.setAttribute('aria-pressed',has?'true':'false');
    var sp=b.querySelector('span');
    if(sp)sp.textContent=has?'Saved':'Save';
  });
}
function openDrawer(on){
  var bd=document.getElementById('drawerBackdrop'),dr=document.getElementById('queueDrawer');
  if(!bd||!dr)return;
  if(on)renderQueueUI();
  bd.classList.toggle('open',on);
  dr.classList.toggle('open',on);
  dr.setAttribute('aria-hidden',on?'false':'true');
}
var qBtn=document.getElementById('queueToggle');
if(qBtn)qBtn.addEventListener('click',function(){openDrawer(true)});
var qClose=document.getElementById('drawerClose');
if(qClose)qClose.addEventListener('click',function(){openDrawer(false)});
var qBd=document.getElementById('drawerBackdrop');
if(qBd)qBd.addEventListener('click',function(){openDrawer(false)});
var qBody=document.getElementById('queueBody');
if(qBody)qBody.addEventListener('click',function(e){
  var t=e.target;
  var q=loadQueue();
  if(t.dataset.qrm){
    q=q.filter(function(x){return x.id!==t.dataset.qrm});
    saveQueue(q);renderQueueUI();
    if(window.__abtRefreshSaved)window.__abtRefreshSaved();
    toast('Removed from reading queue');
  }else if(t.dataset.qbib){
    var it=q.find(function(x){return x.id===t.dataset.qbib});
    if(it)copyText(formatBibtex(it),'Copied BibTeX');
  }else if(t.dataset.qmd){
    var it2=q.find(function(x){return x.id===t.dataset.qmd});
    if(it2)copyText('- **'+it2.title+'** (*'+it2.source+'*, '+it2.date+') — '+it2.url,'Copied Markdown');
  }
});
var btnCopyMd=document.getElementById('queueCopyMd');
if(btnCopyMd)btnCopyMd.addEventListener('click',function(){
  var q=loadQueue();
  if(!q.length){toast('Queue is empty');return}
  var md='### AgBioTech Reading Queue\n'+q.map(function(it){
    return '- **'+it.title+'** (*'+it.source+'*, '+it.date+') — '+it.url;
  }).join('\n');
  copyText(md,'Copied '+q.length+' items as Markdown');
});
var btnCopyBib=document.getElementById('queueCopyBib');
if(btnCopyBib)btnCopyBib.addEventListener('click',function(){
  var q=loadQueue();
  if(!q.length){toast('Queue is empty');return}
  copyText(q.map(formatBibtex).join('\n\n'),'Copied '+q.length+' BibTeX entries');
});
var btnClear=document.getElementById('queueClear');
if(btnClear)btnClear.addEventListener('click',function(){
  saveQueue([]);renderQueueUI();
  if(window.__abtRefreshSaved)window.__abtRefreshSaved();
  toast('Reading queue cleared');
});
document.addEventListener('keydown',function(e){
  if(e.key==='Escape')openDrawer(false);
});
window.ABT={loadQueue:loadQueue,saveQueue:saveQueue,renderQueueUI:renderQueueUI,toast:toast,copyText:copyText,formatBibtex:formatBibtex};
renderQueueUI();
})();
"""

# =============================================================================
# INDEX PAGE JS
# =============================================================================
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
    return `no ${i.no} ${i.date} ${i.month} ${i.title} ${i.summary || ""} ${i.tags.join(" ")}`.toLowerCase().includes(q);
  });
  return state.sort === "newest" ? list : list.slice().reverse();
}
function renderPills(){
  elPills.innerHTML = TOPICS.map((t) => {
    const n = t.tag ? ISSUES.filter((i) => i.tags.includes(t.tag)).length : ISSUES.length;
    return `<button class="pill${state.topic === t.key ? " active" : ""}" type="button" role="tab" aria-selected="${state.topic === t.key}" data-topic="${esc(t.key)}">${esc(t.label)}<span class="n">${n}</span></button>`;
  }).join("");
}
function miniBar(segs){
  if (!segs || !segs.length) return "";
  return `<span class="issue-mini-bar" aria-hidden="true">${segs.map((s) => `<span style="width:${s.pct}%;background:${s.c}"></span>`).join("")}</span>`;
}
function card(i){
  return `<a class="issue" href="briefings/briefing_${i.iso.replaceAll("-", "_")}.html"><div class="issue-top"><span class="issue-no">NO. ${i.no}</span><span class="issue-date">${esc(i.date)}</span></div><h3 class="issue-title">${i.html}</h3><div class="issue-bot">${i.tags.map((t) => `<span class="tag">${esc(t)}</span>`).join("")}<span class="issue-count">${miniBar(i.segs)}<span>${i.items} items &#8594;</span></span></div></a>`;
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

# =============================================================================
# DAILY BRIEFING PAGE JS (Section tabs, All view, Epistemic filters, Search,
# Species/Gene spotlight, Compact density, BibTeX/MD copy, Queue toggle)
# =============================================================================
ISSUE_JS = r"""
(function(){
var ISSUE_LABEL = __ISSUE_LABEL__;
var st = {
  sec: 'all',
  q: '',
  peerOnly: false,
  hidePre: false,
  hideClaim: false,
  hideAra: false,
  savedOnly: false,
  entity: '',
  compact: false
};
var tabs = [].slice.call(document.querySelectorAll('.stab[data-sec]'));
var blocks = [].slice.call(document.querySelectorAll('.sec-block[data-sec]'));
var items = [].slice.call(document.querySelectorAll('li.item[data-id]'));
var feedRoot = document.getElementById('feedRoot');
var elSearch = document.getElementById('issueSearch');
var elStatus = document.getElementById('feedStatus');
var elClear = document.getElementById('clearFilters');
var elEmptyAll = document.getElementById('emptyAll');

function savedSet(){
  var q = window.ABT ? window.ABT.loadQueue() : [];
  var s = new Set();
  q.forEach(function(x){ s.add(x.id); });
  return s;
}

function itemMatches(li, saved){
  if (st.peerOnly && li.dataset.ev !== 'peer') return false;
  var fl = (li.dataset.flags || '').split(',').filter(Boolean);
  if (st.hidePre && fl.indexOf('preprint') !== -1) return false;
  if (st.hideClaim && fl.indexOf('claim') !== -1) return false;
  if (st.hideAra && fl.indexOf('arabidopsis') !== -1) return false;
  if (st.savedOnly && !saved.has(li.dataset.id)) return false;
  if (st.entity){
    var ents = (li.dataset.ents || '').toLowerCase().split('|');
    if (ents.indexOf(st.entity.toLowerCase()) === -1) return false;
  }
  if (st.q){
    if ((li.dataset.hay || '').indexOf(st.q) === -1) return false;
  }
  return true;
}

function apply(){
  var saved = savedSet();
  var totalMatch = 0;
  var countsBySec = {};
  var totalsBySec = {};

  blocks.forEach(function(b){
    var k = b.dataset.sec;
    countsBySec[k] = 0;
    totalsBySec[k] = 0;
  });

  items.forEach(function(li){
    var k = li.dataset.sec;
    totalsBySec[k] = (totalsBySec[k] || 0) + 1;
    var ok = itemMatches(li, saved);
    if (ok) countsBySec[k] = (countsBySec[k] || 0) + 1;
    var visible = ok && (st.sec === 'all' || st.sec === k);
    li.hidden = !visible;
    if (visible) totalMatch++;
  });

  var hasFilter = !!(st.q || st.peerOnly || st.hidePre || st.hideClaim || st.hideAra || st.savedOnly || st.entity);
  var allFilteredTotal = Object.keys(countsBySec).reduce(function(a, k){ return a + countsBySec[k]; }, 0);

  blocks.forEach(function(b){
    var k = b.dataset.sec;
    var secVis = (st.sec === 'all' || st.sec === k);
    var c = countsBySec[k] || 0;
    if (st.sec === 'all' && hasFilter && c === 0){
      b.hidden = true;
    } else {
      b.hidden = !secVis;
    }
    var emptyP = b.querySelector('.panel-empty');
    if (emptyP) emptyP.hidden = !(secVis && c === 0 && totalsBySec[k] > 0);
  });

  tabs.forEach(function(t){
    var k = t.dataset.sec;
    var on = (st.sec === k);
    t.classList.toggle('active', on);
    t.setAttribute('aria-selected', on ? 'true' : 'false');
    var nEl = t.querySelector('.n');
    if (nEl){
      if (k === 'all'){
        nEl.textContent = hasFilter ? (allFilteredTotal + '/' + items.length) : String(items.length);
      } else {
        var tot = totalsBySec[k] || 0;
        var cur = countsBySec[k] || 0;
        nEl.textContent = hasFilter ? (cur + '/' + tot) : String(tot);
      }
    }
  });

  // Update epistemic buttons
  var mapBtn = [
    ['fPeer', st.peerOnly, 'active-peer'],
    ['fPre', st.hidePre, 'active-pre'],
    ['fClaim', st.hideClaim, 'active-claim'],
    ['fAra', st.hideAra, 'active-ara'],
    ['fSaved', st.savedOnly, 'active-saved']
  ];
  mapBtn.forEach(function(r){
    var el = document.getElementById(r[0]);
    if (!el) return;
    el.classList.toggle(r[2], r[1]);
    el.setAttribute('aria-pressed', r[1] ? 'true' : 'false');
  });

  // Update spotlight pills
  document.querySelectorAll('.ent-pill[data-ent]').forEach(function(p){
    p.classList.toggle('active', st.entity && p.dataset.ent.toLowerCase() === st.entity.toLowerCase());
  });

  if (elStatus){
    var parts = ['Showing ' + totalMatch + ' of ' + items.length + ' items'];
    if (st.entity) parts.push('entity: ' + st.entity);
    if (st.q) parts.push('query: "' + st.q + '"');
    elStatus.textContent = parts.join(' · ');
  }
  if (elClear) elClear.hidden = !(hasFilter || st.sec !== 'all');
  if (elEmptyAll) elEmptyAll.hidden = totalMatch > 0;
}

function setSec(k, scrollToFeed){
  st.sec = k;
  apply();
  try { history.replaceState(null, '', k === 'all' ? location.pathname + location.search : '#' + k); } catch(e) {}
  if (scrollToFeed && feedRoot){
    var dock = document.getElementById('triageDock');
    if (dock) dock.scrollIntoView({behavior: 'smooth', block: 'start'});
  }
}

tabs.forEach(function(t){
  t.addEventListener('click', function(){ setSec(t.dataset.sec, false); });
});

// Coverage pulse & clickable signal notes jump straight to section
document.querySelectorAll('[data-jump-sec]').forEach(function(el){
  el.addEventListener('click', function(e){
    e.preventDefault();
    setSec(el.dataset.jumpSec, true);
  });
});

if (elSearch){
  elSearch.addEventListener('input', function(){
    st.q = elSearch.value.trim().toLowerCase();
    apply();
  });
}

function bindToggle(id, prop){
  var el = document.getElementById(id);
  if (!el) return;
  el.addEventListener('click', function(){
    st[prop] = !st[prop];
    if (prop === 'peerOnly' && st.peerOnly){ st.hidePre = false; st.hideClaim = false; }
    else if ((prop === 'hidePre' || prop === 'hideClaim') && st[prop]){ st.peerOnly = false; }
    apply();
  });
}
bindToggle('fPeer', 'peerOnly');
bindToggle('fPre', 'hidePre');
bindToggle('fClaim', 'hideClaim');
bindToggle('fAra', 'hideAra');
bindToggle('fSaved', 'savedOnly');

// Species / Gene spotlight & inline entity pills
document.addEventListener('click', function(e){
  var ep = e.target.closest('.ent-pill[data-ent], .item-ent[data-ent]');
  if (ep){
    var val = ep.dataset.ent;
    st.entity = (st.entity.toLowerCase() === val.toLowerCase()) ? '' : val;
    apply();
    return;
  }
  var saveBtn = e.target.closest('.save-btn[data-id]');
  if (saveBtn && window.ABT){
    var li = saveBtn.closest('li.item');
    var q = window.ABT.loadQueue();
    var idx = q.findIndex(function(x){ return x.id === saveBtn.dataset.id; });
    if (idx !== -1){
      q.splice(idx, 1);
      window.ABT.toast('Removed from reading queue');
    } else {
      q.unshift({
        id: saveBtn.dataset.id,
        title: li.dataset.title,
        source: li.dataset.source,
        date: li.dataset.date,
        url: li.dataset.url,
        section: li.dataset.secname,
        issue: ISSUE_LABEL
      });
      window.ABT.toast('Saved to reading queue');
    }
    window.ABT.saveQueue(q);
    window.ABT.renderQueueUI();
    if (st.savedOnly) apply();
    return;
  }
  var bibBtn = e.target.closest('.act-bib');
  if (bibBtn && window.ABT){
    var li2 = bibBtn.closest('li.item');
    window.ABT.copyText(window.ABT.formatBibtex({
      id: li2.dataset.id, title: li2.dataset.title, source: li2.dataset.source, date: li2.dataset.date, url: li2.dataset.url
    }), 'Copied BibTeX');
    return;
  }
  var mdBtn = e.target.closest('.act-md');
  if (mdBtn && window.ABT){
    var li3 = mdBtn.closest('li.item');
    window.ABT.copyText('- **' + li3.dataset.title + '** (*' + li3.dataset.source + '*, ' + li3.dataset.date + ') — ' + li3.dataset.url, 'Copied Markdown');
    return;
  }
  // In compact mode, clicking anywhere on item card (outside links/buttons) toggles summary expansion
  if (st.compact){
    var cardLi = e.target.closest('li.item');
    if (cardLi && !e.target.closest('a,button')){
      cardLi.classList.toggle('expanded');
    }
  }
});

if (elClear){
  elClear.addEventListener('click', function(){
    st.sec = 'all'; st.q = ''; st.peerOnly = false; st.hidePre = false; st.hideClaim = false; st.hideAra = false; st.savedOnly = false; st.entity = '';
    if (elSearch) elSearch.value = '';
    apply();
  });
}
var resetEmptyBtn = document.getElementById('resetEmptyAll');
if (resetEmptyBtn && elClear) resetEmptyBtn.addEventListener('click', function(){ elClear.click(); });

// Density toggle
var dEdit = document.getElementById('dEditorial'), dComp = document.getElementById('dCompact');
function setDensity(isCompact){
  st.compact = isCompact;
  if (feedRoot) feedRoot.classList.toggle('compact-mode', isCompact);
  if (dEdit){ dEdit.classList.toggle('active', !isCompact); dEdit.setAttribute('aria-pressed', !isCompact ? 'true' : 'false'); }
  if (dComp){ dComp.classList.toggle('active', isCompact); dComp.setAttribute('aria-pressed', isCompact ? 'true' : 'false'); }
  try { localStorage.setItem('abt-density', isCompact ? 'compact' : 'editorial'); } catch(e) {}
}
if (dEdit) dEdit.addEventListener('click', function(){ setDensity(false); });
if (dComp) dComp.addEventListener('click', function(){ setDensity(true); });
try { setDensity(localStorage.getItem('abt-density') === 'compact'); } catch(e) {}

// Keyboard shortcuts: / search, 0 = All, 1..6 = sections
document.addEventListener('keydown', function(e){
  if (e.metaKey || e.ctrlKey || e.altKey) return;
  var inInput = /input|textarea/i.test(e.target.tagName);
  if (e.key === '/' && !inInput && elSearch){ e.preventDefault(); elSearch.focus(); return; }
  if (e.key === 'Escape' && document.activeElement === elSearch){ elSearch.value = ''; st.q = ''; elSearch.blur(); apply(); return; }
  if (inInput) return;
  if (e.key === '0'){ setSec('all', false); return; }
  var n = +e.key;
  if (n >= 1 && n < tabs.length){ setSec(tabs[n].dataset.sec, false); }
});

window.__abtRefreshSaved = function(){ if (st.savedOnly) apply(); };

// Honor initial hash (#plant, #biotech, etc.)
var h = (location.hash || '').slice(1);
if (h && tabs.some(function(t){ return t.dataset.sec === h; })){
  st.sec = h;
}
apply();
})();
"""


# =============================================================================
# TEXT, EPISTEMIC, ENTITY & METRIC HELPERS
# =============================================================================
def plain(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s))).strip()


def domain(url):
    d = urlparse(url).netloc.lower()
    return d[4:] if d.startswith("www.") else d


def fmt(d, long=True):
    return d.strftime("%A, %-d %B %Y") if long else d.strftime("%-d %b %Y")


def words(data):
    txt = plain(data["lead"]["summary"]) + " " + " ".join(
        plain(i["summary"]) for v in data["sections"].values() for i in v
    )
    return len(txt.split())


ABBREV_RE = re.compile(
    r"\b(?:H\.R|U\.S|U\.K|E\.U|Dr|Mr|Mrs|Ms|Prof|St|vs|sp|spp|var|subsp|cv|Fig|No|Eq|Vol|Inc|Ltd|Co|Corp|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec|p\.m|a\.m|et al|e\.g|i\.e)\.",
    re.IGNORECASE,
)


def clip(text, limit=300):
    """Sentence-aware summary clipper that never splits on abbreviations like H.R. 11270."""
    t = plain(text)
    if len(t) <= limit:
        return t
    # Mask dots inside common abbreviations and initials before splitting sentences
    masked = ABBREV_RE.sub(lambda m: m.group(0).replace(".", "\x00"), t)
    masked = re.sub(r"\b([A-Z])\.(?=\s*[A-Z0-9])", lambda m: m.group(1) + "\x00", masked)
    sents = [s.replace("\x00", ".") for s in re.split(r"(?<=[.!?])\s+", masked) if s.strip()]
    out = ""
    for s in sents:
        cand = f"{out} {s}".strip() if out else s
        if len(cand) <= limit:
            out = cand
        else:
            break
    if out and len(out) >= 95:
        return out
    cut = t[:limit].rsplit(" ", 1)[0].rstrip(" ,;:-")
    return cut + "…"


def clip_chars(text, limit=155):
    t = plain(text)
    if len(t) <= limit:
        return t
    cut = t[:limit].rsplit(" ", 1)[0].rstrip(" ,;:.")
    return cut + "…"


def month_slug(d):
    return d.strftime("%b-%Y").lower()


ACADEMIC_URL_HINTS = (
    "doi.org", "pubmed", "ncbi.nlm.nih.gov", "nature.com", "science.org",
    "springer.com", "wiley.com", "sciencedirect.com", "elsevier.com",
    "academic.oup.com", "oup.com", "frontiersin.org", "mdpi.com", "plos.org",
    "pnas.org", "cell.com", "apsjournals", "apsnet.org", "tandfonline.com",
    "cambridge.org", "biomedcentral.com", "plantphysiol", "plantcell",
    "newphytologist", "jstor.org", "journals.", "annualreviews.org",
    "oxfordjournals", "bmcplantbiol", "g3journal", "genetics.org",
)

PREPRINT_HINTS = (
    "preprint", "not peer reviewed", "not peer-reviewed", "biorxiv",
    "medrxiv", "arxiv", "research square", "ssrn", "preprints.org",
)

CLAIM_HINTS = (
    "company claim", "company-reported", "company data", "company announcement",
    "company says", "company reports", "press release", "pr newswire",
    "business wire", "globenewswire", "accesswire", "newsfile",
    "not independently verified", "own estimates", "self-reported",
    "vendor claim", "unverified company",
)

PARTIAL_HINTS = (
    "title and listing", "abstract only", "paywall", "could be checked",
    "trade outlet", "not independently checked", "not checked against official",
    "listing details",
)

PRAIRIE_HINTS = (
    "prairie", "saskatchewan", "alberta", "manitoba", "aafc",
    "indian head", "regina", "saskatoon", "western canada",
)

ARABIDOPSIS_LIMIT_HINTS = (
    "only", "confined to", "limited to", "arabidopsis proteins", "model",
    "not tested in crops", "relevance to crops", "not yet tested",
    "shown in arabidopsis", "arabidopsis-only",
)


def detect_epistemic(item, sec_key):
    """Auto-detect epistemic status and caveat flags from existing JSON fields."""
    src_low = plain(item.get("source", "")).lower()
    sum_low = plain(item.get("summary", "")).lower()
    tit_low = plain(item.get("title", "")).lower()
    url_low = (item.get("url", "") or "").lower()
    combined = f"{src_low} {sum_low}"

    flags = []
    if any(h in combined or h in url_low for h in PREPRINT_HINTS):
        flags.append("preprint")
    if "arabidopsis" in f"{tit_low} {sum_low}" and any(h in sum_low for h in ARABIDOPSIS_LIMIT_HINTS):
        flags.append("arabidopsis")
    if any(h in combined for h in CLAIM_HINTS):
        flags.append("claim")
    if any(h in sum_low for h in PARTIAL_HINTS):
        flags.append("partial")
    if any(h in f"{tit_low} {sum_low} {src_low}" for h in PRAIRIE_HINTS):
        flags.append("prairies")

    # Classify primary evidence category (strict: don't call policy/market news "Peer-reviewed")
    if "preprint" in flags:
        ev = "preprint"
    elif "claim" in flags:
        ev = "claim"
    elif "partial" in flags:
        ev = "partial"
    else:
        is_acad_url = any(h in url_low for h in ACADEMIC_URL_HINTS)
        is_acad_sec = sec_key in ("plant", "methods", "seed", "diagnostics") and not any(
            w in src_low for w in ("news", "journal", "times", "post", "reuters", "bloomberg", "wire", "central", "pro", "standard", "voter", "canada", "observer", "farmer", "producer")
            if w != "journal" or "high plains journal" in src_low or "wall street journal" in src_low
        )
        if is_acad_url or (is_acad_sec and "http" in url_low and sec_key != "ag"):
            ev = "peer"
        elif sec_key == "biotech" and is_acad_url:
            ev = "peer"
        else:
            ev = "news"

    return ev, flags


NON_ENTITY_ITALICS = {
    "in vitro", "in vivo", "in planta", "in silico", "ex vivo", "de novo",
    "et al.", "et al", "per se", "sensu stricto", "ad libitum", "via",
    "versus", "vs", "vs.", "cis", "trans", "de facto", "a priori",
    "a posteriori", "in situ", "ex situ", "inter alia", "status quo",
    "bona fide", "f1", "f2", "t0", "t1", "t2",
}


def extract_entities(item):
    """Extract biological species, genera, pathogens and genes from <i> tags."""
    raw = f"{item.get('title', '')} {item.get('summary', '')}"
    found = []
    seen = set()
    for m in re.findall(r"<i>([^<]+)</i>", raw):
        clean = re.sub(r"\s+", " ", html.unescape(m)).strip(" .,;:()[]{}\"'")
        low = clean.lower()
        if not clean or len(clean) < 2 or len(clean) > 40:
            continue
        if len(clean.split()) > 3:
            continue
        if low in NON_ENTITY_ITALICS:
            continue
        if low not in seen:
            seen.add(low)
            found.append(clean)
    return found


METRIC_PATTERNS = [
    # Fold / speedup multipliers: 17.4x, 48.5×, 3.2-fold
    re.compile(r"\b(\d+(?:,\d{3})*(?:\.\d+)?\s*(?:×|x|-fold|fold))\b", re.IGNORECASE),
    # Ranges of percentages: 1.5% to 10.8%
    re.compile(r"\b(\d+(?:\.\d+)?%\s*(?:to|-)\s*\d+(?:\.\d+)?%)"),
    # Single percentages: 39%, 32.9%
    re.compile(r"\b(\d+(?:\.\d+)?%)"),
    # Temperatures: 3 °C, 27 to 30 °C
    re.compile(r"\b(\d+(?:\.\d+)?\s*(?:to\s*\d+(?:\.\d+)?\s*)?°\s*[CF])"),
    # Currency with scale: US$8 billion, €200 million, ₹25,540 crore, 200 million euros
    re.compile(r"((?:US\$|CA\$|C\$|\$|€|£|₹)\s*\d+(?:,\d{3})*(?:\.\d+)?\s*(?:billion|million|thousand|crore|bn|m|k)?)\b", re.IGNORECASE),
    re.compile(r"\b(\d+(?:,\d{3})*(?:\.\d+)?\s*(?:million|billion|crore)\s*(?:euros?|dollars?|tonnes?|hectares?|acres?))\b", re.IGNORECASE),
    # Quantified biological / agronomic counts & units
    re.compile(r"\b(\d+(?:,\d{3})+(?:\.\d+)?\s*(?:kernels?|ears?|hectares?|acres?|tonnes?|accessions?|genotypes?|lines?|isolates?|genes?|loci|snps?|proteins?|samples?|plants?|sites?|trials?|farms?|species|pathogens?))\b", re.IGNORECASE),
    re.compile(r"\b(\d+(?:\.\d+)?\s*(?:bu/ac|t/ha|kg/ha|mg/kg|µM|uM|nM|kb|Mb|Gb|bp|kDa|°))\b"),
]


def extract_metric(item):
    """Extract the strongest concise quantitative figure from an item summary."""
    t = plain(item.get("summary", ""))
    for pat in METRIC_PATTERNS:
        m = pat.search(t)
        if m:
            val = re.sub(r"\s+", " ", m.group(1)).strip()
            # Filter out bare 4-digit years or trivial 0%
            if re.fullmatch(r"(?:19|20)\d{2}", val):
                continue
            if len(val) <= 24:
                return val
            return val[:22].rstrip() + "…"
    return ""


def guess_note_section(label, available_keys):
    """Map 'Also in this issue' note labels to the best matching section key."""
    low = plain(label).lower()
    mapping = [
        ("plant", ("plant", "botany", "physiology", "genomics")),
        ("biotech", ("biotech", "gene edit", "crispr", "biological", "industry")),
        ("ag", ("prairie", "ag", "market", "policy", "crop", "harvest", "trade", "farm", "canola")),
        ("methods", ("method", "tool", "protocol", "phenotyp", "software")),
        ("seed", ("seed", "germination", "dormancy")),
        ("diagnostics", ("diagnostic", "pathogen", "disease", "surveillance", "virus")),
    ]
    for sec_key, hints in mapping:
        if sec_key in available_keys and any(h in low for h in hints):
            return sec_key
    return available_keys[0] if available_keys else "plant"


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
      "trade", "statistics canada", "cfia", "wasde", " eu ", "european", "farm bill", "senate"]),
]


def issue_tags(issue):
    text = " " + plain(issue["lead"].get("title", "")).lower() + " "
    keys, labels = [], []
    for key, label, _name, _kick, _blurb, kws in TAG_RULES:
        if any(kw in text for kw in kws):
            keys.append(key)
            labels.append(label)
    return keys, labels[:3]


# =============================================================================
# SHARED SVG & SHELL COMPONENTS
# =============================================================================
LEAF_SVG = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M11 20A7 7 0 0 1 9.8 6.1C15.5 5 17 4.48 19 2c1 2 2 4.18 2 8 0 5.5-4.78 10-10 10z"/>'
    '<path d="M2 21c0-3 1.85-5.36 5.08-6C9.5 14.52 12 13 13 12"/></svg>'
)
SUN_SVG = (
    '<svg class="icon-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
    'stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/>'
    '<path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>'
)
MOON_SVG = (
    '<svg class="icon-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
    'stroke-linecap="round" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg>'
)
BOOKMARK_SVG = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="m19 21-7-4-7 4V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v16z"/></svg>'
)
ARROW_R = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round" aria-hidden="true"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>'
)
ARROW_D = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round" aria-hidden="true"><line x1="12" y1="5" x2="12" y2="19"/><polyline points="19 12 12 19 5 12"/></svg>'
)
SEARCH_SVG = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">'
    '<circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>'
)


def header(prefix, active=""):
    def lk(href, label, key):
        cur = ' aria-current="page"' if key == active else ""
        return f'<a href="{href}"{cur}>{label}</a>'
    links = (
        lk(f"{prefix}index.html#latest", "Latest", "latest")
        + lk(f"{prefix}index.html#archive", "Archive", "archive")
        + lk(f"{prefix}index.html#topics", "Topics", "topics")
        + lk(f"{prefix}index.html#about", "About", "about")
    )
    return f"""<header class="site-header">
  <div class="wrap">
    <div class="nav-inner">
      <a class="brand" href="{prefix}index.html">
        <span class="brand-mark">{LEAF_SVG}</span>
        <span class="brand-text"><span class="brand-name">AgBioTech Briefing</span><span class="brand-sub">Daily &middot; Plant science &amp; ag</span></span>
      </a>
      <nav class="nav-links" aria-label="Primary">{links}</nav>
      <div class="header-actions">
        <button id="queueToggle" class="icon-btn queue-btn" type="button" aria-label="Open saved reading queue">
          {BOOKMARK_SVG}<span class="q-label">Queue</span><span id="queueBadge" class="q-badge">0</span>
        </button>
        <button id="themeToggle" class="icon-btn" type="button" aria-label="Toggle colour theme">{SUN_SVG}{MOON_SVG}</button>
        <button id="menuBtn" class="icon-btn menu-btn" type="button" aria-label="Open menu" aria-expanded="false" aria-controls="mobileMenu">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M3 6h18M3 12h18M3 18h18"/></svg>
        </button>
      </div>
    </div>
    <nav id="mobileMenu" class="mobile-menu" aria-label="Mobile">{links}</nav>
  </div>
</header>"""


def queue_drawer():
    return """<div id="drawerBackdrop" class="drawer-backdrop"></div>
<aside id="queueDrawer" class="drawer" role="dialog" aria-modal="true" aria-label="Saved reading queue" aria-hidden="true">
  <div class="drawer-head">
    <div>
      <h2>Reading Queue</h2>
      <p>Saved across issues in this browser. Export anytime.</p>
    </div>
    <button id="drawerClose" class="icon-btn" type="button" aria-label="Close reading queue">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M18 6 6 18M6 6l12 12"/></svg>
    </button>
  </div>
  <div id="queueBody" class="drawer-body"></div>
  <div class="drawer-foot">
    <button id="queueCopyMd" class="btn" type="button">Copy Markdown</button>
    <button id="queueCopyBib" class="btn-sm" type="button">BibTeX</button>
    <button id="queueClear" class="btn-sm" type="button">Clear</button>
  </div>
</aside>
<div id="abtToast" class="toast" role="status" aria-live="polite"></div>"""


def footer(prefix, total_issues, total_items, first, latest_href, latest_label):
    return f"""<footer class="site-footer" id="about">
  <div class="wrap">
    <div class="footer-grid">
      <div>
        <div class="footer-brand"><span class="brand-mark">{LEAF_SVG}</span><span>AgBioTech Briefing</span></div>
        <p class="footer-about">A daily reading list of new research and news in plant sciences, biotechnology, agriculture, research methods, seed technology and plant disease diagnostics, with an emphasis on crop genomics and the Canadian prairies. Each source is dated and checked when compiled; summaries flag preprints, company-reported figures and model-system limits. Compiled automatically by Claude.</p>
      </div>
      <div>
        <h2 class="footer-h">Sections</h2>
        <ul class="footer-list">
          <li><a href="{prefix}index.html#latest">Latest issue</a></li>
          <li><a href="{prefix}index.html#archive">Archive</a></li>
          <li><a href="{prefix}index.html#topics">Coverage pillars</a></li>
        </ul>
      </div>
      <div>
        <h2 class="footer-h">Record</h2>
        <ul class="footer-list">
          <li>{total_issues} issues published</li>
          <li>{total_items:,} items reviewed</li>
          <li>Since {fmt(first, False)}</li>
        </ul>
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
<meta name="theme-color" content="#f8f6f0" media="(prefers-color-scheme: light)"><meta name="theme-color" content="#101411" media="(prefers-color-scheme: dark)">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%23133c2b'/%3E%3Cpath d='M16 25c0-7 2-12 8-15-7 0-11 4-12 9-1-3-3-5-6-6 2 3 4 7 4 12z' fill='%23f8f6f0'/%3E%3C/svg%3E">
{FONTS}
<script>{HEAD_JS}</script>
<style>{CSS_BASE}{css}</style></head><body>
{body}
{queue_drawer()}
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


def section_segments(data):
    shown = [sec for sec in SECTIONS if sec[0] in data["sections"]]
    total = sum(len(data["sections"].get(s[0], [])) for s in shown) or 1
    segs = []
    for k, name, _sub, short, color in shown:
        cnt = len(data["sections"].get(k, []))
        if cnt:
            segs.append({"k": k, "name": name, "short": short, "c": color, "n": cnt, "pct": round(cnt * 100 / total, 1)})
    return shown, segs


def badges_html(ev, flags):
    out = []
    if ev == "peer":
        out.append('<span class="ebadge peer">Peer-reviewed</span>')
    elif ev == "news":
        out.append('<span class="ebadge news">News / Policy</span>')
    for f in flags:
        if f == "preprint":
            out.append('<span class="ebadge preprint">Preprint</span>')
        elif f == "arabidopsis":
            out.append('<span class="ebadge arabidopsis">Arabidopsis-only</span>')
        elif f == "claim":
            out.append('<span class="ebadge claim">Company claim</span>')
        elif f == "partial":
            out.append('<span class="ebadge partial">Partial / Trade</span>')
        elif f == "prairies":
            out.append('<span class="ebadge prairies">Prairies</span>')
    return "".join(out)


# =============================================================================
# RENDER DAILY ISSUE PAGE
# =============================================================================
def render_issue(data, no, total, prev, nxt, first_date, total_items_all, latest_filename):
    d = dt.date.fromisoformat(data["date"])
    lead = data["lead"]
    n_items = sum(len(v) for v in data["sections"].values())
    mins = max(1, round(words(data) / 230))
    _keys, labels = issue_tags(data)
    cat = f'<span class="chip-cat">{labels[0]}</span>' if labels else ""
    lu = html.escape(lead["url"], quote=True)
    shown, segs = section_segments(data)
    avail_keys = [s[0] for s in shown]

    # Collect per-issue epistemic & entity statistics
    ev_counts = Counter()
    flag_counts = Counter()
    entity_counts = Counter()
    entity_display = {}

    sec_blocks = []
    tab_btns = [
        f'<button class="stab active" type="button" role="tab" aria-selected="true" data-sec="all">'
        f'All Sections<span class="n">{n_items}</span></button>'
    ]

    for k, name, sub, short, color in shown:
        items = data["sections"].get(k, [])
        tab_btns.append(
            f'<button class="stab" type="button" role="tab" aria-selected="false" data-sec="{k}">'
            f'<span class="sdot" style="background:{color}"></span>{name}<span class="n">{len(items)}</span></button>'
        )
        lis = []
        for idx, it in enumerate(items, 1):
            idate = dt.date.fromisoformat(it["date"])
            u = html.escape(it["url"], quote=True)
            ev, flags = detect_epistemic(it, k)
            ev_counts[ev] += 1
            for f in flags:
                flag_counts[f] += 1
            ents = extract_entities(it)
            for e in ents:
                low = e.lower()
                entity_counts[low] += 1
                entity_display.setdefault(low, e)
            metric = extract_metric(it)
            item_id = f"{d:%Y%m%d}_{k}_{idx:02d}"
            clean_title = plain(it["title"])
            clean_src = plain(it["source"])
            hay = f"{clean_title} {plain(it['summary'])} {clean_src} {' '.join(ents)} {' '.join(flags)} {ev}".lower()

            ent_chips = "".join(
                f'<button type="button" class="item-ent" data-ent="{html.escape(e, quote=True)}">{html.escape(e)}</button>'
                for e in ents[:4]
            )
            metric_html = (
                f'<div class="stat-box"><div class="stat-val">{html.escape(metric)}</div>'
                f'<div class="stat-lbl">Key figure</div></div>'
            ) if metric else ""

            lis.append(
                f'<li class="item{" has-metric" if metric else ""}" data-id="{item_id}" data-sec="{k}" '
                f'data-secname="{html.escape(short, quote=True)}" data-ev="{ev}" '
                f'data-flags="{",".join(flags)}" data-ents="{html.escape("|".join(ents), quote=True)}" '
                f'data-hay="{html.escape(hay, quote=True)}" data-title="{html.escape(clean_title, quote=True)}" '
                f'data-source="{html.escape(clean_src, quote=True)}" data-date="{it["date"]}" data-url="{u}">'
                f'<div class="item-main">'
                f'<div class="item-top"><span class="item-no" style="color:{color}">{short.upper()} &middot; {idx:02d}</span>'
                f'<span>{it["source"]}</span><time datetime="{it["date"]}">{fmt(idate, False)}</time>'
                f'{badges_html(ev, flags)}</div>'
                f'<h3 class="item-title"><a href="{u}" target="_blank" rel="noopener">{it["title"]}</a></h3>'
                f'<p class="item-sum">{it["summary"]}</p>'
                f'<div class="item-foot">'
                f'<a class="item-src" href="{u}" target="_blank" rel="noopener">Read at {html.escape(domain(it["url"]))} &#8599;</a>'
                f'<button type="button" class="act-link act-bib">BibTeX</button>'
                f'<button type="button" class="act-link act-md">Markdown</button>'
                f'{f"<div class=item-ents>{ent_chips}</div>" if ent_chips else ""}'
                f'</div></div>'
                f'<div class="item-rail">{metric_html}'
                f'<button type="button" class="save-btn" data-id="{item_id}" aria-pressed="false">{BOOKMARK_SVG}<span>Save</span></button>'
                f'</div></li>'
            )

        inner = (
            f'<ol class="items">{"".join(lis)}</ol>'
            f'<p class="panel-empty" hidden>No items in {html.escape(name)} match your active filters.</p>'
        ) if lis else '<p class="panel-empty">No items in this section for this issue.</p>'

        sec_blocks.append(
            f'<section class="sec-block" id="s-{k}" data-sec="{k}">'
            f'<div class="panel-head"><div class="panel-head-l">'
            f'<span class="panel-dot" style="background:{color}"></span>'
            f'<h2>{name}</h2></div><p>{sub}</p></div>{inner}</section>'
        )

    # Coverage Pulse card (Atlas touch)
    pulse_segs = "".join(
        f'<button type="button" class="pulse-seg" data-jump-sec="{s["k"]}" style="width:{s["pct"]}%;background:{s["c"]}" '
        f'title="{html.escape(s["name"])}: {s["n"]} items" aria-label="Jump to {html.escape(s["name"])} ({s["n"]} items)"></button>'
        for s in segs
    )
    pulse_leg = "".join(
        f'<button type="button" class="pulse-item" data-jump-sec="{s["k"]}">'
        f'<span class="pulse-dot" style="background:{s["c"]}"></span>'
        f'<span class="pulse-name">{html.escape(s["short"])}</span>'
        f'<span class="pulse-cnt">{s["n"]}</span></button>'
        for s in segs
    )
    pulse_card = (
        f'<div class="card pulse-card">'
        f'<div class="pulse-head"><span>Coverage Pulse</span><strong>{n_items} items &middot; {len(shown)} domains</strong></div>'
        f'<div class="pulse-bar">{pulse_segs}</div>'
        f'<div class="pulse-legend">{pulse_leg}</div></div>'
    )

    # Clickable "Also in this issue" signal cards
    notes_cards = ""
    for n in lead.get("notes", []):
        target_sec = guess_note_section(n["label"], avail_keys)
        notes_cards += (
            f'<a class="note-card" href="#s-{target_sec}" data-jump-sec="{target_sec}">'
            f'<div class="note-top"><span class="note-kicker">{n["label"]}</span>'
            f'<span class="note-jump">Jump &#8595;</span></div>'
            f'<p>{n["text"]}</p></a>'
        )

    # Evidence Quality Breakdown Bar + Species/Gene Spotlight
    denom = max(1, n_items)
    p_peer = round(ev_counts["peer"] * 100 / denom, 1)
    p_pre = round(ev_counts["preprint"] * 100 / denom, 1)
    p_claim = round(ev_counts["claim"] * 100 / denom, 1)
    p_other = max(0.0, round(100.0 - p_peer - p_pre - p_claim, 1))

    top_ents = entity_counts.most_common(14)
    spot_html = ""
    if top_ents:
        pills_ent = "".join(
            f'<button type="button" class="ent-pill" data-ent="{html.escape(entity_display[low], quote=True)}">'
            f'{html.escape(entity_display[low])}<span class="ec">{cnt}</span></button>'
            for low, cnt in top_ents
        )
        spot_html = f'<div class="spotlight-row"><span class="spot-kicker">Species &amp; Genes</span>{pills_ent}</div>'

    intel_strip = f"""<div class="card intel-strip">
  <div class="ev-row">
    <span class="ev-title">Evidence Mix</span>
    <div class="ev-bar-wrap">
      <div class="ev-bar" aria-hidden="true">
        <span style="width:{p_peer}%;background:#1b7a50" title="Peer-reviewed: {ev_counts['peer']}"></span>
        <span style="width:{p_pre}%;background:#7c52c8" title="Preprints: {ev_counts['preprint']}"></span>
        <span style="width:{p_claim}%;background:#c94238" title="Company claims: {ev_counts['claim']}"></span>
        <span style="width:{p_other}%;background:#c78b2a" title="News / Trade / Partial: {ev_counts['news'] + ev_counts['partial']}"></span>
      </div>
    </div>
    <div class="ev-stats">
      <span><i class="ev-sw" style="background:#1b7a50"></i>Peer {ev_counts['peer']}</span>
      <span><i class="ev-sw" style="background:#7c52c8"></i>Preprint {ev_counts['preprint']}</span>
      <span><i class="ev-sw" style="background:#c94238"></i>Claim {ev_counts['claim']}</span>
      <span><i class="ev-sw" style="background:#c78b2a"></i>News/Trade {ev_counts['news'] + ev_counts['partial']}</span>
    </div>
  </div>
  {spot_html}
</div>"""

    # Epistemic quick-filter buttons (only show caveat toggles when relevant or always keep core toggles)
    ep_btns = [f'<button id="fPeer" class="ep-btn" type="button" aria-pressed="false">Peer-reviewed ({ev_counts["peer"]})</button>']
    if flag_counts["preprint"]:
        ep_btns.append(f'<button id="fPre" class="ep-btn" type="button" aria-pressed="false">Hide preprints ({flag_counts["preprint"]})</button>')
    if flag_counts["claim"]:
        ep_btns.append(f'<button id="fClaim" class="ep-btn" type="button" aria-pressed="false">Hide claims ({flag_counts["claim"]})</button>')
    if flag_counts["arabidopsis"]:
        ep_btns.append(f'<button id="fAra" class="ep-btn" type="button" aria-pressed="false">Crop-validated ({flag_counts["arabidopsis"]} Ara.)</button>')
    ep_btns.append('<button id="fSaved" class="ep-btn" type="button" aria-pressed="false">Saved only</button>')

    # Dateline navigation
    dl_links = []
    if prev:
        dl_links.append(f'<a href="{prev[0]}">&#8592; Prev</a>')
    dl_links.append('<a href="../index.html#archive">All issues</a>')
    if nxt:
        dl_links.append(f'<a href="{nxt[0]}">Next &#8594;</a>')

    nav = ""
    if prev:
        nav += f'<a class="navcard" href="{prev[0]}"><span class="k">Previous issue</span><span class="v">{prev[1]}</span></a>'
    nav += f'<a class="navcard" href="../index.html#archive"><span class="k">Archive</span><span class="v">All {total} briefings</span></a>'
    if nxt:
        nav += f'<a class="navcard" href="{nxt[0]}"><span class="k">Next issue</span><span class="v">{nxt[1]}</span></a>'

    body = f"""{header('../')}
<div class="dateline"><div class="wrap"><div class="dateline-inner">
  <span>Issue No. {no:03d} &middot; {fmt(d)} &middot; {n_items} items checked</span>
  <div class="dateline-links">{"".join(dl_links)}</div>
</div></div></div>
<main>
  <section class="issue-hero"><div class="wrap"><div class="hero-grid">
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
        <span class="foot-note"><span class="dot"></span>{n_items} items &middot; {len(shown)} sections &middot; keys 0&#8211;{len(shown)} &amp; / to search</span>
      </div>
    </article>
    <aside class="hero-side" aria-label="Issue pulse and quick signals">
      {pulse_card}
      {f'<div class="signals-stack">{notes_cards}</div>' if notes_cards else ''}
    </aside>
  </div></div></section>

  <div class="triage-dock" id="triageDock"><div class="wrap"><div class="triage-inner">
    <div class="sec-pills" role="tablist" aria-label="Briefing sections">{"".join(tab_btns)}</div>
    <div class="filter-row">
      <div class="in-search">{SEARCH_SVG}<input id="issueSearch" type="search" placeholder="Filter genes, species… (/)" autocomplete="off" aria-label="Filter items in this briefing"></div>
      <div class="ep-chips">{"".join(ep_btns)}</div>
      <div class="density-switch" role="group" aria-label="Card density">
        <button id="dEditorial" class="dbtn active" type="button" aria-pressed="true">Editorial</button>
        <button id="dCompact" class="dbtn" type="button" aria-pressed="false">Compact</button>
      </div>
    </div>
  </div></div></div>

  <div class="wrap" id="feedRoot">
    {intel_strip}
    <div class="feed-bar">
      <span id="feedStatus">Showing {n_items} of {n_items} items</span>
      <button id="clearFilters" class="clear-btn" type="button" hidden>Reset filters</button>
    </div>
    {"".join(sec_blocks)}
    <div id="emptyAll" class="panel-empty" hidden>
      No items match your active filters. <button id="resetEmptyAll" class="clear-btn" type="button" style="margin-left:8px">Reset filters</button>
    </div>
    <nav class="issuenav" aria-label="Issues">{nav}</nav>
  </div>
</main>
{footer('../', total, total_items_all, first_date, latest_filename, f'No. {total}')}"""

    issue_js = ISSUE_JS.replace("__ISSUE_LABEL__", json.dumps(f"No. {no:03d} ({fmt(d, False)})"))
    title = f"{plain(lead['title'])} | The AgBioTech Briefing, {fmt(d, False)}"
    return document(
        title,
        plain(lead["summary"])[:200],
        f"{SITE}briefings/briefing_{d:%Y_%m_%d}.html",
        CSS_ISSUE,
        body,
        issue_js,
    )


# =============================================================================
# RENDER INDEX / ARCHIVE PAGE
# =============================================================================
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
        _shown, segs = section_segments(issue)
        rows.append({
            "no": no,
            "date": f"{di:%a %-d %b}",
            "shortDate": f"{di:%-d %b}",
            "iso": issue["date"],
            "month": di.strftime("%B %Y"),
            "monthId": month_slug(di),
            "items": sum(len(v) for v in issue["sections"].values()),
            "tags": labels,
            "title": plain(issue["lead"]["title"]),
            "summary": clip(issue["lead"]["summary"], 180),
            "html": issue["lead"]["title"],
            "segs": [{"c": s["c"], "pct": s["pct"]} for s in segs],
        })

    topics = [{"key": "All", "label": "All", "tag": None}]
    for _k, short, name, _kick, _blurb, _kw in TAG_RULES:
        topics.append({"key": name, "label": name, "tag": short})
    counts = {t["tag"]: sum(1 for r in rows if t["tag"] in r["tags"]) for t in topics if t["tag"]}

    pills = "".join(
        f'<button class="pill{" active" if t["key"] == "All" else ""}" type="button" role="tab" '
        f'aria-selected="{"true" if t["key"] == "All" else "false"}" data-topic="{html.escape(t["key"], quote=True)}">'
        f'{html.escape(t["label"])}<span class="n">{n if t["tag"] is None else counts[t["tag"]]}</span></button>'
        for t in topics
    )

    # Recent Issue Timeline Scrubber (most recent 14 issues)
    scrubber_pills = "".join(
        f'<a class="scrub-pill{" latest" if idx == 0 else ""}" href="briefings/briefing_{r["iso"].replace("-", "_")}.html">'
        f'<span class="sn">#{r["no"]:03d}</span><span>{r["shortDate"]}</span><span class="sc">&middot; {r["items"]}</span></a>'
        for idx, r in enumerate(rows[:14])
    )

    # Coverage Pulse for Latest Issue on index.html
    latest_shown, latest_segs = section_segments(latest)
    latest_avail = [s[0] for s in latest_shown]
    hero_pulse_segs = "".join(
        f'<a class="pulse-seg" href="{lp}#{s["k"]}" style="width:{s["pct"]}%;background:{s["c"]}" '
        f'title="{html.escape(s["name"])}: {s["n"]} items" aria-label="Open {html.escape(s["name"])} ({s["n"]} items)"></a>'
        for s in latest_segs
    )
    hero_pulse_leg = "".join(
        f'<a class="pulse-item" href="{lp}#{s["k"]}" style="text-decoration:none">'
        f'<span class="pulse-dot" style="background:{s["c"]}"></span>'
        f'<span class="pulse-name">{html.escape(s["short"])}</span>'
        f'<span class="pulse-cnt">{s["n"]}</span></a>'
        for s in latest_segs
    )

    groups = []
    for r in rows:
        if not groups or groups[-1]["id"] != r["monthId"]:
            groups.append({"id": r["monthId"], "label": r["month"], "cards": []})
        mbar = "".join(f'<span style="width:{s["pct"]}%;background:{s["c"]}"></span>' for s in r["segs"])
        groups[-1]["cards"].append(
            f'<a class="issue" href="briefings/briefing_{r["iso"].replace("-", "_")}.html">'
            f'<div class="issue-top"><span class="issue-no">NO. {r["no"]}</span>'
            f'<span class="issue-date">{r["date"]}</span></div>'
            f'<h3 class="issue-title">{r["html"]}</h3>'
            f'<div class="issue-bot">{"".join(f"<span class=tag>{html.escape(t)}</span>" for t in r["tags"])}'
            f'<span class="issue-count"><span class="issue-mini-bar" aria-hidden="true">{mbar}</span>'
            f'<span>{r["items"]} items &#8594;</span></span></div></a>'
        )
    months_html = "".join(
        f'<section class="month-group" id="{g["id"]}"><div class="month-head"><span>{g["label"]}</span>'
        f'<span>{len(g["cards"])} {"issue" if len(g["cards"]) == 1 else "issues"}</span></div>'
        f'<div class="issues">{"".join(g["cards"])}</div></section>'
        for g in groups
    )

    sig_styles = ["", " wheat", " neutral"]
    signals = ""
    for i, note in enumerate(latest["lead"].get("notes", [])):
        tsec = guess_note_section(note["label"], latest_avail)
        signals += (
            f'<li><a class="signal-link" href="{lp}#{tsec}">'
            f'<div class="sig-tags"><span class="sig-tag{sig_styles[i % 3]}">{note["label"]}</span>'
            f'<span class="sig-jump">Read section &#8594;</span></div>'
            f'<p>{clip_chars(note["text"], 155)}</p></a></li>'
        )

    pillars = "".join(
        f'<button class="pillar" type="button" onclick="jumpToTopic(\'{name}\')">'
        f'<span class="pillar-kicker">{kick}</span><h3>{html.escape(name)}</h3>'
        f'<p>{html.escape(blurb)}</p>'
        f'<span class="pillar-n">{counts[short]} issue{"" if counts[short] == 1 else "s"}</span></button>'
        for _k, short, name, kick, blurb, _kw in TAG_RULES
    )

    _keys, labels = issue_tags(latest)
    cat = f'<span class="chip-cat">{labels[0]}</span>' if labels else ""

    data_js = (
        INDEX_JS
        .replace("__ISSUES__", json.dumps(rows, ensure_ascii=False).replace("</", "<\\/"))
        .replace("__TOPICS__", json.dumps(topics, ensure_ascii=False).replace("</", "<\\/"))
    )

    body = f"""{header('', 'latest')}
<div class="scrubber-wrap"><div class="wrap"><nav class="scrubber" aria-label="Recent issues">
  <span class="scrub-kicker">Editions</span>{scrubber_pills}
</nav></div></div>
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
        <p class="feature-summary">{clip(latest['lead']['summary'], 310)}</p>
        {metrics_html(latest['lead'])}
        <div class="hero-pulse">
          <div class="hero-pulse-head"><span>Issue {n:03d} Coverage Pulse</span><span>{latest_items} items &middot; click a domain to jump</span></div>
          <div class="pulse-bar">{hero_pulse_segs}</div>
          <div class="pulse-legend">{hero_pulse_leg}</div>
        </div>
      </div>
      <div class="feature-foot">
        <a class="btn" href="{lp}">Read Issue {n:03d}{ARROW_R}</a>
        <span class="foot-note"><span class="dot"></span>{latest_items} items &middot; epistemic caveats tagged</span>
      </div>
    </article>
    <aside class="card signals" aria-label="Quick signals from the latest issue">
      <div>
        <div class="signals-head"><h2>Quick Signals</h2><span>{d:%d %b %Y}</span></div>
        <ul class="signal-list">{signals}</ul>
      </div>
      <div class="signals-foot"><a class="btn-outline" href="#archive">Explore full archive ({n} issues){ARROW_D}</a></div>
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
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/></svg><span>Grid</span>
          </button>
        </div>
      </div>
    </div>
    <div class="card toolbar">
      <div class="search-field">
        {SEARCH_SVG}
        <input id="search" type="search" placeholder="Search issues, headlines or keywords… (/)" autocomplete="off" aria-label="Search the archive">
      </div>
      <div class="pills" id="pills" role="tablist" aria-label="Filter by topic">{pills}</div>
    </div>
    <div id="archiveOut" class="list-view">{months_html}</div>
    <div class="empty" id="empty">
      <div class="empty-icon">{SEARCH_SVG}</div>
      <h3>No matching issues</h3>
      <p>Try different keywords, or choose another topic.</p>
      <button class="btn" id="resetFilters" type="button">Reset filters</button>
    </div>
  </div></section>

  <section class="pillars" id="topics"><div class="wrap">
    <div class="sec-head">
      <div><h2 class="sec-title">Coverage Pillars</h2>
      <p class="sec-sub">The six threads the briefing follows. Choose one to filter the archive.</p></div>
      <span class="count-badge">{total_items:,} items reviewed</span>
    </div>
    <div class="pillar-grid">{pillars}</div>
  </div></section>
</main>
{footer('', n, total_items, first, lp, f'No. {n}')}"""

    return document(
        "The AgBioTech Briefing — plant sciences, biotechnology and agriculture, read daily",
        "A daily reading list of new research and news in plant sciences, biotechnology, agriculture, research methods, seed technology and plant disease diagnostics, with an emphasis on crop genomics and the Canadian prairies.",
        SITE,
        CSS_INDEX,
        body,
        data_js,
    )


def main():
    files = sorted(DATA.glob("briefing_*.json"))
    issues = [json.loads(f.read_text(encoding="utf-8")) for f in files]
    OUT.mkdir(exist_ok=True)
    first = dt.date.fromisoformat(issues[0]["date"])
    total_items = sum(sum(len(v) for v in i["sections"].values()) for i in issues)
    latest_d = dt.date.fromisoformat(issues[-1]["date"])
    latest_filename = f"briefing_{latest_d:%Y_%m_%d}.html"

    for idx, data in enumerate(issues):
        def ref(j):
            if 0 <= j < len(issues):
                dj = dt.date.fromisoformat(issues[j]["date"])
                return (f"briefing_{dj:%Y_%m_%d}.html", f"No. {j + 1} · {fmt(dj, False)}")
            return None
        d = dt.date.fromisoformat(data["date"])
        (OUT / f"briefing_{d:%Y_%m_%d}.html").write_text(
            render_issue(data, idx + 1, len(issues), ref(idx - 1), ref(idx + 1), first, total_items, latest_filename),
            encoding="utf-8",
        )
    (ROOT / "index.html").write_text(render_index(issues), encoding="utf-8")
    print(f"rendered {len(issues)} issues and index.html")


if __name__ == "__main__":
    main()
