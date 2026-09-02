# Literature Review Agent — Frontend

A four-step setup flow for launching a review: pick the methodology, pick how
sources will be supplied, provide the sources, confirm and start. Styled as a
library card-catalog ("Accession Desk") — drawer tabs for steps, index cards
for selections, a stamp for what's chosen.

## Setup

```bash
npm install
npm run dev
```

Opens at `http://localhost:5173`.

## Connecting to the backend

All network calls live in `src/api/client.js`. The backend is `../src/server.py`
(FastAPI) — start it before the frontend to run a live review:

```bash
cd ../src
export GEMINI_API_KEY="AIza..."
uvicorn server:app --reload --port 8000
```

Set the backend URL via an env var if it's not on the default port:

```bash
# .env.local
VITE_API_BASE_URL=http://localhost:8000
```

Endpoint contract (implemented, not speculative):

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/api/uploads` | `multipart/form-data` files → `{ paths: string[] }` |
| `POST` | `/api/reviews` | `{ reviewType, sourceMethod, sources }` → `{ jobId }` |
| `GET`  | `/api/reviews/:id` | `{ status, stage, progress?, skipped?, error?, paper_count? }` |
| `GET`  | `/api/reviews/:id/download` | The finished `.docx` (once `status: "done"`) |
| `GET`  | `/api/database-search?database=&query=` | `{ results: [{ id, title, authors, year }] }` — real PubMed/arXiv data |

The app polls `/api/reviews/:id` every 2s while a job runs and shows a
download button once it's done, with an expandable list of any sources that
were excluded and why.

## Review types supported

SLR, Meta-Analysis, Scoping Review, Mapping Review, Critical Review,
Narrative/Traditional Review, Qualitative Evidence Synthesis — defined in
`src/data/reviewTypes.js`. The chosen `reviewType.id` is sent to the backend;
your `analyze.py`/`compare.py` prompts can branch on it to change synthesis
style (e.g. QES should synthesize themes, not pool statistics; Meta-Analysis
should look for effect sizes to pool).

## Structure

```
src/
  api/client.js              — all backend calls, one place to swap URLs
  data/reviewTypes.js         — the 7 methodologies + descriptions
  data/sourceMethods.js       — PDF / DOI / URL / Database definitions
  components/
    DrawerRail.jsx             — step navigation (catalog drawer tabs)
    SelectCard.jsx             — selectable index card w/ stamp
    ReviewTypeDrawer.jsx        — step 1
    SourceMethodDrawer.jsx      — step 2
    SourceInputDrawer.jsx       — step 3 (routes to the right sub-form)
    FileDropzone.jsx            — PDF upload sub-form
    SourceListInput.jsx         — DOI/URL textarea sub-form
    DatabaseSearch.jsx          — PubMed/arXiv search sub-form
    ConfirmDrawer.jsx           — step 4, submit
  App.jsx                     — orchestrates the 4-step flow + submit state
  App.css                     — the Accession design system
  index.css                   — tokens, fonts, base resets
```
