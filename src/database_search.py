"""
Database Search
==================
Real queries against PubMed (NCBI E-utilities) and arXiv, used by the
"Search a Database" source method in the frontend. Results carry enough
info (a DOI or a direct PDF URL) to be handed straight to ingest.py if the
user selects them — the agent never invents a source it hasn't actually
found through these APIs.
"""
import httpx
import xml.etree.ElementTree as ET

PUBMED_ESEARCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
PUBMED_ESUMMARY = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"
ARXIV_API = "http://export.arxiv.org/api/query"


def search_pubmed(query: str, max_results: int = 15) -> list[dict]:
    with httpx.Client(timeout=20) as client:
        search_resp = client.get(PUBMED_ESEARCH, params={
            "db": "pubmed", "term": query, "retmax": max_results, "retmode": "json",
        })
        search_resp.raise_for_status()
        ids = search_resp.json().get("esearchresult", {}).get("idlist", [])
        if not ids:
            return []

        summary_resp = client.get(PUBMED_ESUMMARY, params={
            "db": "pubmed", "id": ",".join(ids), "retmode": "json",
        })
        summary_resp.raise_for_status()
        summary_data = summary_resp.json().get("result", {})

    results = []
    for pmid in ids:
        doc = summary_data.get(pmid)
        if not doc:
            continue
        authors = ", ".join(a.get("name", "") for a in doc.get("authors", [])[:3])
        if len(doc.get("authors", [])) > 3:
            authors += " et al."
        doi = next((eid.get("value") for eid in doc.get("articleids", [])
                    if eid.get("idtype") == "doi"), None)
        results.append({
            "id": f"pubmed:{pmid}",
            "title": doc.get("title", "Untitled").rstrip("."),
            "authors": authors or "Unknown authors",
            "year": (doc.get("pubdate", "") or "")[:4],
            "source": "PubMed",
            "doi": doi,
            "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
        })
    return results


def search_arxiv(query: str, max_results: int = 15) -> list[dict]:
    with httpx.Client(timeout=20) as client:
        resp = client.get(ARXIV_API, params={
            "search_query": f"all:{query}", "start": 0, "max_results": max_results,
        })
        resp.raise_for_status()

    ns = {"atom": "http://www.w3.org/2005/Atom"}
    root = ET.fromstring(resp.text)

    results = []
    for entry in root.findall("atom:entry", ns):
        arxiv_id = (entry.findtext("atom:id", default="", namespaces=ns) or "").rstrip("/").split("/")[-1]
        title = " ".join((entry.findtext("atom:title", default="", namespaces=ns) or "").split())
        authors = [a.findtext("atom:name", default="", namespaces=ns)
                   for a in entry.findall("atom:author", ns)]
        published = entry.findtext("atom:published", default="", namespaces=ns) or ""
        pdf_url = next(
            (link.get("href") for link in entry.findall("atom:link", ns)
             if link.get("title") == "pdf"),
            f"https://arxiv.org/pdf/{arxiv_id}.pdf" if arxiv_id else None,
        )
        author_str = ", ".join(authors[:3]) + (" et al." if len(authors) > 3 else "")
        results.append({
            "id": f"arxiv:{arxiv_id}",
            "title": title or "Untitled",
            "authors": author_str or "Unknown authors",
            "year": published[:4],
            "source": "arXiv",
            "doi": None,
            "url": pdf_url,
        })
    return results


def search(database: str, query: str, max_results: int = 15) -> list[dict]:
    if database == "pubmed":
        return search_pubmed(query, max_results)
    if database == "arxiv":
        return search_arxiv(query, max_results)
    raise ValueError(f"Unknown database: {database}")
