import FileDropzone from "./FileDropzone";
import SourceListInput from "./SourceListInput";
import DatabaseSearch from "./DatabaseSearch";

function countReady(sourceMethod, sources) {
  if (sourceMethod === "pdf") return sources.files.length;
  if (sourceMethod === "doi" || sourceMethod === "url") {
    return sources.text.split("\n").map((l) => l.trim()).filter(Boolean).length;
  }
  if (sourceMethod === "database") return sources.selectedIds.length;
  return 0;
}

export default function SourceInputDrawer({ sourceMethod, sources, onChange, onNext, onBack }) {
  const ready = countReady(sourceMethod, sources);

  return (
    <>
      <p className="record-heading">Record 03 / 04 — Acquisition</p>
      <h2 className="record-title">Provide the sources</h2>

      {sourceMethod === "pdf" && (
        <FileDropzone files={sources.files} onChange={(files) => onChange({ ...sources, files })} />
      )}

      {sourceMethod === "doi" && (
        <SourceListInput
          label="DOIs (one per line)"
          placeholder={"10.1109/ACCESS.2020.1234567\n10.1016/j.example.2021.05.003"}
          hint="Each DOI is resolved via Unpaywall. Paywalled DOIs with no open-access copy will be flagged, not fabricated from."
          value={sources.text}
          onChange={(text) => onChange({ ...sources, text })}
        />
      )}

      {sourceMethod === "url" && (
        <SourceListInput
          label="Direct PDF URLs (one per line)"
          placeholder={"https://arxiv.org/pdf/2301.00001.pdf\nhttps://example.com/papers/study.pdf"}
          hint="Links must point directly to a PDF file, not a landing page."
          value={sources.text}
          onChange={(text) => onChange({ ...sources, text })}
        />
      )}

      {sourceMethod === "database" && (
        <DatabaseSearch
          selectedIds={sources.selectedIds}
          onChangeSelected={(selectedIds) => onChange({ ...sources, selectedIds })}
        />
      )}

      <div className="drawer-actions">
        <button className="btn btn-ghost" onClick={onBack}>
          Back
        </button>
        <button className="btn btn-primary" disabled={ready === 0} onClick={onNext}>
          Next: Confirm ({ready} {ready === 1 ? "source" : "sources"})
        </button>
      </div>
    </>
  );
}
