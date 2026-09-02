# Literature Review Agent

An AI agent that reads up to 50 real papers (local PDFs, direct PDF URLs, or DOIs)
and produces a `Literature_Review.docx` — summary table, per-paper analysis, and a
cross-paper comparison/gap analysis — grounded in the actual text of each paper.

## The core design constraint

The agent cannot "review" a paper it cannot access:

- Every source is resolved to a **real local PDF file** before anything else happens
  (`src/ingest.py`). DOIs are resolved via Unpaywall to an open-access PDF where
  possible; sources that can't be turned into a real file are **excluded**, not
  guessed at.
- Text is extracted from the actual PDF (`src/extract.py`), with OCR fallback for
  scanned documents. If extraction yields too little text to be reliable, that paper
  is excluded rather than summarized from its title alone.
- The LLM step (`src/analyze.py`) is given the extracted text and instructed to
  write "Not reported in the paper" for any field it can't find, rather than
  inferring a plausible-sounding value.
- Every summary keeps its source citation, and the final report includes a full
  **Access Log appendix** listing every source you gave it and what happened —
  included, excluded, or failed, and why. Nothing is quietly dropped.

## Setup

```bash
python -m venv venv && source venv/bin/activate    # Windows Git Bash: source venv/Scripts/activate
pip install -r requirements.txt

# System dependencies for OCR fallback (only needed for scanned PDFs):
#   Ubuntu/Debian: sudo apt install tesseract-ocr poppler-utils
#   macOS:         brew install tesseract poppler

cp .env.example .env
# then edit .env and fill in your key(s) — see below
```

**Use a `.env` file, not `export`.** `src/config.py` loads `.env` automatically
via `python-dotenv`, so your key persists across every new terminal/session —
no more re-exporting it each time you open a fresh tab or restart `uvicorn`.

### Choose a provider

Set `LLM_PROVIDER` in `.env` to either `gemini` or `deepseek`:

```bash
# .env
LLM_PROVIDER=gemini
GEMINI_API_KEY=AIza...
```
Get a Gemini key at https://aistudio.google.com/apikey (free tier available).

```bash
# .env
LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=sk-...
```
Get a DeepSeek key at https://platform.deepseek.com/api_keys. DeepSeek is
OpenAI-API-compatible and often cheaper; quality on structured extraction is
solid but not identical to Gemini — worth a spot-check on a paper or two
before committing to a 50-paper run either way.

Both providers go through `src/llm_client.py`, which handles retries with
backoff on transient errors (429/500/503/504) identically for either one —
nothing else in the codebase needs to change when you switch.

## Usage — CLI

```bash
# Mix of local PDFs, direct PDF URLs, and DOIs, one per line
cat > sources.txt << 'EOF'
papers/paper1.pdf
https://arxiv.org/pdf/2301.00001.pdf
10.1109/ACCESS.2020.1234567
EOF

python src/main.py sources.txt

# Or pass sources directly on the command line
python src/main.py papers/*.pdf

# Optionally set a review methodology (see Review Types below) — this shifts
# the extraction/synthesis emphasis, e.g. QES pulls themes instead of metrics
python src/main.py --type qes papers/*.pdf
```

Output lands in `output/Literature_Review.docx`.

## Usage — Web (frontend + API)

The `frontend/` app (React) drives this same pipeline over HTTP via
`src/server.py` (FastAPI). Run both:

```bash
# Terminal 1 — backend
cd src
uvicorn server:app --reload --port 8000

# Terminal 2 — frontend
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`, pick a review type and source method, provide
sources, and start the review. The UI polls job status live and offers a
download once the `.docx` is ready. See `frontend/README.md` for the full
endpoint contract.

## Pipeline

```
sources.txt / CLI args / frontend request
        │
        ▼
ingest.py         — resolves each source to a real PDF file (or flags it as inaccessible)
        │
        ▼
extract.py        — extracts text (OCR fallback for scans); flags unreadable PDFs
        │
        ▼
analyze.py         — per-paper structured extraction via llm_client (Gemini or
                     DeepSeek), grounded in that paper's text only, with
                     "Not reported" for absent fields
        │
        ▼
compare.py         — cross-paper synthesis, working only from the structured extractions
        │
        ▼
report.py          — builds Literature_Review.docx (summary table, per-paper sections,
                     comparison, access-log appendix)

pipeline.py runs all five steps in order and is shared by both main.py (CLI)
and server.py (API) so a CLI run and a web run behave identically.
```

## Review types

Defined once in `src/review_types.py` (ids match `frontend/src/data/reviewTypes.js`
exactly): `slr`, `meta`, `scoping`, `mapping`, `critical`, `narrative`, `qes`.
Each carries short prompt guidance injected into the `analyze.py` and
`compare.py` system prompts — e.g. Meta-Analysis extraction prioritizes effect
sizes and flags what can't be pooled; Mapping Review synthesis catalogs
coverage instead of synthesizing findings; QES pulls qualitative themes
instead of quantitative metrics. The structured JSON schema stays the same
across all types so the report table always renders — only the emphasis and
synthesis framing shifts.

## API endpoints (`src/server.py`)

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/api/uploads` | Accepts PDF files, returns `{ paths }` |
| `GET`  | `/api/database-search?database=&query=` | Real PubMed/arXiv search, returns `{ results }` |
| `POST` | `/api/reviews` | Starts a review job, returns `{ jobId }` |
| `GET`  | `/api/reviews/{id}` | Job status: stage, progress, skipped sources, errors |
| `GET`  | `/api/reviews/{id}/download` | The finished `.docx` once `status == "done"` |

Jobs run in a background thread with an in-memory store — fine for local/dev
use. For production, swap `JOBS` for a real queue/DB so state survives a
restart and multiple workers can share it.

Database search hits the real PubMed (NCBI E-utilities) and arXiv APIs —
no API key needed for either. Selecting a search result and starting a
review resolves it to a real DOI or PDF URL server-side (cached from the
search response) rather than trusting an id sent back from the client.

## Cost & scale notes

- Each paper costs roughly 1 LLM call (2 for very long papers, due to map-reduce
  chunking). For 50 papers, budget ~50-60 calls plus 1 comparison call.
- Extraction and analysis are cached in `cache/` by content hash (and model/provider,
  so switching `LLM_PROVIDER` or `MODEL` can't accidentally return another combo's
  stale result), so re-running on the same PDFs is free/instant.
- `MAX_PAPERS`, `MIN_EXTRACTED_WORDS`, and the model ids are all in `src/config.py`.
- Google's Gemini model names have shifted several times during development of this
  project — if you hit a 404 saying a model is deprecated/unavailable, that error
  message is more current than anything hardcoded here; update `GEMINI_MODEL` in
  `config.py` to whatever it names.

## Extending

- **Add a vector DB (ChromaDB/FAISS)** if you later want to *chat* with the corpus
  (ask ad-hoc questions across all 50 papers) rather than just get a fixed review —
  not needed for the review-generation task itself, which reads each paper in full.
- **Swap in LangGraph/CrewAI** if you want retries, parallel agent execution, or a
  more complex control flow (e.g. a "critic" agent that checks the summary against
  the source text before accepting it). The current linear pipeline is simpler to
  debug and sufficient for this task.
- **PRISMA-style screening**: if you want the agent to also *select* which papers
  belong in the review (inclusion/exclusion criteria) rather than review everything
  given to it, add a screening step between `ingest.py` and `extract.py`.
