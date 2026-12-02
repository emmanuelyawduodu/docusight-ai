"""DocuSight AI - OCR for PDFs and images with tables, figures, search, privacy redaction and export.

Powered by the Mistral OCR API. Original app idea: AI Anytime's Mistral OCR tutorial.
Redesigned and extended by Emmanuel Duodu.
"""
from __future__ import annotations

import html
import time

import pandas as pd
import streamlit as st

import ocr_tools as ot
import theme

AUTHOR = "Emmanuel Duodu"
GITHUB_URL = "https://github.com/emmanuelnanaduodu99/docusight-ai"  # edit if your username differs
MAX_FILES = 5

st.set_page_config(layout="wide", page_title="DocuSight AI | " + AUTHOR, page_icon="🖥️",
                   initial_sidebar_state="expanded")
theme.inject_css()
theme.hero(["Turn any PDF or image into clean, searchable text.",
            "Tables become data. Figures are extracted.",
            "Redact emails, phones and card numbers before you export.",
            "Try the demo, no API key needed."])

# --------------------------------------------------------------------------- sidebar
with st.sidebar:
    st.markdown("### 🖥️ DocuSight AI")
    api_key = st.text_input("Mistral API key", type="password",
                            help="Used only for this session and sent only to Mistral. Never stored.")
    demo = st.toggle("Demo mode (no key needed)", value=True, key="demo")
    include_images = st.checkbox("Extract figures", value=True)
    redact_on = st.checkbox("Redact sensitive data", value=False,
                            help="Hides emails, phone numbers, card numbers and ID numbers in the view and in exports.")
    st.caption("Your files are sent to the Mistral OCR service to be read. Don't upload anything you are not allowed to share.")
    st.markdown(f"[Source code on GitHub]({GITHUB_URL})")


def process_uploads(kind: str, files, api_key: str, include_images: bool) -> list[dict]:
    docs, bar = [], st.progress(0.0, text="Starting...")
    for n, f in enumerate(files, 1):
        raw = f.getvalue()
        if len(raw) > ot.MAX_BYTES:
            st.error(f"{f.name} is larger than 50 MB and was skipped.")
            continue
        uri = ot.to_data_uri(raw, "application/pdf" if kind == "pdf" else (f.type or "image/png"))
        bar.progress((n - 1) / len(files), text=f"Reading {f.name} ({n}/{len(files)})...")
        t0 = time.time()
        try:
            resp = ot.call_mistral_ocr(api_key, kind, uri, include_images)
            docs.append(ot.parse_response(resp, f.name, kind, uri, time.time() - t0))
        except ValueError as exc:
            st.error(f"{f.name}: {exc}")
    bar.progress(1.0, text="Done")
    return docs


def process_urls(kind: str, urls: list[str], api_key: str, include_images: bool) -> list[dict]:
    docs, bar = [], st.progress(0.0, text="Starting...")
    for n, u in enumerate(urls, 1):
        bar.progress((n - 1) / len(urls), text=f"Reading {u[:60]} ({n}/{len(urls)})...")
        t0 = time.time()
        try:
            resp = ot.call_mistral_ocr(api_key, kind, u, include_images)
            docs.append(ot.parse_response(resp, u.rsplit("/", 1)[-1] or u, kind, u, time.time() - t0))
        except ValueError as exc:
            st.error(f"{u}: {exc}")
    bar.progress(1.0, text="Done")
    return docs


# --------------------------------------------------------------------------- input
theme.card("1. Choose a document", '<span class="muted">Upload a file or paste a link. Or switch on demo mode in the sidebar to try a sample.</span>')
c1, c2 = st.columns(2)
kind_label = c1.radio("File type", ["PDF", "Image"], horizontal=True)
source = c2.radio("Source", ["Upload", "URL"], horizontal=True)
kind = "pdf" if kind_label == "PDF" else "image"

