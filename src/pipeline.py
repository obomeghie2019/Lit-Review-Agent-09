"""
Core pipeline logic, factored out so both the CLI (main.py) and the FastAPI
server (server.py) drive the exact same steps:

    ingest -> extract -> analyze (per paper) -> compare -> report

`progress_cb`, if given, is called as `progress_cb(event: str, detail: dict)`
after each meaningful step, so a caller (e.g. the API server) can track job
progress without duplicating pipeline logic.
"""
import os
from typing import Callable, Optional

from config import MAX_PAPERS, OUTPUT_DIR
import ingest
import extract
import analyze
import compare
import report


def run_pipeline(sources: list[str], review_type: str = "", out_filename: str = "Literature_Review.docx",
                  progress_cb: Optional[Callable[[str, dict], None]] = None) -> dict:
    """Returns {"out_path": str, "analyses": list, "access_log": list, "comparison_text": str}"""

    def emit(event, **detail):
        if progress_cb:
            progress_cb(event, detail)

    if len(sources) > MAX_PAPERS:
        sources = sources[:MAX_PAPERS]

    emit("resolving", total=len(sources))
    records = ingest.collect(sources)

    access_log = []
    readable_records = []
    for rec in records:
        access_log.append({"source_input": rec.source_input, "status": rec.status, "notes": rec.notes})
        if rec.status == "ok":
            readable_records.append(rec)
        else:
            emit("source_skipped", source=rec.source_input, status=rec.status, notes=rec.notes)

    emit("extracting", total=len(readable_records))
    analyses_for_report = []
    for i, rec in enumerate(readable_records):
        extracted = extract.extract(rec.resolved_path)
        if not extracted.readable:
            note = (f"Extracted only {extracted.word_count} words "
                    f"(method: {extracted.extraction_method}) — below the reliability threshold. "
                    f"Excluded to avoid fabricating a summary.")
            access_log.append({"source_input": rec.source_input, "status": "unreadable", "notes": note})
            emit("source_skipped", source=rec.source_input, status="unreadable", notes=note)
            continue

        emit("analyzing", index=i + 1, total=len(readable_records), source=rec.citation_hint)
        result = analyze.analyze_paper(
            extracted_text=extracted.text,
            source_citation=rec.citation_hint or rec.source_input,
            extraction_method=extracted.extraction_method,
            word_count=extracted.word_count,
            review_type=review_type,
        )
        if result.error:
            access_log.append({"source_input": rec.source_input, "status": "analysis_error",
                                "notes": result.error})
            emit("source_skipped", source=rec.source_input, status="analysis_error", notes=result.error)
            continue

        analyses_for_report.append({"citation": result.source_citation, "data": result.data, "error": None})
        emit("analyzed", source=rec.citation_hint)

    if not analyses_for_report:
        emit("failed", reason="No papers were successfully read and analyzed.")
        return {"out_path": None, "analyses": [], "access_log": access_log, "comparison_text": ""}

    emit("comparing", total=len(analyses_for_report))
    comparison_text = compare.synthesize_comparison(analyses_for_report, review_type=review_type)

    out_path = os.path.join(OUTPUT_DIR, out_filename)
    report.build_report(analyses_for_report, comparison_text, access_log, out_path,
                         title="Literature Review")

    emit("done", out_path=out_path, included=len(analyses_for_report), total=len(sources))
    return {
        "out_path": out_path,
        "analyses": analyses_for_report,
        "access_log": access_log,
        "comparison_text": comparison_text,
    }
