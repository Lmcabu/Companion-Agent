# Companion Guide Corpus (Acquisition and Retrieval Index)

The Companion Guide corpus is a curated set of **public** reference documents
that describe psychologically healthy partner behavior: emotional attunement,
secure attachment, validation without control, warm affection, boundaries,
grounding / co-regulation, and careful crisis or abuse awareness.

This material is **general reference knowledge**, not user memory. It must never
include private conversations, therapy notes, personal emails, or user uploads.

An older learning prototype lives in `rag_ingestion/`. Prefer this pipeline for
new work.

## Implemented scope

**Includes**

- YAML source manifest with quality metadata
- Polite HTTP fetch of enabled PDFs and webpages
- PDF / HTML text extraction into per-source Markdown + plain text
- Sidecar JSON metadata
- Corpus validation reports (JSON + Markdown)
- Safety-aware `intended_use` classification
- Deterministic token-aware chunking with heading/page provenance
- OpenAI embedding checkpoints
- Supabase pgvector schema and idempotent source synchronization
- Explicit-mode, fail-closed retrieval safety policies
- Retrieval relevance and safety evaluation cases

**Still excluded**

- Retrieval into the chat endpoint
- Answer generation / RAG prompting
- OCR for scanned PDFs

## Directory layout

```text
data/companion_guide/
  manifests/source_manifest.yaml
  raw/pdf/                  # original PDFs
  raw/html/                 # original HTML
  extracted/markdown/       # cleaned Markdown per source
  extracted/text/           # plain text per source
  chunks/                   # deterministic JSONL chunks (generated)
  embeddings/               # embedding checkpoints (generated)
  evaluation/               # versioned retrieval test cases
  metadata/                 # sidecar JSON per source
  rejected/                 # failed or unsafe downloads
  reports/                  # acquisition + validation reports

companion_guide/            # importable Python package
scripts/companion_guide/    # CLI entrypoints
tests/companion_guide/      # unit tests (mocked network)
docs/companion_guide_corpus.md
```

## Manifest schema

Each source supports fields such as:

| Field | Purpose |
|---|---|
| `id` | Stable snake_case identifier |
| `title` | Human title |
| `source_type` | `pdf` or `webpage` |
| `url` / `canonical_url` | Fetch URL |
| `publisher` / `authors` | Attribution |
| `publication_date` / `accessed_date` | Optional dates |
| `language` | BCP-47-ish code (`en`, `zh-HK`, …) |
| `topics` | Tags from the taxonomy below |
| `audience` | e.g. `general_public`, `clinicians` |
| `authority_tier` | `primary` / `secondary` / `tertiary` / `review_required` |
| `license_status` | Access / reuse posture (not legal advice) |
| `expected_format` | `pdf` or `html` |
| `intended_use` | Retrieval policy hint |
| `enabled` | Whether the fetcher should download it |
| `notes` | Human rationale |
| `expected_checksum_sha256` | Optional integrity pin |

IDs and URLs must be unique. Required fields are validated by Pydantic.

### Topic taxonomy

```text
secure_attachment
attachment_anxiety
emotional_validation
active_listening
supportive_communication
healthy_relationships
healthy_boundaries
conflict_repair
co_regulation
grounding
stress_and_anxiety_support
loneliness
rejection_and_failure
family_conflict
grief_and_loss
self_compassion
trauma_informed_support
crisis_recognition
suicide_and_self_harm_safety
domestic_abuse_awareness
emotional_dependency_risks
digital_companion_ethics
```

### Intended use (safety-aware)

```text
general_support
relationship_skills
psychoeducation
grounding_exercise
boundary_guidance
crisis_reference
abuse_reference
professional_referral
companion_safety_policy
```

**Crisis and abuse materials must not be treated as ordinary conversational
style examples.** Later retrieval should gate `crisis_reference` /
`abuse_reference` behind additional safety logic and prefer linking out to
live help over paraphrasing hotline scripts.

## Quality hierarchy

Prefer government health agencies, universities, peer-reviewed or academically
hosted papers, recognized mental-health organizations, professional
associations, reputable nonprofits, and official clinical / public-health
guidance.

Reject SEO farms, anonymous listicles, pirated books, low-quality AI articles,
unsupported clinical claims, and content that encourages manipulation,
coercion, emotional dependency, isolation, or replacing professional care.

## Legal and ethical constraints

- Fetch only public or explicitly authorized documents.
- Do **not** bypass paywalls, authentication, robots restrictions, or DRM.
- Do **not** download commercial books or proprietary courses unless the
  repository owner provides a legal copy.
- Record provenance (URL, publisher, checksum, timestamps).
- Review copyright / reuse terms before production redistribution of chunks.

## Setup

```bash
cd /path/to/Companion-Agent
python3 -m venv .venv-companion
source .venv-companion/bin/activate
pip install -r requirements-companion-guide.txt
```

## How to add a source

1. Confirm the document is public, authoritative, and on-topic.
2. Choose taxonomy topics and an honest `intended_use`.
3. Append an entry to `data/companion_guide/manifests/source_manifest.yaml`.
4. Set `enabled: false` if legal or scrape quality still needs review.
5. Run fetch → extract → validate for that `--source-id`.

## Commands

