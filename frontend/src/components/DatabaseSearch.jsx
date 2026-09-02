import { useState } from "react";
import { DATABASES } from "../data/sourceMethods";
import { searchDatabase } from "../api/client";

export default function DatabaseSearch({ selectedIds, onChangeSelected }) {
  const [database, setDatabase] = useState(DATABASES[0].id);
  const [query, setQuery] = useState("");
  const [results, setResults] = useState([]);
  const [status, setStatus] = useState("idle"); // idle | loading | error
  const [errorMsg, setErrorMsg] = useState("");

  const runSearch = async () => {
    if (!query.trim()) return;
    setStatus("loading");
    setErrorMsg("");
    try {
      const data = await searchDatabase(database, query);
      setResults(data.results || []);
      setStatus("idle");
    } catch (err) {
      setStatus("error");
      setErrorMsg(
        "Couldn't reach the database search backend yet. This panel is wired to POST /api/database-search — connect it to the FastAPI service to go live."
      );
    }
  };

  const toggleResult = (id) => {
    onChangeSelected(
      selectedIds.includes(id) ? selectedIds.filter((x) => x !== id) : [...selectedIds, id]
    );
  };

  return (
    <div className="field-group">
      <span className="field-label">Database</span>
      <div className="db-toggle">
        {DATABASES.map((db) => (
          <button
            key={db.id}
            type="button"
            className={database === db.id ? "is-active" : ""}
            onClick={() => setDatabase(db.id)}
          >
            {db.name}
          </button>
        ))}
      </div>

      <div className="search-row">
        <input
          className="text-input"
          placeholder="e.g. large language models AND education"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && runSearch()}
        />
        <button className="btn btn-primary" onClick={runSearch} disabled={status === "loading"}>
          {status === "loading" ? "Searching…" : "Search"}
        </button>
      </div>

      {status === "error" && <div className="status-banner error" style={{ marginTop: 16 }}>{errorMsg}</div>}

      {results.length > 0 && (
        <ul className="result-list">
          {results.map((r) => (
            <li key={r.id} className="result-item">
              <input
                type="checkbox"
                checked={selectedIds.includes(r.id)}
                onChange={() => toggleResult(r.id)}
                id={`res-${r.id}`}
              />
              <label htmlFor={`res-${r.id}`}>
                <p className="r-title">{r.title}</p>
                <p className="r-meta">
                  {r.authors} — {r.year}
                </p>
              </label>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
