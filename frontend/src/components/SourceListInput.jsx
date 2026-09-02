export default function SourceListInput({ label, placeholder, hint, value, onChange }) {
  return (
    <div className="field-group">
      <label className="field-label" htmlFor="source-list">
        {label}
      </label>
      <textarea
        id="source-list"
        className="textarea-input"
        placeholder={placeholder}
        value={value}
        onChange={(e) => onChange(e.target.value)}
      />
      <p className="field-hint">{hint}</p>
    </div>
  );
}
