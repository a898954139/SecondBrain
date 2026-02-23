"""Tests for vault API endpoints."""

from pathlib import Path

import pytest

from app.config import settings


@pytest.mark.asyncio
async def test_vault_file_write_read_and_list(async_client, tmp_path: Path):
    original_vault = settings.vault_path
    settings.vault_path = tmp_path / "vault"
    try:
        write_resp = await async_client.post(
            "/api/v1/vault/file",
            json={"path": "notes/hello.md", "content": "# Hello\n\nVault v1"},
        )
        assert write_resp.status_code == 201, write_resp.text
        write_body = write_resp.json()
        assert write_body["path"] == "notes/hello.md"

        read_resp = await async_client.get(
            "/api/v1/vault/file",
            params={"path": "notes/hello.md"},
        )
        assert read_resp.status_code == 200, read_resp.text
        read_body = read_resp.json()
        assert "Vault v1" in read_body["content"]

        list_resp = await async_client.get(
            "/api/v1/vault/files",
            params={"prefix": "notes", "limit": 20},
        )
        assert list_resp.status_code == 200, list_resp.text
        list_body = list_resp.json()
        assert list_body["total"] >= 1
        assert any(item["path"] == "notes/hello.md" for item in list_body["items"])
    finally:
        settings.vault_path = original_vault


@pytest.mark.asyncio
async def test_vault_path_traversal_blocked(async_client):
    resp = await async_client.post(
        "/api/v1/vault/file",
        json={"path": "../secrets.md", "content": "nope"},
    )
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_vault_reindex(async_client, tmp_path: Path):
    original_vault = settings.vault_path
    settings.vault_path = tmp_path / "vault"
    try:
        target = settings.get_vault_path() / "notes" / "fts5.md"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("# FTS5\n\nCREATE VIRTUAL TABLE test USING fts5(content);", encoding="utf-8")

        reindex_resp = await async_client.post(
            "/api/v1/vault/reindex",
            json={"paths": ["notes/fts5.md"]},
        )
        assert reindex_resp.status_code == 200, reindex_resp.text
        body = reindex_resp.json()
        assert body["processed"] == 1
        assert body["items"][0]["status"] == "indexed"

        search_resp = await async_client.get(
            "/api/v1/search",
            params={"q": "CREATE VIRTUAL TABLE fts5", "limit": 5},
        )
        assert search_resp.status_code == 200, search_resp.text
        search_body = search_resp.json()
        assert search_body["total"] >= 1
    finally:
        settings.vault_path = original_vault
