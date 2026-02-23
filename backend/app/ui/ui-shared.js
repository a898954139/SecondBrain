export const setText = (el, text) => {
  if (!el) return;
  el.textContent = text;
};

export const pretty = (obj) => JSON.stringify(obj, null, 2);

export const parseApiResponse = async (response) => {
  const contentType = response.headers.get("content-type") || "";
  const isJson = contentType.includes("application/json");
  if (isJson) return response.json();
  const text = await response.text();
  return { detail: text || `HTTP ${response.status}` };
};

export const postJson = async (url, payload) => {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await parseApiResponse(response);
  if (!response.ok) {
    throw new Error(data.detail || `Request failed: HTTP ${response.status}`);
  }
  return data;
};
