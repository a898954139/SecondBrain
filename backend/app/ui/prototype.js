const urlForm = document.getElementById("url-form");
const fileForm = document.getElementById("file-form");
const searchForm = document.getElementById("search-form");
const askForm = document.getElementById("ask-form");

const urlResult = document.getElementById("url-result");
const fileResult = document.getElementById("file-result");
const searchState = document.getElementById("search-state");
const searchResults = document.getElementById("search-results");
const queryInput = document.getElementById("query-input");
const limitInput = document.getElementById("limit-input");
const askInput = document.getElementById("ask-input");
const askLimitInput = document.getElementById("ask-limit-input");
const askState = document.getElementById("ask-state");
const askResult = document.getElementById("ask-result");

const setText = (el, text) => {
  el.textContent = text;
};

const pretty = (obj) => JSON.stringify(obj, null, 2);

const parseApiResponse = async (response) => {
  const contentType = response.headers.get("content-type") || "";
  const isJson = contentType.includes("application/json");
  if (isJson) {
    return response.json();
  }
  const text = await response.text();
  return { detail: text || `HTTP ${response.status}` };
};

const postJson = async (url, payload) => {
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

urlForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const input = document.getElementById("url-input");
  try {
    setText(urlResult, "Ingesting URL...");
    const data = await postJson("/api/v1/notes/from-url", { url: input.value.trim() });
    setText(urlResult, pretty({ ok: true, note: data }));
  } catch (error) {
    setText(urlResult, `Error: ${error.message}`);
  }
});

fileForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const input = document.getElementById("file-input");
  try {
    setText(fileResult, "Ingesting file...");
    const data = await postJson("/api/v1/notes/from-file", {
      file_path: input.value.trim(),
    });
    setText(fileResult, pretty({ ok: true, note: data }));
  } catch (error) {
    setText(fileResult, `Error: ${error.message}`);
  }
});

searchForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const query = queryInput.value.trim();
  const limit = Number(limitInput.value || 10);
  if (!query) return;

  try {
    setText(searchState, "Searching...");
    searchResults.innerHTML = "";

    const params = new URLSearchParams({ q: query, limit: String(limit) });
    const response = await fetch(`/api/v1/search?${params.toString()}`);
    const data = await parseApiResponse(response);
    if (!response.ok) {
      throw new Error(data.detail || `Search failed: HTTP ${response.status}`);
    }

    setText(searchState, `${data.total} result(s)`);
    if (data.items.length === 0) {
      searchResults.innerHTML = "<p class='hint'>No matches found.</p>";
      return;
    }

    const fragment = document.createDocumentFragment();
    for (const item of data.items) {
      const box = document.createElement("article");
      box.className = "result-item";
      box.innerHTML = `
        <h3>${item.title}</h3>
        <p class="meta">score: ${Number(item.score || 0).toFixed(3)} | path: ${item.file_path}</p>
        <p class="snippet">${item.snippet || "No snippet available."}</p>
      `;
      fragment.appendChild(box);
    }
    searchResults.appendChild(fragment);
  } catch (error) {
    setText(searchState, `Error: ${error.message}`);
  }
});

document.querySelectorAll(".chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    queryInput.value = chip.dataset.query || "";
    queryInput.focus();
  });
});

askForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const query = askInput.value.trim();
  const limit = Number(askLimitInput.value || 5);
  if (!query) return;

  try {
    setText(askState, "Thinking...");
    const response = await fetch("/api/v1/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        query,
        limit,
        auto_learn: true,
      }),
    });
    const data = await parseApiResponse(response);
    if (!response.ok) {
      throw new Error(data.detail || `Ask failed: HTTP ${response.status}`);
    }
    setText(
      askState,
      `intent=${data.intent || "unknown"} | confidence=${Number(data.confidence || 0).toFixed(3)} | used_web=${Boolean(data.used_web)} | retries=${Number(data.retry_count || 0)} | route_llm=${Boolean(data.route_used_llm)} | judge_llm=${Number(data.judge_used_llm_count || 0)} | synth_llm=${Boolean(data.synthesis_used_llm)}`
    );
    setText(askResult, pretty(data));
  } catch (error) {
    setText(askState, `Error: ${error.message}`);
  }
});
