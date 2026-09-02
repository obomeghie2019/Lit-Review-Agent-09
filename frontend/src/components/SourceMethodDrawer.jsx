import SelectCard from "./SelectCard";
import { SOURCE_METHODS } from "../data/sourceMethods";

export default function SourceMethodDrawer({ value, onChange, onNext, onBack }) {
  return (
    <>
      <p className="record-heading">Record 02 / 04 — Acquisition</p>
      <h2 className="record-title">How will sources be supplied?</h2>

      <div className="card-grid">
        {SOURCE_METHODS.map((sm) => (
          <SelectCard
            key={sm.id}
            code={sm.code}
            name={sm.name}
            description={sm.description}
            selected={value === sm.id}
            onClick={() => onChange(sm.id)}
          />
        ))}
      </div>

      <div className="drawer-actions">
        <button className="btn btn-ghost" onClick={onBack}>
          Back
        </button>
        <button className="btn btn-primary" disabled={!value} onClick={onNext}>
          Next: Provide Sources
        </button>
      </div>
    </>
  );
}
