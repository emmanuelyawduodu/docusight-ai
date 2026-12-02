"""Visual layer for DocuSight AI: CSS theme, animated scanner hero, and Streamlit-version helpers."""
from __future__ import annotations

import html as _h
import json

import streamlit as st

TEAL, SKY, AMBER, ROSE, VIOLET = "#2dd4bf", "#38bdf8", "#fbbf24", "#fb7185", "#a78bfa"
AUTHOR = "Emmanuel Duodu"

CSS = """
<style>
.stApp{background:radial-gradient(1000px 520px at 0% -10%,rgba(45,212,191,.17),transparent 60%),
radial-gradient(900px 500px at 100% 0%,rgba(56,189,248,.13),transparent 55%),#0a0f14;}
[data-testid="stHeader"]{background:transparent}
#MainMenu,footer{visibility:hidden}
.block-container{padding-top:1rem;max-width:1240px}
.card{background:linear-gradient(180deg,rgba(255,255,255,.06),rgba(255,255,255,.02));border:1px solid rgba(255,255,255,.09);
border-radius:18px;padding:18px 22px;margin:10px 0;animation:up .5s ease both}
.card h4{margin:0 0 10px 0;font-weight:700}
.muted{color:#93a1b3;font-size:.9rem}
.pill{display:inline-block;padding:3px 11px;border-radius:999px;font-size:.78rem;border:1px solid rgba(255,255,255,.16);
margin:3px 6px 3px 0;color:#d4e2ef;background:rgba(255,255,255,.04)}
.pill.ok{border-color:rgba(45,212,191,.5);color:#8ff3e4}.pill.warn{border-color:rgba(251,191,36,.5);color:#fcd77a}
.grad{background:linear-gradient(90deg,#2dd4bf,#38bdf8);-webkit-background-clip:text;background-clip:text;color:transparent}
.step{display:flex;gap:14px;align-items:flex-start;margin:6px 0 2px 0}
.step .n{min-width:34px;height:34px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-weight:800;
background:linear-gradient(135deg,#2dd4bf,#38bdf8);color:#04211d}
.byline{display:inline-block;margin:2px 0 10px 0;padding:4px 14px;border-radius:99px;font-size:.85rem;color:#d4e2ef;
border:1px solid rgba(45,212,191,.4);background:rgba(45,212,191,.08)}
.stTabs [data-baseweb="tab-list"]{gap:4px;border-bottom:1px solid rgba(255,255,255,.08)}
.stTabs [data-baseweb="tab"]{border-radius:10px 10px 0 0;padding:8px 14px;font-weight:600}
.stTabs [aria-selected="true"]{background:rgba(45,212,191,.14)}
.stButton>button,.stDownloadButton>button{border-radius:12px;border:1px solid rgba(255,255,255,.15);transition:all .18s ease}
.stButton>button:hover,.stDownloadButton>button:hover{transform:translateY(-1px);border-color:#2dd4bf;box-shadow:0 8px 22px rgba(45,212,191,.25)}
.stButton>button[kind="primary"],button[data-testid="stBaseButton-primary"]{background:linear-gradient(90deg,#2dd4bf,#38bdf8);border:0;color:#04211d;font-weight:800}
textarea,input{border-radius:14px !important}
[data-testid="stMetric"]{background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.08);border-radius:14px;padding:10px 14px}
.row{display:flex;align-items:center;gap:10px;margin:7px 0}
.row .lbl{width:130px;font-size:.88rem;color:#d4e2ef;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.row .track{flex:1;height:10px;border-radius:6px;background:rgba(255,255,255,.07);overflow:hidden}
.row .fill{height:100%;border-radius:6px;animation:grow .8s ease both;transform-origin:left}
.row .val{width:44px;text-align:right;font-size:.82rem;color:#93a1b3}
.paper{background:#f7f5ee;color:#222;border-radius:10px;padding:26px 30px;box-shadow:0 18px 40px rgba(0,0,0,.45);
max-height:640px;overflow:auto;font-family:Georgia,serif}
.paper h1,.paper h2{color:#111}
.docbar{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap}
.docname{font-weight:800;font-size:1.15rem}
.scroll{max-height:680px;overflow:auto;padding:6px 10px}
mark{background:rgba(251,191,36,.45);color:inherit;border-radius:3px;padding:0 2px}
.foot{text-align:center;color:#6f7d8e;font-size:.85rem;margin:34px 0 10px 0}
@keyframes up{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
@keyframes grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def html_frame(markup: str, height: int) -> None:
    if hasattr(st, "iframe"):
        try:
            st.iframe(markup, height=height)
            return
        except Exception:
            pass
    import streamlit.components.v1 as components
    components.html(markup, height=height)


def table(df, **kw) -> None:
    try:
        st.dataframe(df, hide_index=True, width="stretch", **kw)
    except TypeError:
        st.dataframe(df, hide_index=True, use_container_width=True, **kw)


def image(src, **kw) -> None:
    try:
        st.image(src, width="stretch", **kw)
    except TypeError:
        st.image(src, use_container_width=True, **kw)


def card(title: str, body: str) -> None:
    st.markdown(f'<div class="card"><h4>{title}</h4>{body}</div>', unsafe_allow_html=True)


def bars_html(items, color: str, fmt: str = "{:,.0f}") -> str:
    items = list(items)
    if not items:
        return '<div class="muted">Nothing to show.</div>'
    big = max(v for _, v in items) or 1
    return "".join(
        f'<div class="row"><div class="lbl" title="{_h.escape(k)}">{_h.escape(k)}</div><div class="track">'
        f'<div class="fill" style="width:{max(4, 100 * v / big):.0f}%;background:{color};animation-delay:{i * .05:.2f}s"></div></div>'
        f'<div class="val">{fmt.format(v)}</div></div>' for i, (k, v) in enumerate(items))


_HERO = """<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;height:100%;background:transparent;font-family:'Segoe UI',system-ui,Arial,sans-serif;overflow:hidden}
.wrap{position:relative;height:100%;border-radius:22px;overflow:hidden;border:1px solid rgba(255,255,255,.09);display:flex;align-items:center;
background:linear-gradient(135deg,rgba(45,212,191,.13),rgba(56,189,248,.07) 60%,rgba(10,15,20,.2))}
.doc{position:relative;width:150px;height:190px;margin:0 36px 0 40px;flex:none;border-radius:10px;background:#f4f1e8;
box-shadow:0 14px 34px rgba(0,0,0,.5);overflow:hidden;transform:rotate(-4deg)}
.doc i{position:absolute;left:16px;height:7px;border-radius:4px;background:#b9b6aa;animation:ink 4s ease-in-out infinite}
.scan{position:absolute;left:-6px;right:-6px;height:3px;background:#2dd4bf;box-shadow:0 0 16px 4px rgba(45,212,191,.8);animation:scan 4s ease-in-out infinite}
.glow{position:absolute;left:0;right:0;height:46px;background:linear-gradient(180deg,rgba(45,212,191,.0),rgba(45,212,191,.28));animation:scan 4s ease-in-out infinite;transform:translateY(-46px)}
@keyframes scan{0%{top:6px}50%{top:178px}100%{top:6px}}
@keyframes ink{0%,10%{background:#c9c6ba}45%,100%{background:#0f766e}}
.txt{padding:10px 20px 10px 0}
.k{color:#2dd4bf;letter-spacing:3px;font-size:12px;font-weight:700;text-transform:uppercase}
h1{margin:6px 0 2px 0;font-size:46px;line-height:1.05;color:#fff;font-weight:800}
h1 span{background:linear-gradient(90deg,#2dd4bf,#38bdf8);-webkit-background-clip:text;background-clip:text;color:transparent}
.by{display:inline-block;margin:4px 0 2px 0;padding:3px 14px;border-radius:99px;font-size:13px;color:#d6e6f2;
border:1px solid rgba(45,212,191,.45);background:rgba(45,212,191,.09)}.by b{color:#fff}
p{margin:8px 0 0 0;color:#b5c3d1;font-size:16px;min-height:24px}
.cur{display:inline-block;width:2px;height:1em;background:#2dd4bf;margin-left:3px;animation:b 1s steps(1) infinite;vertical-align:-2px}
@keyframes b{50%{opacity:0}}
.chips{margin-top:12px}.chips b{font-weight:400;display:inline-block;margin:0 8px 6px 0;padding:4px 12px;border-radius:99px;font-size:12px;
color:#d6e6f2;border:1px solid rgba(255,255,255,.18);background:rgba(255,255,255,.05)}
@media(max-width:640px){.doc{display:none}h1{font-size:30px}.txt{padding:10px 22px}}
</style></head><body><div class="wrap">
<div class="doc">__LINES__<div class="glow"></div><div class="scan"></div></div>
<div class="txt"><div class="k">AI document intelligence</div><h1>DocuSight <span>AI</span></h1>
<div class="by">Built by <b>__AUTHOR__</b></div><p id="t"></p>
<div class="chips"><b>PDF and images</b><b>Tables to CSV</b><b>Privacy redaction</b><b>Instant export</b></div></div></div>
<script>
const L=__PHRASES__;let li=0,ci=0,del=false;const el=document.getElementById('t');
function type(){const s=L[li];el.innerHTML=s.slice(0,ci)+'<span class="cur"></span>';
if(!del&&ci<s.length){ci++;setTimeout(type,34)}else if(!del){del=true;setTimeout(type,1500)}
else if(ci>0){ci--;setTimeout(type,16)}else{del=false;li=(li+1)%L.length;setTimeout(type,300)}}type();
</script></body></html>"""


def hero_html(phrases: list[str], author: str = AUTHOR) -> str:
    widths = [70, 110, 90, 118, 60, 104, 84, 112, 76, 96]
    lines = "".join(f'<i style="top:{14 + k * 17}px;width:{w}px;animation-delay:{(14 + k * 17 - 8) / 178 * 2:.2f}s"></i>'
                    for k, w in enumerate(widths))
    return (_HERO.replace("__LINES__", lines).replace("__PHRASES__", json.dumps(phrases))
            .replace("__AUTHOR__", _h.escape(author)))


def hero(phrases: list[str], height: int = 240) -> None:
    html_frame(hero_html(phrases), height)
