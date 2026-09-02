import { REVIEW_TYPES } from "../data/reviewTypes";
import { SOURCE_METHODS } from "../data/sourceMethods";

function sourceCount(sourceMethod, sources) {
  if (sourceMethod === "pdf") return sources.files.length;
  if (sourceMethod === "doi" || sourceMethod === "url") {
    return sources.text.split("\n").map((l) => l.trim()).filter(Boolean).length;
  }
  if (sourceMethod === "database") return sources.selectedIds.length;
  return 0;
}

export default function ConfirmDrawer({
  reviewType,
  sourceMethod,
  sources,
  onBack,
  onSubmit,
  submitStatus,
  submitError,
  jobStarted,
  children,
}) {
  const rt = REVIEW_TYPES.find((r) => r.id === reviewType);
  const sm = SOURCE_METHODS.find((s) => s.id === sourceMethod);
  const count = sourceCount(sourceMethod, sources);

  return (
    <>
      <p className="record-heading">Record 04 / 04 — Confirmation</p>
      <h2 className="record-title">Confirm and start</h2>

      <dl className="summary-block">
        <dt>Methodology</dt>
        <dd>
          {rt.code} — {rt.name}
        </dd>
        <dt>Acquisition</dt>
        <dd>{sm.name}</dd>
        <dt>Sources</dt>
        <dd>
          {count} {count === 1 ? "source" : "sources"} queued
        </dd>
      </dl>

      <div className="status-banner info">
        Papers that can't be accessed or read in full will be excluded from the review and listed in
        the access-log appendix — never summarized from a title alone.
      </div>

      {submitStatus === "error" && <div className="status-banner error">{submitError}</div>}

      {children}

      <div className="drawer-actions">
        <button className="btn btn-ghost" onClick={onBack} disabled={jobStarted}>
          Back
        </button>
        {!jobStarted && (
          <button className="btn btn-primary" onClick={onSubmit} disabled={submitStatus === "loading"}>
            {submitStatus === "loading" ? "Starting…" : "Start Review"}
          </button>
        )}
      </div>
    </>
  );
}
