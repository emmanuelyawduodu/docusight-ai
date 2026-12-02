<div align="center">

![DocuSight AI banner](docusight-banner.png)

# DocuSight AI

**Turn PDFs and images into clean, searchable text, data tables and exports, with built-in privacy redaction.**

[![Live demo](https://img.shields.io/badge/Live%20demo-Streamlit-2dd4bf?style=for-the-badge&logo=streamlit&logoColor=white)](https://docusight-ai.streamlit.app/)
![Python](https://img.shields.io/badge/Python-3.10%2B-38bdf8?style=for-the-badge&logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-a78bfa?style=for-the-badge)

Built by **Emmanuel Duodu**

</div>

---

## Try it in 10 seconds

Open the [live app](https://docusight-ai.streamlit.app/) and leave **Demo mode** switched on in the sidebar. Click **Process document** to explore a sample invoice. No account and no API key are needed for the demo.

To read your own files, switch demo mode off and paste a Mistral API key in the sidebar.

## What it does

DocuSight sends a PDF or image to the [Mistral OCR](https://docs.mistral.ai/capabilities/document/) service and turns the result into something you can use.

| Feature | What you get |
|---|---|
| **Two inputs** | Upload up to 5 files, or paste web addresses (PDF or image) |
| **Rendered view** | Headings, lists and layout kept, with a page picker |
| **Search** | Find a word or phrase, with matches highlighted |
| **Tables to CSV** | Tables found in the document become data you can download |
| **Figures** | Embedded images are extracted into a gallery |
| **Insights** | Top keywords, words per page, reading time |
| **Privacy scan and redaction** | Finds emails, phone numbers, card numbers and ID-style numbers, and can hide them in the view and in exports |
| **Export** | Markdown, plain text and JSON per document, or a ZIP of everything |
| **Demo mode** | A sample document so anyone can try the app without an API key |

## How it works

```text
Upload or URL  ->  Mistral OCR API  ->  pages (markdown + figures)
                                          |
        search / tables / keywords / privacy scan  ->  view + export
```

1. The file is read in your session and sent to the Mistral OCR API.
2. The API returns each page as markdown, plus any extracted figures.
3. Local code (`ocr_tools.py`) then finds tables, counts keywords, scans for sensitive data and builds the exports.

## Run it locally

You need Python 3.10 or newer.

```bash
git clone https://github.com/emmanuelnanaduodu99/docusight-ai.git
cd docusight-ai
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS / Linux
pip install -r requirements.txt
streamlit run main.py
```

Open the address Streamlit prints (usually `http://localhost:8501`).

### API key

Get a key from [Mistral](https://console.mistral.ai/) and paste it into the sidebar. It is used only for your current session and is never written to disk by this app. Never commit a key to GitHub.

## Project structure

```text
docusight-ai/
|-- main.py              # Streamlit app: layout, inputs, results
|-- theme.py             # Dark teal theme, animated scanner banner, UI helpers
|-- ocr_tools.py         # API call, table extraction, keywords, redaction, export
|-- tests/               # Unit tests for ocr_tools.py
|-- .streamlit/config.toml
|-- requirements.txt
`-- docusight-banner.png
```

`ocr_tools.py` has no Streamlit code in it, so the logic can be tested on its own:

```bash
pip install pytest
pytest -q
```

## Privacy and limits

- Files you process are sent to Mistral's service to be read. Do not upload documents you are not allowed to share.
- Redaction uses pattern matching (emails, phone numbers, card-style numbers, ID-style numbers). It catches common formats but is **not guaranteed** to find everything, so review exports before sharing them.
- Table detection works on tables the OCR returns as markdown; unusual layouts may not be detected.
- OCR accuracy depends on scan quality. Check important numbers against the original.
- The maximum file size is 50 MB.

## Tech stack

Python, [Streamlit](https://streamlit.io/), [Mistral OCR](https://docs.mistral.ai/capabilities/document/), httpx, pandas.

## Roadmap

- Side-by-side comparison of two documents
- Language detection and translation of the extracted text
- Saved sessions and shareable result links

## License

Released under the [MIT License](LICENSE).

## Author

**Emmanuel Duodu**: [GitHub](https://github.com/emmanuelnanaduodu99)

If this project helped you, a star on the repository is appreciated.
