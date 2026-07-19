.PHONY: companion-fetch companion-extract companion-validate companion-corpus \
	companion-chunk companion-embed companion-upload companion-index \
	companion-eval-dry-run companion-eval test-companion-corpus

PYTHON ?= python3
MANIFEST ?= data/companion_guide/manifests/source_manifest.yaml

companion-fetch:
	$(PYTHON) scripts/companion_guide/fetch_sources.py --manifest $(MANIFEST)

companion-extract:
	$(PYTHON) scripts/companion_guide/extract_documents.py --manifest $(MANIFEST)

companion-validate:
	$(PYTHON) scripts/companion_guide/validate_corpus.py --manifest $(MANIFEST)

companion-corpus: companion-fetch companion-extract companion-validate

companion-chunk:
	$(PYTHON) scripts/companion_guide/chunk_documents.py --manifest $(MANIFEST)

companion-embed:
	$(PYTHON) scripts/companion_guide/embed_chunks.py --manifest $(MANIFEST)

companion-upload:
	$(PYTHON) scripts/companion_guide/embed_chunks.py --manifest $(MANIFEST) --upload-only

companion-index: companion-chunk companion-embed

companion-eval-dry-run:
	$(PYTHON) scripts/companion_guide/evaluate_retrieval.py --dry-run

companion-eval:
	$(PYTHON) scripts/companion_guide/evaluate_retrieval.py --local

test-companion-corpus:
	$(PYTHON) -m pytest tests/companion_guide -q
