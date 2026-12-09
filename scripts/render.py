"""Render every data/briefing_YYYY_MM_DD.json into briefings/*.html and rebuild index.html.

Usage: python3 scripts/render.py

Both page types share one design system: the tokens and app shell in CSS_BASE, plus
CSS_INDEX for the archive landing page and CSS_ISSUE for a daily briefing. Pages are
self-contained (inline CSS and JS); only the web fonts are fetched from Google Fonts.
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
         '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500;600&family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;0,6..72,600;1,6..72,400&display=swap" rel="stylesheet">')

# Design tokens plus the app shell and rail, shared by every page.
CSS_BASE = r"""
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
.stat-meta{grid-column:1 / -1;font-family:var(--mono);font-size:.7rem;color:var(--muted);background:var(--surface);border:1px solid var(--border);border-radius:var(--radius-md);padding:7px 11px;display:flex;justify-content:space-between;gap:8px}
.rail-section{display:flex;flex-direction:column;gap:6px}
.rail-heading{font-family:var(--mono);font-size:.68rem;font-weight:600;letter-spacing:.09em;text-transform:uppercase;color:var(--muted);margin:0 0 2px}
.nav-list{display:flex;flex-direction:column;gap:2px}
.rail-btn{display:flex;justify-content:space-between;align-items:center;gap:8px;width:100%;background:transparent;border:1px solid transparent;color:var(--text-soft);padding:6px 10px;border-radius:6px;font-family:var(--sans);font-size:.84rem;text-decoration:none;cursor:pointer;text-align:left;transition:background .12s ease,color .12s ease}
.rail-btn:hover{background:var(--surface);color:var(--text)}
.rail-btn.active{background:var(--accent-soft);border-color:var(--accent-border);color:var(--text);font-weight:500}
.rail-count{font-family:var(--mono);font-size:.72rem;color:var(--muted);white-space:nowrap}
.rail-btn.active .rail-count{color:var(--accent);font-weight:600}
.rail-about{border-top:1px solid var(--border);padding-top:14px;font-size:.76rem;line-height:1.5;color:var(--muted)}
.rail-about strong{color:var(--text-soft);font-weight:500}
.stage{display:flex;flex-direction:column;gap:32px;min-width:0}
.btn-primary{display:inline-flex;align-items:center;gap:6px;background:var(--accent);color:#07130d;font-family:var(--mono);font-size:.78rem;font-weight:600;letter-spacing:.03em;text-decoration:none;padding:10px 16px;border-radius:var(--radius-md);transition:opacity .15s ease}
[data-theme="light"] .btn-primary{color:#fff}
.btn-primary:hover{opacity:.9}
.btn-ghost{font-family:var(--mono);font-size:.76rem;color:var(--muted);text-decoration:none;padding:9px 12px;border-radius:var(--radius-md);border:1px solid var(--border);transition:border-color .15s ease,color .15s ease}
.btn-ghost:hover{border-color:var(--border-strong);color:var(--text)}
.metric-pill{font-family:var(--mono);font-size:.74rem;padding:5px 10px;border-radius:var(--radius-sm);background:var(--surface-2);border:1px solid var(--border);color:var(--text-soft)}
.metric-pill.caveat{background:var(--warn-bg);border-color:var(--warn-border);color:var(--warn-text);font-weight:500}
.hero-metrics{display:flex;flex-wrap:wrap;gap:8px}
.block-head{display:flex;justify-content:space-between;align-items:baseline;gap:12px;font-family:var(--mono);font-size:.76rem;font-weight:600;letter-spacing:.09em;text-transform:uppercase;color:var(--muted);padding-bottom:8px;margin:0 0 14px;border-bottom:1px solid var(--border)}
@media (max-width:1024px){
 .app-shell{grid-template-columns:1fr;gap:24px;padding:18px 18px 56px}
 .rail{position:static;max-height:none;overflow:visible;padding-right:0}
 .nav-list{flex-direction:row;flex-wrap:wrap;gap:6px}
 .rail-btn{width:auto;background:var(--surface);border-color:var(--border)}
}
@media (prefers-reduced-motion:reduce){*{transition:none!important}}
"""

CSS_INDEX = r"""
.search-wrap{position:relative}
.rail-search{width:100%;background:var(--surface);border:1px solid var(--border);color:var(--text);border-radius:var(--radius-md);padding:9px 32px 9px 12px;font-family:var(--sans);font-size:.84rem;outline:none;transition:border-color .15s ease}
.rail-search::placeholder{color:var(--muted)}
.rail-search:focus{border-color:var(--accent)}
.search-kbd{position:absolute;right:9px;top:50%;transform:translateY(-50%);font-family:var(--mono);font-size:.68rem;color:var(--muted);border:1px solid var(--border);border-radius:4px;padding:1px 5px;pointer-events:none}
.hero-card{background:var(--surface);border:1px solid var(--border);border-radius:var(--radius-lg);display:grid;grid-template-columns:1.42fr 1fr;overflow:hidden}
.hero-lead{padding:28px 30px;display:flex;flex-direction:column;justify-content:space-between;gap:18px}
.hero-eyebrow{font-family:var(--mono);font-size:.72rem;font-weight:600;letter-spacing:.07em;text-transform:uppercase;color:var(--accent)}
.hero-title{font-family:var(--serif);font-size:clamp(1.55rem,2.2vw,2.05rem);font-weight:600;line-height:1.18;letter-spacing:-.015em;margin:10px 0 12px}
.hero-title a{text-decoration:none}
.hero-title a:hover{color:var(--accent)}
.hero-summary{margin:0;color:var(--text-soft);font-size:.94rem;line-height:1.6}
.hero-actions{display:flex;flex-wrap:wrap;align-items:center;gap:12px;padding-top:4px}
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
@media (max-width:1024px){.hero-card{grid-template-columns:1fr}.hero-also{border-left:none;border-top:1px solid var(--border)}}
@media (max-width:680px){
 .issue-grid{grid-template-columns:1fr}
 .months-container.compact-view .issue-card{flex-direction:column;align-items:flex-start}
 .months-container.compact-view .issue-footer{width:100%;justify-content:space-between}
}
"""

CSS_ISSUE = r"""
.lead-card{background:var(--surface);border:1px solid var(--border);border-radius:var(--radius-lg);padding:28px 30px;display:flex;flex-direction:column;gap:16px}
.lead-eyebrow{font-family:var(--mono);font-size:.72rem;font-weight:600;letter-spacing:.07em;text-transform:uppercase;color:var(--accent)}
.lead-title{font-family:var(--serif);font-size:clamp(1.6rem,2.6vw,2.3rem);font-weight:600;line-height:1.16;letter-spacing:-.015em;margin:0}
.lead-title a{text-decoration:none}
.lead-title a:hover{color:var(--accent)}
.lead-summary{margin:0;color:var(--text-soft);font-size:1rem;line-height:1.65;max-width:82ch}
.notes-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}
.note-card{background:var(--surface-2);border:1px solid var(--border);border-radius:10px;padding:16px 18px}
.note-kicker{display:block;font-family:var(--mono);font-size:.66rem;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:var(--accent);margin-bottom:8px}
.note-card p{margin:0;font-size:.84rem;color:var(--text-soft);line-height:1.58}
.panel{scroll-margin-top:24px}
.panel-sub{font-family:var(--sans);font-size:.76rem;font-weight:400;letter-spacing:0;text-transform:none;color:var(--muted)}
.items-list{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:12px}
.item-card{background:var(--surface);border:1px solid var(--border);border-radius:10px;padding:18px 20px;display:flex;flex-direction:column;gap:9px;transition:border-color .15s ease}
.item-card:hover{border-color:var(--border-strong)}
.item-meta{display:flex;flex-wrap:wrap;align-items:center;gap:6px 12px;font-family:var(--mono);font-size:.71rem;color:var(--muted)}
.item-num{color:var(--accent);font-weight:600}
.item-headline{font-family:var(--serif);font-size:1.18rem;font-weight:500;line-height:1.3;margin:0;max-width:62ch}
.item-headline a{text-decoration:none}
.item-headline a:hover{color:var(--accent)}
.item-summary{margin:0;color:var(--text-soft);font-size:.92rem;line-height:1.62;max-width:82ch}
.item-src{align-self:flex-start;font-family:var(--mono);font-size:.73rem;color:var(--accent);text-decoration:none}
.item-src:hover{text-decoration:underline}
.panel-empty{margin:0;padding:24px;text-align:center;color:var(--muted);font-size:.86rem;background:var(--surface);border:1px dashed var(--border-strong);border-radius:10px}
.methods-card{background:var(--surface-2);border:1px solid var(--border);border-radius:var(--radius-lg);padding:20px 22px}
.methods-card h2{font-family:var(--mono);font-size:.74rem;font-weight:600;letter-spacing:.09em;text-transform:uppercase;color:var(--muted);margin:0 0 10px}
.methods-card p{margin:0;font-size:.83rem;line-height:1.65;color:var(--muted)}
@media (max-width:900px){.notes-grid{grid-template-columns:1fr}}
@media (max-width:680px){.lead-card{padding:22px 20px}.item-card{padding:16px 16px}}
@media print{
 .rail,.theme-btn{display:none!important}
 .app-shell{display:block;max-width:none;padding:0}
 [role=tabpanel][hidden]{display:block!important}
 body{background:#fff;color:#000}
 .item-card,.lead-card,.note-card,.methods-card{break-inside:avoid;border-color:#ccc}
 .item-headline a::after{content:" (" attr(href) ")";font:8pt var(--mono);color:#555;word-break:break-all}
}
"""

HEAD_JS = r"""
(function(){try{var s=localStorage.getItem('abt-theme');var t=s||(window.matchMedia('(prefers-color-scheme: light)').matches?'light':'dark');document.documentElement.setAttribute('data-theme',t)}catch(e){}})();
"""

THEME_JS = r"""
(function(){var btn=document.getElementById('themeToggle');if(!btn)return;
function apply(t){document.documentElement.setAttribute('data-theme',t);btn.textContent=t==='dark'?'☀ Light':'☾ Dark';btn.setAttribute('aria-label',t==='dark'?'Switch to light theme':'Switch to dark theme');try{localStorage.setItem('abt-theme',t)}catch(e){}}
apply(document.documentElement.getAttribute('data-theme')||'dark');
btn.addEventListener('click',function(){apply(document.documentElement.getAttribute('data-theme')==='dark'?'light':'dark')});})();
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
  clearFiltersEl.hidden = !(state.topic !== "All" || state.query.trim() !== "");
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
  monthsContainerEl.innerHTML = groups.map((group) => `<section id="${group.id}" class="month-block"><div class="block-head"><span>${escapeHtml(group.label)}</span><span>${group.issues.length} ${group.issues.length === 1 ? "issue" : "issues"}</span></div><div class="issue-grid">${group.issues.map((issue) => `<a class="issue-card" href="${issueUrl(issue)}"><div class="issue-meta"><span class="issue-num">NO. ${issue.no}</span><span>${escapeHtml(issue.date)}</span></div><h3 class="issue-headline">${issue.html}</h3><div class="issue-footer"><div class="tag-row">${issue.tags.map((t) => `<span class="tag">${escapeHtml(t)}</span>`).join("")}</div><span class="item-count">${issue.items} items →</span></div></a>`).join("")}</div></section>`).join("");
}
function resetFilters(){
  state.topic = "All"; state.query = ""; searchInputEl.value = "";
  renderTopics(); renderArchive();
}
topicListEl.addEventListener("click", (e) => {
  const btn = e.target.closest("[data-topic]");
  if (!btn) return;
  state.topic = btn.dataset.topic;
  renderTopics(); renderArchive();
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
  if (localStorage.getItem("abt-view") === "compact") document.querySelector('.view-btn[data-view="compact"]').click();
}catch(e){}
document.addEventListener("keydown", (e) => {
  if (e.key === "/" && document.activeElement !== searchInputEl){
    e.preventDefault(); searchInputEl.focus();
  } else if (e.key === "Escape" && document.activeElement === searchInputEl){
    searchInputEl.value = ""; state.query = ""; searchInputEl.blur(); renderArchive();
  }
});
renderTopics();
renderArchive();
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
    var j={ArrowDown:i+1,ArrowRight:i+1,ArrowUp:i-1,ArrowLeft:i-1,Home:0,End:tabs.length-1}[e.key];
    if(j===undefined)return;
    e.preventDefault();
    show(tabs[(j+tabs.length)%tabs.length],true);
  });
});
document.addEventListener('keydown',function(e){
  if(e.metaKey||e.ctrlKey||e.altKey||/input|textarea/i.test(e.target.tagName))return;
  var n=+e.key;
  if(n>=1&&n<=tabs.length)show(tabs[n-1]);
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


def month_slug(d):
    return d.strftime("%b-%Y").lower()


# (data-tag key, visible short label, chip label, [keywords matched against the lead headline])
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
    text = issue_text(issue)
    keys, labels = [], []
    for key, label, _chip, kws in TAG_RULES:
        if any(kw in text for kw in kws):
            keys.append(key)
            labels.append(label)
    return keys, labels[:3]


def pills_html(lead, wrap=True):
    out = ""
    for p in lead.get("pills", []):
        if isinstance(p, dict):
            text, kind = p.get("text", ""), p.get("kind", "plain")
        else:
            text, kind = p, "plain"
        cls = "metric-pill caveat" if kind == "warn" else "metric-pill"
        out += f'<span class="{cls}">{text}</span>'
    if out and wrap:
        return f'<div class="hero-metrics">{out}</div>'
    return out


THEME_BTN = ('<button id="themeToggle" class="theme-btn" type="button" aria-label="Toggle color theme">'
             '&#9728; Light</button>')


def brand_card(prefix):
    return (f'<div class="brand-card"><div class="brand-top">'
            f'<a href="{prefix}index.html" class="brand-title">The AgBioTech Briefing</a>{THEME_BTN}</div>'
            f'<p class="brand-tagline">Plant sciences, biotechnology and agriculture, read daily</p></div>')


def document(title, desc, canonical, css, body, js):
    return f"""<!doctype html>
<html lang="en" data-theme="dark"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title><meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{canonical}"><meta property="og:title" content="{html.escape(title)}"><meta property="og:description" content="{html.escape(desc)}"><meta property="og:type" content="website">
<meta name="theme-color" content="#f6f7f4" media="(prefers-color-scheme: light)"><meta name="theme-color" content="#0d1114" media="(prefers-color-scheme: dark)">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='6' fill='%2334d399'/%3E%3Cpath d='M16 25c0-7 2-12 8-15-7 0-11 4-12 9-1-3-3-5-6-6 2 3 4 7 4 12z' fill='%230d1114'/%3E%3C/svg%3E">
{FONTS}
<script>{HEAD_JS}</script>
<style>{CSS_BASE}{css}</style></head><body>
{body}
<script>{THEME_JS}{js}</script>
</body></html>"""


def render_issue(data, no, total, prev, nxt):
    d = dt.date.fromisoformat(data["date"])
    lead = data["lead"]
    n_items = sum(len(v) for v in data["sections"].values())
    mins = max(1, round(words(data) / 230))

    nav, panels = [], []
    for j, (k, name, sub) in enumerate(SECTIONS):
        items = data["sections"].get(k, [])
        sel = "true" if j == 0 else "false"
        nav.append(f'<button class="rail-btn{" active" if j == 0 else ""}" role="tab" id="t-{k}" '
                   f'aria-controls="p-{k}" aria-selected="{sel}"{"" if j == 0 else " tabindex=-1"} data-k="{k}">'
                   f'<span>{name}</span><span class="rail-count">{len(items)}</span></button>')
        lis = []
        for i, it in enumerate(items, 1):
            idate = dt.date.fromisoformat(it["date"])
            u = html.escape(it["url"], quote=True)
            lis.append(f'<li class="item-card"><div class="item-meta"><span class="item-num">{i:02d}</span>'
                       f'<span>{it["source"]}</span><time datetime="{it["date"]}">{fmt(idate, False)}</time></div>'
                       f'<h3 class="item-headline"><a href="{u}" target="_blank" rel="noopener">{it["title"]}</a></h3>'
                       f'<p class="item-summary">{it["summary"]}</p>'
                       f'<a class="item-src" href="{u}" target="_blank" rel="noopener">Read at {html.escape(domain(it["url"]))} &#8599;</a></li>')
        inner = (f'<ol class="items-list">{"".join(lis)}</ol>' if lis else
                 '<p class="panel-empty">No items in this section for this issue.</p>')
        panels.append(f'<section class="panel" role="tabpanel" id="p-{k}" aria-labelledby="t-{k}"{"" if j == 0 else " hidden"}>'
                      f'<div class="block-head"><span>{name}</span><span class="panel-sub">{sub}</span></div>'
                      f'{inner}</section>')

    notes = "".join(f'<article class="note-card"><span class="note-kicker">{n["label"]}</span>'
                    f'<p>{n["text"]}</p></article>' for n in lead.get("notes", []))
    notes_block = (f'<section aria-label="Also in this issue"><div class="block-head"><span>Also in this issue</span>'
                   f'<span>{len(lead.get("notes", []))} notes</span></div>'
                   f'<div class="notes-grid">{notes}</div></section>') if notes else ""

    issue_nav = ""
    if nxt:
        issue_nav += f'<a class="rail-btn" href="{nxt[0]}"><span>Next issue</span><span class="rail-count">{nxt[1]}</span></a>'
    if prev:
        issue_nav += f'<a class="rail-btn" href="{prev[0]}"><span>Previous issue</span><span class="rail-count">{prev[1]}</span></a>'
    issue_nav += (f'<a class="rail-btn" href="../index.html#archive"><span>All briefings</span>'
                  f'<span class="rail-count">{total}</span></a>')

    lu = html.escape(lead["url"], quote=True)
    body = f"""<div class="app-shell">
  <aside class="rail" aria-label="Issue navigation">
    {brand_card('../')}
    <div class="stats-grid" aria-label="Issue at a glance">
      <div class="stat-box"><span class="stat-num">No. {no}</span><span class="stat-label">{d:%a %-d %b %Y}</span></div>
      <div class="stat-box"><span class="stat-num">{n_items}</span><span class="stat-label">Items reviewed</span></div>
      <div class="stat-meta"><span>{mins} min read</span><span>Daily &middot; 9:00 CST</span></div>
    </div>
    <nav class="rail-section" aria-label="Sections">
      <h2 class="rail-heading">Sections</h2>
      <div class="nav-list" role="tablist" aria-label="Briefing sections">{''.join(nav)}</div>
    </nav>
    <nav class="rail-section" aria-label="Other issues">
      <h2 class="rail-heading">Issues</h2>
      <div class="nav-list">{issue_nav}</div>
    </nav>
    <p class="rail-about"><strong>Keys 1, 2 and 3</strong> switch sections. Summaries flag preprints, company-reported figures and model-system limits. Compiled automatically by Claude.</p>
  </aside>
  <main class="stage">
    <article class="lead-card">
      <div>
        <div class="lead-eyebrow">Lead story &middot; No. {no} &middot; {d:%a %-d %b %Y}</div>
        <h1 class="lead-title"><a href="{lu}" target="_blank" rel="noopener">{lead['title']}</a></h1>
      </div>
      <p class="lead-summary">{lead['summary']}</p>
      {pills_html(lead)}
      <div class="hero-actions">
        <a class="btn-primary" href="{lu}" target="_blank" rel="noopener">Read at {html.escape(domain(lead['url']))} &#8599;</a>
        <a class="btn-ghost" href="#p-plant">Jump to the {n_items} items &#8595;</a>
      </div>
    </article>
    {notes_block}
    {''.join(panels)}
    <footer class="methods-card">
      <h2>Methods</h2>
      <p>{data.get('methods', '')}</p>
    </footer>
  </main>
</div>"""

    title = f"{plain(lead['title'])} | The AgBioTech Briefing, {fmt(d, False)}"
    return document(title, plain(lead["summary"])[:200], f"{SITE}briefings/briefing_{d:%Y_%m_%d}.html",
                    CSS_ISSUE, body, ISSUE_JS)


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

    rows, groups = [], []
    for no, issue in reversed(list(enumerate(issues, 1))):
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
        f'<section id="{g["id"]}" class="month-block"><div class="block-head"><span>{g["label"]}</span>'
        f'<span>{g["n"]} {"issue" if g["n"] == 1 else "issues"}</span></div>'
        f'<div class="issue-grid">{"".join(g["cards"])}</div></section>' for g in groups)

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
    {brand_card('')}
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
        {pills_html(latest['lead'])}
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

    return document("The AgBioTech Briefing — Plant sciences, biotechnology and agriculture, read daily",
                    "A daily reading list of new research and news in plant sciences, biotechnology and agriculture, with an emphasis on crop genomics and the Canadian prairies.",
                    SITE, CSS_INDEX, body, data_js)


def main():
    files = sorted(DATA.glob("briefing_*.json"))
    issues = [json.loads(f.read_text(encoding="utf-8")) for f in files]
    OUT.mkdir(exist_ok=True)
    for idx, data in enumerate(issues):
        def ref(j):
            if 0 <= j < len(issues):
                dj = dt.date.fromisoformat(issues[j]["date"])
                return (f"briefing_{dj:%Y_%m_%d}.html", f"No. {j + 1}")
            return None
        d = dt.date.fromisoformat(data["date"])
        (OUT / f"briefing_{d:%Y_%m_%d}.html").write_text(
            render_issue(data, idx + 1, len(issues), ref(idx - 1), ref(idx + 1)), encoding="utf-8")
    (ROOT / "index.html").write_text(render_index(issues), encoding="utf-8")
    print(f"rendered {len(issues)} issues and index.html")


if __name__ == "__main__":
    main()
