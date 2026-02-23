import { parseApiResponse, pretty, setText } from "/ui/ui-shared.js";

const askForm = document.getElementById("ask-form");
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
const GRAPH_AUTO_REFRESH_MS = 12000;

const NODE_COLORS = {
  file: "#2b86c8",
  url: "#8f5bc5",
  web_research: "#d17a2e",
  vault: "#2fa587",
  default: "#61759b",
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

  for (let iter = 0; iter < 180; iter += 1) {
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
  if (!graphCanvas) return;
  graphCanvas.innerHTML = "";
  const nodes = Array.isArray(payload.nodes) ? payload.nodes : [];
  const edges = Array.isArray(payload.edges) ? payload.edges : [];
  if (!nodes.length) {
    graphCanvas.innerHTML = "<p class='hint'>目前沒有節點，先匯入內容。</p>";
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
      return `<line x1="${s.x.toFixed(2)}" y1="${s.y.toFixed(2)}" x2="${t.x.toFixed(2)}" y2="${t.y.toFixed(2)}" stroke="rgba(131,178,255,${alpha.toFixed(3)})" stroke-width="${strokeWidth}" />`;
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
      <rect x="0" y="0" width="${width}" height="${height}" fill="rgba(12,18,31,0.65)" />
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

const refreshGraph = async () => {
  try {
    setText(graphState, "載入圖譜中...");
    const params = new URLSearchParams({
      limit: String(Number(graphLimitInput?.value || 40)),
      neighbors: String(Number(graphNeighborsInput?.value || 3)),
      min_score: String(Number(graphMinScoreInput?.value || 0.35)),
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
};

askForm?.addEventListener("submit", async (event) => {
  event.preventDefault();
  const query = askInput?.value.trim();
  const limit = Number(askLimitInput?.value || 5);
  if (!query) return;

  try {
    setText(askState, "思考中...");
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
      `intent=${data.intent || "unknown"} | confidence=${Number(data.confidence || 0).toFixed(3)} | used_web=${Boolean(data.used_web)}`
    );
    setText(askResult, pretty(data));
    await refreshGraph();
  } catch (error) {
    setText(askState, `Error: ${error.message}`);
  }
});

graphForm?.addEventListener("submit", async (event) => {
  event.preventDefault();
  await refreshGraph();
});

refreshGraph();
setInterval(() => {
  if (document.visibilityState !== "visible") return;
  refreshGraph();
}, GRAPH_AUTO_REFRESH_MS);
