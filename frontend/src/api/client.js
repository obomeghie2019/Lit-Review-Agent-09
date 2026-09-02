// Thin client for the FastAPI backend (src/main.py pipeline). Swap
// BASE_URL for your deployed backend when it's ready — nothing else in the
// app needs to change since every call goes through this module.
const BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

async function request(path, options = {}) {
  const res = await fetch(`${BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const body = await res.text().catch(() => "");
    throw new Error(`Request failed (${res.status}): ${body || res.statusText}`);
  }
  const contentType = res.headers.get("content-type") || "";
  return contentType.includes("application/json") ? res.json() : res.blob();
}

/**
 * Kicks off a review run.
 * payload: {
 *   reviewType: string,       // one of REVIEW_TYPES[].id
 *   sourceMethod: string,     // one of SOURCE_METHODS[].id
 *   sources: string[],        // DOIs / URLs, or uploaded file references
 *   databaseQuery?: string,   // for sourceMethod === "database"
 * }
 * Returns { jobId } so progress can be polled.
 */
export async function startReview(payload) {
  return request("/api/reviews", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function uploadPdfs(files) {
  const form = new FormData();
  files.forEach((f) => form.append("files", f));
  const res = await fetch(`${BASE_URL}/api/uploads`, { method: "POST", body: form });
  if (!res.ok) throw new Error(`Upload failed (${res.status})`);
  return res.json();
}

export async function searchDatabase(database, query) {
  const params = new URLSearchParams({ database, query });
  return request(`/api/database-search?${params.toString()}`);
}

export async function getReviewStatus(jobId) {
  return request(`/api/reviews/${jobId}`);
}

export async function downloadReport(jobId) {
  return request(`/api/reviews/${jobId}/download`);
}
