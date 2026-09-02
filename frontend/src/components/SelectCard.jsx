export default function SelectCard({ code, name, description, bestFor, selected, onClick }) {
  return (
    <button
      type="button"
      className={`select-card${selected ? " is-selected" : ""}`}
      onClick={onClick}
      aria-pressed={selected}
    >
      <span className="stamp" aria-hidden="true">
        SELECTED
      </span>
      <span className="code">{code}</span>
      <p className="name">{name}</p>
      <p className="desc">{description}</p>
      {bestFor && <p className="best-for">Best for: {bestFor}</p>}
    </button>
  );
}
