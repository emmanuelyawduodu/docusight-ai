import io
import zipfile

import ocr_tools as o


def test_extract_tables_from_sample():
    t = [tb for p in o.SAMPLE_PAGES for tb in o.extract_tables(p)]
    assert len(t) == 1 and list(t[0].columns) == ["Item", "Quantity", "Unit price", "Total"] and len(t[0]) == 3


def test_extract_tables_handles_ragged_and_duplicate_headers():
    md = "| a | a |\n|---|---|\n| 1 |\n\ntext"
    df = o.extract_tables(md)[0]
    assert list(df.columns) == ["a", "a_2"] and df.iloc[0].tolist() == ["1", ""]


def test_find_sensitive_and_redact():
    text = "Mail me at a.b@example.com or call +233 20 000 0000. Card 4111 1111 1111 1111."
    found = o.find_sensitive(text)
    assert found["email"] == 1 and found["card number"] == 1 and found["phone"] == 1
    out = o.redact(text)
    assert "example.com" not in out and "4111" not in out and "REDACTED EMAIL" in out


def test_inline_images_and_parse_response():
    resp = {"pages": [{"index": 0, "markdown": "![img-0.jpeg](img-0.jpeg)", "images": [{"id": "img-0.jpeg", "image_base64": "QUJD"}]}],
            "usage_info": {"pages_processed": 1}}
    d = o.parse_response(resp, "x.pdf", "pdf", "u", 1.234)
    assert d["pages"][0]["images"][0]["data"].startswith("data:image/jpeg;base64,")
    assert "data:image" in o.inline_images(d["pages"][0]["markdown"], d["pages"][0]["images"])
    assert d["seconds"] == 1.2 and o.doc_stats(d)["figures"] == 1


def test_keywords_and_search():
    kw = dict(o.keywords("invoice invoice payment payment payment the and with"))
    assert kw["payment"] == 3 and "with" not in kw
    assert o.search_hits("Alpha beta ALPHA", "alpha") == 2 and "<mark>ALPHA</mark>" in o.highlight("x ALPHA", "alpha")


def test_zip_export_contains_files():
    z = zipfile.ZipFile(io.BytesIO(o.build_zip([o.sample_doc()], redacted=True)))
    names = z.namelist()
    assert any(n.endswith(".md") for n in names) and any(n.endswith(".csv") for n in names)
    assert "example.com" not in z.read([n for n in names if n.endswith(".md")][0]).decode()


def test_api_error_messages(monkeypatch):
    import httpx

    def fake_post(*a, **k):
        req = httpx.Request("POST", o.OCR_URL)
        return httpx.Response(401, request=req)

    monkeypatch.setattr(o.httpx, "post", fake_post)
    try:
        o.call_mistral_ocr("bad", "pdf", "https://x/y.pdf")
        assert False
    except ValueError as e:
        assert "rejected" in str(e)