files, urls = [], []
if not demo:
    if source == "Upload":
        types = ["pdf"] if kind == "pdf" else ["jpg", "jpeg", "png"]
        files = st.file_uploader(f"Upload up to {MAX_FILES} files", type=types, accept_multiple_files=True) or []
    else:
        urls = [u.strip() for u in st.text_area("One web address per line", height=90,
                                                placeholder="https://example.com/report.pdf").splitlines() if u.strip()]
    ready = bool(api_key) and bool(files or urls)
    if not api_key:
        st.info("Add your Mistral API key in the sidebar, or turn on demo mode to see the app with a sample document.")
else:
    ready = True
    st.info("Demo mode is on. The sample document below was written for this demo; no key is used.")

if st.button("Process document", type="primary", disabled=not ready):
    if demo:
        st.session_state["docs"] = [ot.sample_doc()]
    elif files:
        st.session_state["docs"] = process_uploads(kind, files[:MAX_FILES], api_key, include_images)
    else:
        st.session_state["docs"] = process_urls(kind, urls[:MAX_FILES], api_key, include_images)


# --------------------------------------------------------------------------- results
def page_text(doc, page, redact_flag):
    md = ot.inline_images(page["markdown"], page["images"])
    return ot.redact(md) if redact_flag else md


def render_doc(i: int, doc: dict, redact_flag: bool) -> None:
    text = ot.redact(doc["text"]) if redact_flag else doc["text"]
    s = ot.doc_stats(doc)
    pills = "".join(f'<span class="pill">{x}</span>' for x in [f"{s['pages']} pages", f"{s['words']:,} words",
                                                                 f"{s['tables']} tables", f"{s['figures']} figures"])
    if doc["seconds"]:
        pills += f'<span class="pill ok">{doc["seconds"]}s</span>'
    if redact_flag:
        pills += '<span class="pill warn">redacted view</span>'
    st.markdown(f'<div class="card"><div class="docbar"><div class="docname">📄 {html.escape(doc["name"])}</div><div>{pills}</div></div></div>',
                unsafe_allow_html=True)
    left, right = st.columns([1, 1.15])

    with left:
        st.markdown("**Original**")
        if doc["kind"] == "demo":
            st.markdown(f'<div class="paper"><pre style="white-space:pre-wrap;font-family:Georgia,serif;margin:0">'
                        f'{html.escape(doc["text"])}</pre></div>', unsafe_allow_html=True)
        elif doc["kind"] == "pdf":
            st.markdown(f'<iframe src="{html.escape(doc["preview"], quote=True)}" width="100%" height="760" '
                        f'style="border-radius:14px;border:1px solid rgba(255,255,255,.12);background:#fff"></iframe>',
                        unsafe_allow_html=True)
        else:
            theme.image(doc["preview"])

    with right:
        t_render, t_tables, t_figs, t_insight, t_raw = st.tabs(["✨ Rendered", "📊 Tables", "🖼️ Figures", "💡 Insights", "🧾 Raw & JSON"])

        with t_render:
            q1, q2 = st.columns([2, 1])
            query = q1.text_input("Search in document", key=f"q{i}", placeholder="Type a word or phrase...")
            options = ["All pages"] + [f"Page {p['index']}" for p in doc["pages"]]
            pick = q2.selectbox("Show", options, key=f"pg{i}")
            chosen = doc["pages"] if pick == "All pages" else [p for p in doc["pages"] if f"Page {p['index']}" == pick]
            joined = "\n\n".join(p["markdown"] for p in chosen)
            joined = ot.redact(joined) if redact_flag else joined
            if query:
                st.caption(f"{ot.search_hits(joined, query)} match(es)")
                st.markdown(f'<div class="card scroll"><pre style="white-space:pre-wrap;font-family:inherit;margin:0">'
                            f'{ot.highlight(html.escape(joined), html.escape(query))}</pre></div>', unsafe_allow_html=True)
            else:
                try:
                    box = st.container(height=680)
                except TypeError:
                    box = st.container()
                with box:
                    for p in chosen:
                        if len(chosen) > 1:
                            st.caption(f"— Page {p['index']} —")
                        st.markdown(page_text(doc, p, redact_flag))

        with t_tables:
            tables = [(p["index"], tb) for p in doc["pages"] for tb in ot.extract_tables(p["markdown"])]
            if not tables:
                st.info("No tables were detected in this document.")
            for n, (pg, df) in enumerate(tables, 1):
                st.markdown(f"**Table {n}** (page {pg})")
                shown = df.map(ot.redact) if redact_flag else df
                theme.table(shown)
                st.download_button(f"Download table {n} (CSV)", shown.to_csv(index=False), f"table_{n}.csv", "text/csv",
                                   key=f"csv{i}_{n}")

        with t_figs:
            figs = [(p["index"], im) for p in doc["pages"] for im in p["images"] if im["data"]]
            if not figs:
                st.info("No figures were extracted. Turn on 'Extract figures' in the sidebar and process again.")
            cols = st.columns(3)
            for n, (pg, im) in enumerate(figs):
                with cols[n % 3]:
                    theme.image(im["data"], caption=f"Page {pg}: {im['id']}")

        with t_insight:
            kw = ot.keywords(text)
            theme.card("Top keywords", theme.bars_html(kw, theme.TEAL))
            per_page = [(f"Page {p['index']}", len(p["markdown"].split())) for p in doc["pages"]]
            theme.card("Words per page", theme.bars_html(per_page[:20], theme.SKY))
            found = ot.find_sensitive(doc["text"])
            if found:
                chips = "".join(f'<span class="pill warn">{v} {k}</span>' for k, v in found.items())
                theme.card("Privacy scan", chips + '<div class="muted">Switch on "Redact sensitive data" in the sidebar to hide these.</div>')
            else:
                theme.card("Privacy scan", '<span class="pill ok">No emails, phone numbers or card numbers found</span>')
            st.caption(f"Estimated reading time: {max(1, round(s['words'] / 200))} min")

        with t_raw:
            st.text_area("Raw text", text, height=330, key=f"raw{i}")
            st.json({"name": doc["name"], "stats": s, "text": text[:2000] + ("..." if len(text) > 2000 else "")})
    d1, d2, d3 = st.columns(3)
    d1.download_button("Download Markdown", text, f"{doc['name']}.md", "text/markdown", key=f"md{i}")
    d2.download_button("Download plain text", text, f"{doc['name']}.txt", "text/plain", key=f"txt{i}")
    d3.download_button("Download JSON", ot.doc_json(doc, text), f"{doc['name']}.json", "application/json", key=f"js{i}")


docs = st.session_state.get("docs") or []
if docs:
    st.markdown("### Results")
    if len(docs) > 1:
        st.download_button("Download everything (ZIP)", ot.build_zip(docs, redacted=redact_on), "docusight_results.zip",
                           "application/zip", type="primary")
    for i, d in enumerate(docs):
        render_doc(i, d, redact_on)
else:
    theme.card("How it works", '<div class="step"><div class="n">1</div><div><b>Pick a file or the demo</b><br><span class="muted">PDFs and images are supported.</span></div></div>'
               '<div class="step"><div class="n">2</div><div><b>Process</b><br><span class="muted">The Mistral OCR service reads layout, text, tables and figures.</span></div></div>'
               '<div class="step"><div class="n">3</div><div><b>Explore and export</b><br><span class="muted">Search, redact private data, download tables as CSV, or get everything as a ZIP.</span></div></div>')

st.markdown(f'<div class="foot">Built by {AUTHOR} &nbsp;|&nbsp; Original idea: AI Anytime Mistral OCR tutorial &nbsp;|&nbsp; '
            f'<a href="{GITHUB_URL}" style="color:#2dd4bf">Source on GitHub</a></div>', unsafe_allow_html=True)
