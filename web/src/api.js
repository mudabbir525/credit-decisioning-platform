// Thin wrappers around the three Python endpoints.

async function parse(res) {
  const body = await res.json().catch(() => ({}));
  if (!res.ok) {
    const msg = (body.errors && body.errors.join("; ")) || body.error || `Request failed (${res.status})`;
    const err = new Error(msg);
    err.errors = body.errors || [msg];
    throw err;
  }
  return body;
}

export const decide = (payload) =>
  fetch("/api/decide", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) }).then(parse);

export const getModel = () => fetch("/api/model").then(parse);
export const getMonitoring = () => fetch("/api/monitoring").then(parse);
