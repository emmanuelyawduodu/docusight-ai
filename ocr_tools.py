"""OCR helpers for DocuSight AI. No Streamlit imports, so everything here can be unit-tested."""
from __future__ import annotations

import base64
import io
import json
import re
import time
import zipfile
from collections import Counter
from typing import Any

import httpx
import pandas as pd

OCR_URL = "https://api.mistral.ai/v1/ocr"
MAX_BYTES = 50 * 1024 * 1024
STOP = set("""about above after again against also because been before being between both cannot could does doing during each
from further have having here hers herself himself into itself just more most myself other ought ours ourselves over same should
since some such than that their theirs them themselves then there these they this those through under until very were what when
where which while will with would your yours yourself yourselves page figure table""".split())


# --------------------------------------------------------------------------- API
def document_payload(kind: str, url: str) -> dict:
    return {"type": "document_url", "document_url": url} if kind == "pdf" else {"type": "image_url", "image_url": url}


def call_mistral_ocr(api_key: str, kind: str, url: str, include_images: bool = True) -> dict:
    """Call the Mistral OCR REST endpoint. Raises ValueError with a friendly message on failure."""
    body = {"model": "mistral-ocr-latest", "document": document_payload(kind, url), "include_image_base64": include_images}
    try:
        r = httpx.post(OCR_URL, headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                       json=body, timeout=180)
        r.raise_for_status()
        return r.json()
    except httpx.HTTPStatusError as exc:
        code = exc.response.status_code
        hint = {401: "The API key was rejected. Check it and try again.", 403: "This key is not allowed to use OCR.",
                413: "The file is too large.", 422: "The file or address could not be read as that file type.",
                429: "Rate limit reached. Wait a moment and retry."}.get(code, f"The service answered with status {code}.")
        raise ValueError(hint) from exc
    except httpx.HTTPError as exc:
        raise ValueError(f"Could not reach the OCR service ({type(exc).__name__}).") from exc


def to_data_uri(raw: bytes, mime: str) -> str:
    return f"data:{mime};base64,{base64.b64encode(raw).decode()}"


def parse_response(resp: dict, name: str, kind: str, preview: str, seconds: float) -> dict:
    pages = []
    for i, p in enumerate(resp.get("pages", [])):
        imgs = []
        for im in p.get("images", []) or []:
            b64 = im.get("image_base64") or ""
            if b64 and not b64.startswith("data:"):
                b64 = "data:image/jpeg;base64," + b64
            imgs.append({"id": im.get("id", ""), "data": b64})
        pages.append({"index": p.get("index", i) + 1 if isinstance(p.get("index", i), int) else i + 1,
                      "markdown": p.get("markdown", ""), "images": imgs})
    text = "\n\n".join(p["markdown"] for p in pages if p["markdown"]) or "No result found."
    return {"name": name, "kind": kind, "preview": preview, "pages": pages, "text": text, "seconds": round(seconds, 1),
            "usage": resp.get("usage_info", {})}


def inline_images(markdown: str, images: list[dict]) -> str:
    """Point image references in the markdown at the embedded base64 data so figures render."""
    for im in images:
        if im["data"] and im["id"]:
            markdown = markdown.replace(f"]({im['id']})", f"]({im['data']})")
    return markdown


# --------------------------------------------------------------------------- analysis
def extract_tables(markdown: str) -> list[pd.DataFrame]:
    tables, block = [], []
    for line in markdown.splitlines() + [""]:
        if line.strip().startswith("|") and line.strip().count("|") >= 2:
            block.append(line.strip())
            continue
        if len(block) >= 2:
            rows = [[c.strip() for c in ln.strip("|").split("|")] for ln in block]
            rows = [r for r in rows if not all(re.fullmatch(r":?-{2,}:?", c) or c == "" for c in r)]
            if len(rows) >= 2:
                width = len(rows[0])
                body = [(r + [""] * width)[:width] for r in rows[1:]]
                header = [h or f"col{i + 1}" for i, h in enumerate(rows[0])]
                tables.append(pd.DataFrame(body, columns=_dedupe(header)))
        block = []
    return tables


def _dedupe(cols: list[str]) -> list[str]:
    seen, out = Counter(), []
    for c in cols:
        seen[c] += 1
        out.append(c if seen[c] == 1 else f"{c}_{seen[c]}")
    return out


