"""Tests for graph API endpoint."""

from pathlib import Path

import pytest


@pytest.mark.asyncio
async def test_graph_endpoint_returns_nodes_and_edges(async_client, tmp_path: Path):
    file_a = tmp_path / "fts5-basics.md"
    file_b = tmp_path / "fts5-tutorial.md"

    file_a.write_text(
        "# FTS5 Basics\n\nFTS5 is SQLite full text search.",
        encoding="utf-8",
    )
    file_b.write_text(
        "# FTS5 Tutorial\n\nYou can create virtual tables using fts5.",
        encoding="utf-8",
    )

    ingest_a = await async_client.post("/api/v1/notes/from-file", json={"file_path": str(file_a)})
    ingest_b = await async_client.post("/api/v1/notes/from-file", json={"file_path": str(file_b)})
    assert ingest_a.status_code == 201, ingest_a.text
    assert ingest_b.status_code == 201, ingest_b.text

    graph_resp = await async_client.get(
        "/api/v1/graph",
        params={"limit": 20, "neighbors": 3, "min_score": 0.0},
    )
    assert graph_resp.status_code == 200, graph_resp.text

    body = graph_resp.json()
    assert body["total_nodes"] >= 2
    assert len(body["nodes"]) >= 2
    assert body["total_edges"] >= 1