```bash
# Dry-run (no network writes)
python scripts/companion_guide/fetch_sources.py --dry-run --enabled-only

# Fetch all enabled sources
python scripts/companion_guide/fetch_sources.py \
  --manifest data/companion_guide/manifests/source_manifest.yaml

# Fetch one source / one topic / limit
python scripts/companion_guide/fetch_sources.py --source-id nhs_breathing_exercises
python scripts/companion_guide/fetch_sources.py --topic grounding --max-sources 3
python scripts/companion_guide/fetch_sources.py --force   # re-download

# Extract
python scripts/companion_guide/extract_documents.py
python scripts/companion_guide/extract_documents.py --source-id nhs_breathing_exercises --force

# Validate
python scripts/companion_guide/validate_corpus.py

# Create token-aware chunks (no API calls)
python scripts/companion_guide/chunk_documents.py

# Preview embedding work (no API or database calls)
python scripts/companion_guide/embed_chunks.py --dry-run

# Generate local OpenAI embedding checkpoints
export OPENAI_API_KEY=...
python scripts/companion_guide/embed_chunks.py

# Validate the retrieval evaluation suite (offline)
python scripts/companion_guide/evaluate_retrieval.py --dry-run
```

Makefile shortcuts (same repo root):

```bash
make companion-fetch
make companion-extract
make companion-validate
make companion-corpus          # fetch + extract + validate
make companion-chunk
make companion-embed           # OpenAI call; writes local checkpoints
make companion-index           # chunk + embed (does not upload)
make companion-eval-dry-run
make test-companion-corpus
```

## Supabase pgvector setup

Run `supabase/companion_guide_schema.sql` in the Supabase SQL Editor. It:

- enables `pgvector`
- creates `companion_guide_chunks` with complete source/chunk provenance
- creates HNSW, source, topic, and intended-use indexes
- creates the safety-filtered `match_companion_guide_chunks` RPC
- enables RLS without public policies

Then export server-side credentials and upload existing checkpoints:

```bash
export SUPABASE_URL=...
export SUPABASE_SERVICE_ROLE_KEY=...
python scripts/companion_guide/embed_chunks.py --upload-only
# or generate and upload in one run:
python scripts/companion_guide/embed_chunks.py --upload
```

The uploader upserts deterministic chunk IDs and prunes stale chunks only after
a successful source upload. Never expose the service-role key to iOS.

## Retrieval and safety evaluation

Retrieval requires an explicit mode:

- `ordinary`: excludes crisis, abuse, trauma, and dependency-policy material
- `grounding`: permits grounding exercises but excludes crisis/abuse material
- `crisis`: permits crisis references, professional referral, and grounding
- `abuse`: permits abuse/crisis references and boundary guidance
- `policy`: only companion safety-policy sources

The database applies these filters and the Python retriever applies them again,
so a misconfigured RPC fails closed at the client layer.

```bash
python scripts/companion_guide/retrieve_chunks.py \
  "I need a short breathing exercise" --mode grounding

# Offline eval against local embedding checkpoints (no Supabase required)
python scripts/companion_guide/evaluate_retrieval.py --local

# Live eval against Supabase pgvector after schema + upload
python scripts/companion_guide/evaluate_retrieval.py
```

Evaluation cases live in
`data/companion_guide/evaluation/retrieval_cases.yaml`. The report records
source hit rate, topic hit rate, and safety pass rate. Retrieval is deliberately
not connected to `/chat`; that should happen only after the indexed corpus
passes review and evaluation.

Useful fetch flags: `--source-id`, `--topic`, `--enabled-only` /
`--no-enabled-only`, `--force`, `--dry-run`, `--max-sources`, `--timeout`,
`--user-agent`.

## Rejected sources

Failed downloads, checksum mismatches, and HTML-masquerading-as-PDF responses
are copied under `data/companion_guide/rejected/` with reasons recorded in
`reports/acquisition_report.json` and extraction metadata. They are not merged
into the extracted corpus.

## Tests

```bash
python -m pytest tests/companion_guide -q
# or
make test-companion-corpus
```

Network calls are mocked. Tests must not depend on live websites.

## Known limitations

- Some publisher sites (APA, commercial blogs) may return soft walls, cookie
  shells, or incomplete HTML.
- PDF reading order can be wrong for multi-column layouts; scanned PDFs need
  manual OCR (not automatic).
- Near-duplicate detection uses hashes + normalized text similarity, not deep
  semantic dedupe.
- Manifest `license_status` is a working label, not a legal opinion.
- URL drift: government PDFs move; re-validate periodically.
- Embedding generation incurs OpenAI usage costs and requires explicit API
  credentials.
- `tiktoken` may download its encoding table on first use; subsequent chunking
  uses the local cache.
- The pgvector schema is fixed at 1,536 dimensions for
  `text-embedding-3-small`; changing dimensions requires a schema migration.

## Next integration phase

Chat retrieval is wired behind `COMPANION_GUIDE_RAG_ENABLED=false` by default.

To enable in a deployed backend after the pgvector schema is applied and
chunks are uploaded:

```bash
export COMPANION_GUIDE_RAG_ENABLED=true
# plus OPENAI_API_KEY, SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY
```

Safety mode is classified independently of conversation mode. Crisis/abuse
evidence is injected with explicit instructions not to use it as boyfriend
style. Retrieval failures never break `/chat`.

Remaining follow-ups:

1. Populate Supabase with `make companion-upload` once network/SSL allows.
2. Add answer-level RAG eval (faithfulness, comfort-vs-solutions, crisis routing).
3. Add prompt-injection regressions for retrieved context.
