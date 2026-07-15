# RAG ingestion (stage 1): source fetch & text extraction

Standalone learning module for the Companion Agent project. It downloads a curated manifest of public PDF and webpage sources, saves raw files locally, extracts readable text, and writes metadata for later chunking and embedding.

**Stage 1 only** — no OpenAI calls, no chunking, no pgvector, no retrieval.

## What it does

1. Reads `SOURCES` from `source_manifest.py` (metadata + URLs only).
2. Fetches each URL with a polite `User-Agent` and a short delay between requests.
3. Saves originals under `data/raw/` (`.pdf` or `.html`).
4. Extracts text:
   - **PDF** → PyMuPDF (`fitz`)
   - **HTML** → BeautifulSoup with conservative cleanup (strip nav/scripts/forms, prefer `<main>` / `<article>`)
5. Writes cleaned text to `data/raw_text/{source_id}.txt`.
6. Appends one JSON line per source to:
   - `data/fetch_metadata.jsonl` — success records (hashes, paths, lengths, tags)
   - `data/fetch_errors.jsonl` — failures (continues to next source)

## Install

From the repo root:

```bash
cd rag_ingestion
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

No OpenAI API key is required for this stage.

## Run

```bash
cd rag_ingestion
source .venv/bin/activate
python fetch_sources.py
```

Expect a few minutes for ~28 sources (network + 1.5s pause between requests).

## Output layout

```
rag_ingestion/
├── source_manifest.py      # curated source list (metadata only)
├── fetch_sources.py        # fetch + extract script
├── requirements.txt
├── README.md
└── data/                   # gitignored — created on first run
    ├── raw/                # original PDF/HTML downloads
    │   ├── who_stress_qa.html
    │   └── who_stress_at_work_pdf.pdf
    ├── raw_text/           # extracted plain text
    │   ├── who_stress_qa.txt
    │   └── who_stress_at_work_pdf.txt
    ├── fetch_metadata.jsonl
    └── fetch_errors.jsonl
```

## Inspect results

**Quick text preview:**

```bash
head -n 40 data/raw_text/nhs_low_mood.txt
wc -c data/raw_text/*.txt
```

**Metadata (successful fetches):**

```bash
cat data/fetch_metadata.jsonl | python -m json.tool
# or one line at a time:
head -n 1 data/fetch_metadata.jsonl | python -m json.tool
```

**Failures:**

```bash
cat data/fetch_errors.jsonl | python -m json.tool
```

Each metadata record includes: `content_hash`, `text_hash`, `raw_path`, `text_path`, `byte_length`, `text_length`, `content_type`, `detected_type`, `fetched_at`, `tags`, `domain`, and manifest fields (`retrieve_when`, `use_for`, `policy_hint`).

## Known limitations

- **Webpage noise** — NHS, APA, and marketing sites often leave navigation or cookie-banner text in extracted output.
- **PDF reading order** — multi-column or scanned PDFs may extract text in the wrong order.
- **Blocking / paywalls** — Psychology Today, MIT Technology Review, OpenAI docs, and Supabase docs may return incomplete HTML, 403, or JS-shell pages.
- **URL drift** — government PDF links (WHO IRIS, SAMHSA store) move or redirect; check `fetch_errors.jsonl` after each run.
- **Licensing** — this is a dev learning corpus. Review each source’s terms before indexing in production or redistributing chunks.

## Next steps (not implemented yet)

1. **Chunk** — split `data/raw_text/*.txt` with overlap; attach manifest tags per chunk.
2. **Embed** — call OpenAI (or local) embedding models; store vectors + chunk text.
3. **Store** — Supabase Postgres + `pgvector` table keyed by `source_id`, chunk index, tags.
4. **Retrieve** — on chat, embed user message → top-k chunks → inject into companion system prompt with citations and crisis guardrails.

## Source manifest

Edit `source_manifest.py` to add/remove sources. Each entry needs:

`id`, `title`, `url`, `source_type` (`pdf` | `webpage`), `domain`, `language`, `jurisdiction`, `tags`, `retrieve_when`, `use_for`, `policy_hint`.

Re-run `fetch_sources.py` after changes (metadata files are overwritten each run).
