# factcheck_web

`factcheck_web` is a public Codex skill scaffold for fact-checking articles and reports from web URLs and local documents. The current repository already includes the package contract, public metadata, the ingestion layer, the normalization layer, first-pass material classification, and a first-pass citation extractor. Full claim verification and final report orchestration are still pending.

## Installation
1. Clone the repository and `cd factcheck_web`.
2. Install the Python dependencies (for example `python3 -m pip install -r requirements.txt` once the dependency list is finalized).

## Supported Inputs
- Web URLs (HTML news articles, PDF reports hosted online).
- Local `.pdf`, `.docx`, `.txt`, `.md`, and `.html` files.

## Implemented Pipeline
1. `fetch_material.py` resolves a URL or local path and returns a structured ingestion payload.
2. `normalize_material.py` extracts normalized text and metadata, then assigns a first-pass `document_type_guess` of `article` or `report`.
3. `extract_citations.py` extracts inline URLs, DOI-like identifiers, and numbered references for later verification work.

## Testing
Run `python3 -m unittest discover -s tests -v` from the `factcheck_web` directory to verify the package contract, ingestion layer, normalization layer, and citation extraction layer.

## Current Status
- Package scaffold is in place.
- Public metadata is in place.
- Material ingestion is implemented for web URLs and supported local files.
- Material normalization is implemented with HTML, PDF, DOCX, and text fallbacks.
- Material classification is implemented as a first-pass `article` vs `report` heuristic.
- Citation extraction is implemented as a regex-based first pass for URLs, DOIs, and numbered references.
- Full claim verification and final fact-check orchestration are still pending.
