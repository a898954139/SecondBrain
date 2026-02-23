import { parseApiResponse, pretty } from "/ui/ui-shared.js";

const limitInput = document.getElementById("limit-input");
const neighborsInput = document.getElementById("neighbors-input");
const scoreInput = document.getElementById("score-input");
const seedInput = document.getElementById("seed-input");
const refreshBtn = document.getElementById("refresh-btn");
const state = document.getElementById("state");
const detail = document.getElementById("detail");
const canvas = document.getElementById("vault-canvas");
const ctx = canvas.getContext("2d");

const COLORS = {
  file: "#2bdc9f",
  url: "#3de0ff",
  web_research: "#f4e04d",
  vault: "#56d7a4",
  default: "#aab4c6",
};

const pickColor = (type) => COLORS[type] || COLORS.default;

const computeLayout = (nodes, edges, width, height) => {
  const nodeMap = new Map();
  for (const node of nodes) {
    nodeMap.set(node.id, {
      ...node,
      x: 40 + Math.random() * Math.max(1, width - 80),
      y: 40 + Math.random() * Math.max(1, height - 80),
      vx: 0,
      vy: 0,
      r: 1.6,
    });
  }

  const nodeList = Array.from(nodeMap.values());
  const repulsion = 1300;
  const spring = 0.004;
  const damping = 0.9;
  const idealLength = Math.max(24, Math.min(width, height) * 0.04);
  const iterations = 130;

  for (let iter = 0; iter < iterations; iter += 1) {
    for (let i = 0; i < nodeList.length; i += 1) {
      const a = nodeList[i];
      for (let j = i + 1; j < nodeList.length; j += 1) {
        const b = nodeList[j];
        let dx = a.x - b.x;
        let dy = a.y - b.y;
        let dist2 = dx * dx + dy * dy;
        if (dist2 < 2) dist2 = 2;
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
      const force = (dist - idealLength) * spring * (0.6 + edge.weight);
      source.vx += dx * force;
      source.vy += dy * force;
      target.vx -= dx * force;
      target.vy -= dy * force;
    }

    for (const node of nodeList) {
      node.vx *= damping;
      node.vy *= damping;
      node.x = Math.min(width - 12, Math.max(12, node.x + node.vx));
      node.y = Math.min(height - 12, Math.max(12, node.y + node.vy));
    }
  }

  return nodeList;
};

let renderedNodes = [];
let renderedEdges = [];

const draw = () => {
  const width = canvas.width;
  const height = canvas.height;
  ctx.clearRect(0, 0, width, height);

  ctx.strokeStyle = "rgba(166,178,198,0.18)";
  for (const edge of renderedEdges) {
    const s = renderedNodes.find((n) => n.id === edge.source);
    const t = renderedNodes.find((n) => n.id === edge.target);
    if (!s || !t) continue;
    ctx.lineWidth = Math.max(0.3, Math.min(1.3, edge.weight * 1.2));
    ctx.beginPath();
    ctx.moveTo(s.x, s.y);
    ctx.lineTo(t.x, t.y);
    ctx.stroke();
  }

  for (const node of renderedNodes) {
    ctx.fillStyle = pickColor(node.source_type);
    ctx.beginPath();
    ctx.arc(node.x, node.y, node.r, 0, Math.PI * 2);
    ctx.fill();
  }
};

const loadGraph = async () => {
  state.textContent = "載入中...";
  const params = new URLSearchParams({
    limit: String(Number(limitInput.value || 600)),
    neighbors: String(Number(neighborsInput.value || 2)),
    min_score: String(Number(scoreInput.value || 0.25)),
    semantic_seed_limit: String(Number(seedInput.value || 80)),
  });

  try {
    const response = await fetch(`/api/v1/graph?${params.toString()}`);
    const data = await parseApiResponse(response);
    if (!response.ok) throw new Error(data.detail || `Graph failed: HTTP ${response.status}`);

    renderedEdges = Array.isArray(data.edges) ? data.edges : [];
    const rawNodes = Array.isArray(data.nodes) ? data.nodes : [];
    renderedNodes = computeLayout(rawNodes, renderedEdges, canvas.width, canvas.height);
    draw();
    state.textContent = `nodes=${data.total_nodes}, edges=${data.total_edges}`;
  } catch (error) {
    state.textContent = `Error: ${error.message}`;
  }
};

canvas.addEventListener("click", (event) => {
  const rect = canvas.getBoundingClientRect();
  const scaleX = canvas.width / rect.width;
  const scaleY = canvas.height / rect.height;
  const x = (event.clientX - rect.left) * scaleX;
  const y = (event.clientY - rect.top) * scaleY;

  let hit = null;
  let best = Infinity;
  for (const node of renderedNodes) {
    const d2 = (node.x - x) ** 2 + (node.y - y) ** 2;
    if (d2 < 60 && d2 < best) {
      best = d2;
      hit = node;
    }
  }

  if (!hit) return;
  const linked = renderedEdges.filter((e) => e.source === hit.id || e.target === hit.id).length;
  detail.textContent = pretty({
    id: hit.id,
    title: hit.title,
    source_type: hit.source_type,
    file_path: hit.file_path,
    linked_edges: linked,
  });
});

refreshBtn.addEventListener("click", loadGraph);
loadGraph();
