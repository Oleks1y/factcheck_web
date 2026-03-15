---
name: factcheck_web
description: >
  Use when developing or validating the scaffold for a public skill that
  ingests articles or reports from web URLs, PDF URLs, or local documents,
  normalizes the material, classifies it, and prepares it for source-backed
  verification.
---

# factcheck_web

`factcheck_web` is currently a scaffold for a public skill that accepts both web URLs (HTML or PDF) and local documents (`.pdf`, `.docx`, `.txt`, `.md`, `.html`). The current implementation can ingest inputs, normalize the extracted material, classify it as either an `article` or a `report`, and pull first-pass citations. The remaining work is to turn that normalized representation into full claim extraction, source appraisal, and verification outputs.

## Workflow
1. **fetch_material** is the ingestion entrypoint for a URL or file path and tags `source_kind`.
2. **normalize_material** is the normalization step for extracting metadata, headings, body text, and a first-pass `document_type_guess`.
3. **extract_citations** performs a first-pass parse of inline URLs, DOIs, and numbered references.
4. The final implemented skill will add claim extraction and a Markdown report with a `claim_accuracy` section and a separate `material_reliability` section that highlights provenance, methodology, and sponsor context.

## Current Outputs
- Ingestion payloads that distinguish between web HTML, web PDF, binary URLs, and supported local formats.
- Normalized material objects with consistent keys for `title`, `body_text`, `citations`, `headings`, and `document_type_guess`.
- First-pass citation lists that later verification steps can trace back to sources.

Every final verdict is intended to be **source-backed**, explaining which references were used and how strongly they support each claim. The target output is designed around source-backed verdicts rather than unsupported summary prose.
