const STAGE_LABELS = {
  queued: "Queued",
  resolving: "Resolving sources",
  extracting: "Extracting text from PDFs",
  analyzing: "Analyzing papers",
  comparing: "Synthesizing cross-paper comparison",
};

export default function ReviewProgress({ jobStatus, onDownload, downloading }) {
  if (!jobStatus) return null;

  const { status, stage, progress, skipped, error, paper_count } = jobStatus;

  return (
    <div className="field-group">
      <span className="field-label">Review status</span>

      {status === "running" && (
        <div className="status-banner info">
          {STAGE_LABELS[stage] || "Working"}
          {stage === "analyzing" && progress ? ` — paper ${progress.index} of ${progress.total}` : ""}
          …
        </div>
      )}

      {status === "failed" && (
        <div className="status-banner error">
          {error || "The review could not be completed."}
        </div>
      )}

      {status === "done" && (
        <div className="status-banner info">
          Done — {paper_count} {paper_count === 1 ? "paper" : "papers"} included in the review.
        </div>
      )}

      {skipped && skipped.length > 0 && (
        <details style={{ marginTop: 12 }}>
          <summary style={{ cursor: "pointer", fontFamily: "var(--font-mono)", fontSize: 12 }}>
            {skipped.length} source(s) excluded — view why
          </summary>
          <ul className="file-list" style={{ marginTop: 10 }}>
            {skipped.map((s, i) => (
              <li key={i} style={{ flexDirection: "column", alignItems: "flex-start", gap: 4 }}>
                <span style={{ fontWeight: 600 }}>{s.source}</span>
                <span>Status: {s.status}</span>
                {s.notes && <span style={{ color: "var(--ink-soft)" }}>{s.notes}</span>}
              </li>
            ))}
          </ul>
        </details>
      )}

      {status === "done" && (
        <button className="btn btn-primary" style={{ marginTop: 16 }} onClick={onDownload} disabled={downloading}>
          {downloading ? "Preparing download…" : "Download Literature_Review.docx"}
        </button>
      )}
    </div>
  );
}