def keywords(text: str, top: int = 12) -> list[tuple[str, int]]:
    words = re.findall(r"[A-Za-z]{4,}", text.lower())
    return Counter(w for w in words if w not in STOP).most_common(top)


PATTERNS = {
    "email": re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}"),
    "card number": re.compile(r"\b(?:\d[ -]?){13,19}\b"),
    "ssn-style id": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    "phone": re.compile(r"(?<!\d)\+?\d[\d ()\-]{7,}\d(?!\d)"),
}


def find_sensitive(text: str) -> dict[str, int]:
    found, taken = {}, text
    for label, pat in PATTERNS.items():
        hits = pat.findall(taken)
        if hits:
            found[label] = len(hits)
        taken = pat.sub(" ", taken)
    return found


def redact(text: str) -> str:
    for label, pat in PATTERNS.items():
        text = pat.sub(f"[REDACTED {label.upper()}]", text)
    return text


def search_hits(text: str, query: str) -> int:
    return len(re.findall(re.escape(query), text, flags=re.I)) if query else 0


def highlight(text: str, query: str) -> str:
    return re.sub(f"({re.escape(query)})", r"<mark>\1</mark>", text, flags=re.I) if query else text


def doc_stats(doc: dict) -> dict:
    t = doc["text"]
    return {"pages": len(doc["pages"]), "words": len(t.split()), "chars": len(t),
            "tables": sum(len(extract_tables(p["markdown"])) for p in doc["pages"]),
            "figures": sum(len(p["images"]) for p in doc["pages"])}


# --------------------------------------------------------------------------- export
def doc_json(doc: dict, text: str | None = None) -> str:
    return json.dumps({"name": doc["name"], "pages": [{"page": p["index"], "markdown": p["markdown"]} for p in doc["pages"]],
                       "text": text if text is not None else doc["text"], "stats": doc_stats(doc)}, ensure_ascii=False, indent=2)


def build_zip(docs: list[dict], redacted: bool = False) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for i, d in enumerate(docs, 1):
            stem = re.sub(r"[^A-Za-z0-9_-]+", "_", d["name"].rsplit(".", 1)[0])[:40] or f"doc{i}"
            text = redact(d["text"]) if redacted else d["text"]
            z.writestr(f"{i:02d}_{stem}.md", text)
            z.writestr(f"{i:02d}_{stem}.json", doc_json(d, text))
            for ti, df in enumerate([t for p in d["pages"] for t in extract_tables(p["markdown"])], 1):
                z.writestr(f"{i:02d}_{stem}_table{ti}.csv", df.to_csv(index=False))
    return buf.getvalue()


# --------------------------------------------------------------------------- demo data
SAMPLE_PAGES = [
    "# Demo Invoice\n\n**Acme Demo Ltd** - Accra, Ghana\n\nBilled to: Sample Customer\n\nContact: billing@example.com | +233 20 000 0000\n\n"
    "| Item | Quantity | Unit price | Total |\n|---|---|---|---|\n| Web design | 1 | 1200.00 | 1200.00 |\n"
    "| Hosting (12 months) | 1 | 300.00 | 300.00 |\n| Support hours | 5 | 60.00 | 300.00 |\n\n**Total due: 1800.00 GHS**",
    "# Project Summary\n\nThis sample page shows how DocuSight turns a scanned document into clean, structured text. "
    "Headings, tables and lists are kept, so the output can be searched, edited and exported.\n\n"
    "## Highlights\n\n- Text extracted with layout preserved\n- Tables converted to data you can download as CSV\n"
    "- Sensitive details such as emails and phone numbers can be redacted before export\n\n"
    "Reference number: 4111 1111 1111 1111 (a public test card number used here only for the redaction demo).",
]


def sample_doc() -> dict:
    pages = [{"index": i + 1, "markdown": m, "images": []} for i, m in enumerate(SAMPLE_PAGES)]
    return {"name": "demo_invoice_and_summary.pdf", "kind": "demo", "preview": "", "pages": pages,
            "text": "\n\n".join(SAMPLE_PAGES), "seconds": 0.0, "usage": {"pages_processed": len(pages)}}
