const API_BASE = import.meta.env.VITE_API_URL || "/api";

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    const detail = data.detail;
    const message = Array.isArray(detail)
      ? detail.map((item) => item.msg).join(", ")
      : detail || "Request failed";
    throw new Error(message);
  }

  return data;
}

export function parseTask(input, tone = "formal") {
  return request("/task", {
    method: "POST",
    body: JSON.stringify({ input, tone }),
  });
}

export function sendEmail({ to, subject, body }) {
  return request("/send-email", {
    method: "POST",
    body: JSON.stringify({ to, subject, body }),
  });
}
