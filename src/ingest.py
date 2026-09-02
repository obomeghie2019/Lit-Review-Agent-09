"""
Document Collection Agent
==========================
Takes a list of sources (local file paths, direct PDF URLs, or DOIs) and
resolves each one to an actual local PDF file on disk. This is the step
that makes the "cannot review what it cannot access" constraint real:
anything that can't be resolved to a real file is flagged and dropped,
never silently guessed at.

Supported source types:
  - local path to a .pdf              -> used directly
  - http(s) URL ending in .pdf        -> downloaded
  - DOI (e.g. "10.1109/ACCESS.2020")  -> resolved via doi.org redirect;
                                          if it doesn't resolve to a PDF
                                          directly, we try Unpaywall for
                                          an open-access PDF link.
  - bare URL (landing page, not PDF)  -> flagged as "not directly accessible";
                                          left to the user to supply the PDF.

Every source produces a SourceRecord with a `status` field so failures are
visible in the final report instead of being papered over.
"""
import os
import re
import hashlib
import requests
from dataclasses import dataclass, field
from typing import Optional

from config import PAPERS_DIR

DOI_REGEX = re.compile(r"^10\.\d{4,9}/\S+$")

# Set a real contact email here if you use Unpaywall at scale (their API asks for one).
UNPAYWALL_EMAIL = os.environ.get("UNPAYWALL_EMAIL", "unpaywall_lookup@example.com")


@dataclass
class SourceRecord:
    source_input: str                 # exactly what the user gave us
    resolved_path: Optional[str] = None  # local path to the PDF, if we got one
    citation_hint: Optional[str] = None  # DOI / URL to cite in the report
    status: str = "pending"           # pending | ok | unresolved | download_error
    notes: str = ""


def _safe_filename(s: str) -> str:
    h = hashlib.sha1(s.encode()).hexdigest()[:10]
    return f"src_{h}.pdf"


def _download_pdf(url: str) -> Optional[str]:
    try:
        resp = requests.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
        resp.raise_for_status()
        content_type = resp.headers.get("Content-Type", "")
        if "pdf" not in content_type.lower() and not url.lower().endswith(".pdf"):
            return None
        dest = os.path.join(PAPERS_DIR, _safe_filename(url))
        with open(dest, "wb") as f:
            f.write(resp.content)
        return dest
    except requests.RequestException:
        return None


def _resolve_doi(doi: str) -> Optional[str]:
    """Try to get an open-access PDF for a DOI via Unpaywall; fall back to None."""
    try:
        api_url = f"https://api.unpaywall.org/v2/{doi}?email={UNPAYWALL_EMAIL}"
        r = requests.get(api_url, timeout=20)
        if r.status_code != 200:
            return None
        data = r.json()
        best = data.get("best_oa_location") or {}
        pdf_url = best.get("url_for_pdf") or best.get("url")
        if pdf_url:
            return _download_pdf(pdf_url)
    except requests.RequestException:
        pass
    return None


def resolve_source(source: str) -> SourceRecord:
    rec = SourceRecord(source_input=source)

    # 1. Local file
    if os.path.isfile(source) and source.lower().endswith(".pdf"):
        rec.resolved_path = source
        rec.citation_hint = os.path.basename(source)
        rec.status = "ok"
        return rec

    # 2. DOI
    if DOI_REGEX.match(source.strip()):
        doi = source.strip()
        rec.citation_hint = f"https://doi.org/{doi}"
        path = _resolve_doi(doi)
        if path:
            rec.resolved_path = path
            rec.status = "ok"
        else:
            rec.status = "unresolved"
            rec.notes = ("Could not obtain an open-access PDF for this DOI via Unpaywall. "
                         "The publisher copy may be paywalled. Supply the PDF manually to include it.")
        return rec

    # 3. Direct URL
    if source.startswith("http://") or source.startswith("https://"):
        rec.citation_hint = source
        if source.lower().endswith(".pdf"):
            path = _download_pdf(source)
            if path:
                rec.resolved_path = path
                rec.status = "ok"
            else:
                rec.status = "download_error"
                rec.notes = "URL looked like a PDF but the download/content-type check failed."
        else:
            rec.status = "unresolved"
            rec.notes = ("This looks like a landing page, not a direct PDF link. "
                         "Provide the direct PDF URL, DOI, or upload the file instead.")
        return rec

    rec.status = "unresolved"
    rec.notes = "Not a recognizable local path, DOI, or URL."
    return rec


def collect(sources: list[str]) -> list[SourceRecord]:
    return [resolve_source(s) for s in sources]
