const API_BASE = "/api/v1";
const TOKEN_KEY = "flashcards_access_token";
const USER_KEY = "flashcards_username";

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function setAuth(token, username) {
  localStorage.setItem(TOKEN_KEY, token);
  localStorage.setItem(USER_KEY, username);
}

export function clearAuth() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
}

export function getCurrentUsername() {
  return localStorage.getItem(USER_KEY) || "unknown";
}

export function generateIdempotencyKey() {
  if (window.crypto && crypto.randomUUID) {
    return crypto.randomUUID();
  }
  return `idem-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

function logDebug(entry) {
  console.log("[API DEBUG]", entry);
  const el = document.getElementById("debug-output");
  if (el) {
    el.textContent = JSON.stringify(entry, null, 2);
  }
}

export async function apiRequest(path, { method = "GET", body = null, headers = {}, auth = true } = {}) {
  const finalHeaders = { ...headers };

  if (body !== null) {
    finalHeaders["Content-Type"] = "application/json";
  }

  if (auth) {
    const token = getToken();
    if (token) {
      finalHeaders["Authorization"] = `Bearer ${token}`;
    }
  }

  const url = `${API_BASE}${path}`;
  const startedAt = performance.now();

  const res = await fetch(url, {
    method,
    headers: finalHeaders,
    body: body !== null ? JSON.stringify(body) : null,
  });

  const durationMs = Math.round(performance.now() - startedAt);
  const rawText = await res.text();
  let data = null;
  try {
    data = rawText ? JSON.parse(rawText) : null;
  } catch {
    data = rawText;
  }

  logDebug({
    request: `${method} ${url}`,
    status: res.status,
    duration_ms: durationMs,
    headers_sent: {
      ...(finalHeaders["Idempotency-Key"] ? { "Idempotency-Key": finalHeaders["Idempotency-Key"] } : {}),
      has_auth: Boolean(finalHeaders["Authorization"]),
    },
    response: data,
  });

  if (!res.ok) {
    const detail = data && data.detail ? JSON.stringify(data.detail) : `HTTP ${res.status}`;
    const err = new Error(detail);
    err.status = res.status;
    err.data = data;
    throw err;
  }

  return data;
}