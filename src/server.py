"""
FastAPI Server
================
Wraps pipeline.run_pipeline for the React frontend. Endpoints match
frontend/src/api/client.js and frontend/README.md exactly:

    POST /api/uploads                          -> { paths: [...] }
    POST /api/reviews                           -> { jobId }
    GET  /api/reviews/{job_id}                  -> job status/progress
    GET  /api/reviews/{job_id}/download          -> the finished .docx
    GET  /api/database-search?database=&query=  -> { results: [...] }

Run with:
    uvicorn server:app --reload --port 8000
(from inside src/, with GEMINI_API_KEY set)
"""
import os
import uuid
import threading
import shutil
from typing import Optional

from fastapi import FastAPI, UploadFile, File, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from config import PAPERS_DIR, OUTPUT_DIR, MAX_PAPERS
from pipeline import run_pipeline
from review_types import REVIEW_TYPES
import database_search

app = FastAPI(title="Literature Review Agent API")

FRONTEND_ORIGIN = os.environ.get("FRONTEND_ORIGIN", "http://localhost:5173")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_ORIGIN],
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- In-memory job store -----------------------------------------------
# Fine for a single-process local/dev deployment. Swap for Redis or a DB
# table if this needs to survive restarts or run across multiple workers.
JOBS: dict[str, dict] = {}

# Caches database-search results so a later /api/reviews call can resolve a
# selected result id (e.g. "arxiv:2301.00001") back to a real DOI/URL rather
# than trusting an id the client could otherwise fabricate.
SEARCH_RESULT_CACHE: dict[str, dict] = {}


# --- Request/response models --------------------------------------------
class StartReviewRequest(BaseModel):
    reviewType: str
    sourceMethod: str
    sources: list[str]


# --- Uploads --------------------------------------------------------------
@app.post("/api/uploads")
async def upload_pdfs(files: list[UploadFile] = File(...)):
    if len(files) > MAX_PAPERS:
        raise HTTPException(400, f"Too many files (max {MAX_PAPERS}).")

    saved_paths = []
    for f in files:
        if not (f.filename or "").lower().endswith(".pdf"):
            continue
        dest_name = f"{uuid.uuid4().hex[:10]}_{os.path.basename(f.filename)}"
        dest_path = os.path.join(PAPERS_DIR, dest_name)
        with open(dest_path, "wb") as out:
            shutil.copyfileobj(f.file, out)
        saved_paths.append(dest_path)

    if not saved_paths:
        raise HTTPException(400, "No valid PDF files were uploaded.")

    return {"paths": saved_paths}


# --- Database search --------------------------------------------------------
@app.get("/api/database-search")
def database_search_endpoint(database: str = Query(...), query: str = Query(...)):
    if database not in ("pubmed", "arxiv"):
        raise HTTPException(400, "database must be 'pubmed' or 'arxiv'")
    if not query.strip():
        raise HTTPException(400, "query must not be empty")

    try:
        results = database_search.search(database, query)
    except Exception as e:
        raise HTTPException(502, f"Database search failed: {e}")

    for r in results:
        SEARCH_RESULT_CACHE[r["id"]] = r

    return {"results": [{"id": r["id"], "title": r["title"], "authors": r["authors"], "year": r["year"]}
                         for r in results]}


# --- Reviews ----------------------------------------------------------------
def _resolve_sources(source_method: str, sources: list[str]) -> list[str]:
    """Turns whatever the frontend sent for this method into strings
    ingest.py understands (local paths, DOIs, or direct PDF URLs)."""
    if source_method == "pdf":
        return sources  # already absolute paths from /api/uploads
    if source_method in ("doi", "url"):
        return sources
    if source_method == "database":
        resolved = []
        for result_id in sources:
            cached = SEARCH_RESULT_CACHE.get(result_id)
            if not cached:
                continue  # unknown id — skip rather than guess at a source
            # Prefer the DOI (ingest.py resolves it via Unpaywall for an OA PDF);
            # fall back to the direct URL (e.g. arXiv's PDF link) if no DOI exists.
            resolved.append(cached.get("doi") or cached.get("url"))
        return [r for r in resolved if r]
    raise HTTPException(400, f"Unknown sourceMethod: {source_method}")


def _run_job(job_id: str, sources: list[str], review_type: str):
    def progress_cb(event, detail):
        job = JOBS[job_id]
        job["last_event"] = event
        job["detail"] = detail
        if event == "resolving":
            job["stage"] = "resolving"
        elif event == "extracting":
            job["stage"] = "extracting"
        elif event == "analyzing":
            job["stage"] = "analyzing"
            job["progress"] = {"index": detail["index"], "total": detail["total"]}
        elif event == "comparing":
            job["stage"] = "comparing"
        elif event == "source_skipped":
            job.setdefault("skipped", []).append(detail)

    try:
        result = run_pipeline(sources, review_type=review_type, out_filename=f"{job_id}.docx",
                               progress_cb=progress_cb)
        if not result["out_path"]:
            JOBS[job_id]["status"] = "failed"
            JOBS[job_id]["error"] = "No papers were successfully read and analyzed."
        else:
            JOBS[job_id]["status"] = "done"
            JOBS[job_id]["out_path"] = result["out_path"]
            JOBS[job_id]["access_log"] = result["access_log"]
            JOBS[job_id]["paper_count"] = len(result["analyses"])
    except Exception as e:
        JOBS[job_id]["status"] = "failed"
        JOBS[job_id]["error"] = str(e)


@app.post("/api/reviews")
def start_review(req: StartReviewRequest):
    if req.reviewType not in REVIEW_TYPES:
        raise HTTPException(400, f"Unknown reviewType. Options: {', '.join(REVIEW_TYPES)}")
    if not req.sources:
        raise HTTPException(400, "No sources provided.")

    resolved = _resolve_sources(req.sourceMethod, req.sources)
    if not resolved:
        raise HTTPException(400, "None of the given sources could be resolved.")

    job_id = uuid.uuid4().hex[:12]
    JOBS[job_id] = {"status": "running", "stage": "queued"}

    thread = threading.Thread(target=_run_job, args=(job_id, resolved, req.reviewType), daemon=True)
    thread.start()

    return {"jobId": job_id}


@app.get("/api/reviews/{job_id}")
def get_review_status(job_id: str):
    job = JOBS.get(job_id)
    if not job:
        raise HTTPException(404, "Unknown job id.")
    return job


@app.get("/api/reviews/{job_id}/download")
def download_review(job_id: str):
    job = JOBS.get(job_id)
    if not job:
        raise HTTPException(404, "Unknown job id.")
    if job.get("status") != "done":
        raise HTTPException(409, f"Job is not finished yet (status: {job.get('status')}).")
    return FileResponse(job["out_path"], filename="Literature_Review.docx",
                         media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document")


@app.get("/api/health")
def health():
    return {"status": "ok"}
