import SelectCard from "./SelectCard";
import { REVIEW_TYPES } from "../data/reviewTypes";

export default function ReviewTypeDrawer({ value, onChange, onNext }) {
  return (
    <>
      <p className="record-heading">Record 01 / 04 — Methodology</p>
      <h2 className="record-title">Select the review type</h2>

      <div className="card-grid">
        {REVIEW_TYPES.map((rt) => (
          <SelectCard
            key={rt.id}
            code={rt.code}
            name={rt.name}
            description={rt.description}
            bestFor={rt.bestFor}
            selected={value === rt.id}
            onClick={() => onChange(rt.id)}
          />
        ))}
      </div>

      <div className="drawer-actions">
        <span />
        <button className="btn btn-primary" disabled={!value} onClick={onNext}>
          Next: Source Method
        </button>
      </div>
    </>
  );
}
