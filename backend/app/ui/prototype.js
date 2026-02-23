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
const graphForm = document.getElementById("graph-form");
const graphLimitInput = document.getElementById("graph-limit-input");
const graphNeighborsInput = document.getElementById("graph-neighbors-input");
const graphMinScoreInput = document.getElementById("graph-min-score-input");
const graphState = document.getElementById("graph-state");
const graphCanvas = document.getElementById("graph-canvas");
const graphDetail = document.getElementById("graph-detail");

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

const NODE_COLORS = {
  file: "#2f7f73",
  url: "#6f5e76",
  web_research: "#a8502f",
  vault: "#32688e",
  default: "#4a5d4f",
};

const escapeHtml = (value) =>
  String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");

const computeLayout = (nodes, edges, width, height) => {
  const nodeMap = new Map();
  for (const node of nodes) {
    nodeMap.set(node.id, {
      ...node,
      x: 40 + Math.random() * Math.max(1, width - 80),
      y: 40 + Math.random() * Math.max(1, height - 80),
      vx: 0,
      vy: 0,
    });
  }

  const nodeList = Array.from(nodeMap.values());
  const repulsion = 2200;
  const spring = 0.008;
  const damping = 0.85;
  const idealLength = Math.max(100, Math.min(width, height) * 0.24);
  const iterations = 180;

  for (let iter = 0; iter < iterations; iter += 1) {
    for (let i = 0; i < nodeList.length; i += 1) {
      const a = nodeList[i];
      for (let j = i + 1; j < nodeList.length; j += 1) {
        const b = nodeList[j];
        let dx = a.x - b.x;
        let dy = a.y - b.y;
        let dist2 = dx * dx + dy * dy;
        if (dist2 < 4) dist2 = 4;
        const force = repulsion / dist2;
        const dist = Math.sqrt(dist2);
        dx /= dist;
        dy /= dist;
        a.vx += dx * force;
        a.vy += dy * force;
        b.vx -= dx * force;
        b.vy -= dy * force;
      }
    }

    for (const edge of edges) {
      const source = nodeMap.get(edge.source);
      const target = nodeMap.get(edge.target);
      if (!source || !target) continue;
      let dx = target.x - source.x;
      let dy = target.y - source.y;
      let dist = Math.sqrt(dx * dx + dy * dy);
      if (dist < 1) dist = 1;
      dx /= dist;
      dy /= dist;
      const strength = spring * (0.65 + edge.weight);
      const force = (dist - idealLength) * strength;
      source.vx += dx * force;
      source.vy += dy * force;
      target.vx -= dx * force;
      target.vy -= dy * force;
    }

    for (const node of nodeList) {
      node.vx *= damping;
      node.vy *= damping;
      node.x = Math.min(width - 20, Math.max(20, node.x + node.vx));
      node.y = Math.min(height - 20, Math.max(20, node.y + node.vy));
    }
  }

  return nodeList;
};

const drawGraph = (payload) => {
  graphCanvas.innerHTML = "";
  const nodes = Array.isArray(payload.nodes) ? payload.nodes : [];
  const edges = Array.isArray(payload.edges) ? payload.edges : [];
  if (nodes.length === 0) {
    graphCanvas.innerHTML = "<p class='hint'>No nodes yet. Ingest content first.</p>";
    return;
  }

  const width = Math.max(640, graphCanvas.clientWidth || 640);
  const height = 460;
  const laidOutNodes = computeLayout(nodes, edges, width, height);
  const nodesById = new Map(laidOutNodes.map((n) => [n.id, n]));

  const lines = edges
    .map((edge) => {
      const s = nodesById.get(edge.source);
      const t = nodesById.get(edge.target);
      if (!s || !t) return "";
      const alpha = Math.max(0.15, Math.min(0.8, edge.weight));
      const strokeWidth = (1 + edge.weight * 2.4).toFixed(2);
      return `<line x1="${s.x.toFixed(2)}" y1="${s.y.toFixed(2)}" x2="${t.x.toFixed(2)}" y2="${t.y.toFixed(2)}" stroke="rgba(49,64,52,${alpha.toFixed(3)})" stroke-width="${strokeWidth}" />`;
    })
    .join("");

  const nodeGroups = laidOutNodes
    .map((node) => {
      const color = NODE_COLORS[node.source_type] || NODE_COLORS.default;
      const shortTitle = node.title.length > 18 ? `${node.title.slice(0, 18)}…` : node.title;
      return `
        <g class="graph-node" data-node-id="${node.id}">
          <circle cx="${node.x.toFixed(2)}" cy="${node.y.toFixed(2)}" r="10" fill="${color}" />
          <text x="${(node.x + 13).toFixed(2)}" y="${(node.y + 4).toFixed(2)}">${escapeHtml(shortTitle)}</text>
        </g>
      `;
    })
    .join("");

  graphCanvas.innerHTML = `
    <svg class="graph-svg" viewBox="0 0 ${width} ${height}" xmlns="http://www.w3.org/2000/svg">
      <rect x="0" y="0" width="${width}" height="${height}" fill="rgba(246,242,232,0.5)" />
      ${lines}
      ${nodeGroups}
    </svg>
  `;

  graphCanvas.querySelectorAll(".graph-node").forEach((el) => {
    el.addEventListener("click", () => {
      const nodeId = Number(el.getAttribute("data-node-id"));
      const node = laidOutNodes.find((x) => x.id === nodeId);
      if (!node) return;
      const linked = edges
        .filter((e) => e.source === nodeId || e.target === nodeId)
        .map((e) => ({
          with: e.source === nodeId ? e.target : e.source,
          weight: e.weight,
          relation: e.relation,
        }))
        .sort((a, b) => b.weight - a.weight);
      setText(
        graphDetail,
        pretty({
          id: node.id,
          title: node.title,
          file_path: node.file_path,
          source_type: node.source_type,
          linked_to: linked,
        })
      );
    });
  });
};

graphForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const limit = Number(graphLimitInput.value || 40);
  const neighbors = Number(graphNeighborsInput.value || 3);
  const minScore = Number(graphMinScoreInput.value || 0.35);

  try {
    setText(graphState, "Building graph...");
    const params = new URLSearchParams({
      limit: String(limit),
      neighbors: String(neighbors),
      min_score: String(minScore),
    });
    const response = await fetch(`/api/v1/graph?${params.toString()}`);
    const data = await parseApiResponse(response);
    if (!response.ok) {
      throw new Error(data.detail || `Graph failed: HTTP ${response.status}`);
    }
    setText(graphState, `${data.total_nodes} node(s), ${data.total_edges} edge(s)`);
    drawGraph(data);
  } catch (error) {
    setText(graphState, `Error: ${error.message}`);
  }
});
