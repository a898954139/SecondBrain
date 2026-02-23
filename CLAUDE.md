# Second Brain - Claude Code Configuration

## Policy Source

Repository policy and enforcement rules are defined in `AGENTS.md`.
Use this file for project architecture/context, not as the policy source of truth.
Workflow routing details are in `docs/workflows/ecc-codex-workflow.md`.
Git execution details are in `docs/workflows/git-workflow.md`.
Compatibility precheck is enforced by `scripts/check-compat.sh`.

## Current Implementation Context (2026-02-23)

This repository currently includes an implemented LTM v1 baseline:

- Multi-stage ingestion (file/url input -> normalize -> chunk -> embed -> index)
- Chunked storage (`note_chunks`) and embedding storage (`note_chunk_embeddings`)
- FTS5 lexical index (`note_chunks_fts`) with insert/update/delete sync triggers
- Hybrid search (`/api/v1/search`) combining FTS and embedding similarity
- Incremental indexing using `notes.content_hash` (skip unchanged reindex)
- Ask+Learn orchestration (`/api/v1/ask`) with LLM-first route/judge/synthesis telemetry
- Vault API v1 for direct vault visibility and sync:
  - `GET /api/v1/vault/files`
  - `GET /api/v1/vault/file?path=...`
  - `POST /api/v1/vault/file`
  - `POST /api/v1/vault/reindex`

Current limitations (planned for v2):

- No cross-encoder reranker yet
- sqlite-vec table creation is optional/fallback; primary semantic scoring currently uses stored JSON vectors
- URL extraction currently uses basic HTML cleanup fallback, not full readability pipeline yet

## V1 API Test Quickstart

Run standard repo gates:

```bash
cd /Users/anthony/Desktop/dev/SecondBrain
make verify-compat
make verify-e2e
make verify-fast
make verify
```

Run only vault API tests:

```bash
cd /Users/anthony/Desktop/dev/SecondBrain/backend
./.venv/bin/python -m pytest -q tests/test_vault_api.py
```

Manual API smoke:

```bash
cd /Users/anthony/Desktop/dev/SecondBrain/backend
./.venv/bin/python -m uvicorn app.main:app --reload
```

Then:

```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/vault/file \
  -H "Content-Type: application/json" \
  -d '{"path":"notes/fts5.md","content":"# FTS5\n\nCREATE VIRTUAL TABLE t USING fts5(content);"}'

curl -s "http://127.0.0.1:8000/api/v1/vault/file?path=notes/fts5.md"
curl -s "http://127.0.0.1:8000/api/v1/vault/files?prefix=notes&limit=20"
curl -s -X POST http://127.0.0.1:8000/api/v1/vault/reindex \
  -H "Content-Type: application/json" \
  -d '{"paths":["notes/fts5.md"]}'
curl -s "http://127.0.0.1:8000/api/v1/search?q=fts5&limit=5"
```

## Environment Compatibility Rules

To avoid "Import could not be resolved" and runtime mismatch issues:

1. Use interpreter: `backend/.venv/bin/python`
2. Run compatibility check: `make verify-compat`
3. Run quick/full checks: `make verify-fast`, `make verify`
4. Repo includes `pyrightconfig.json` to point language server to `backend/.venv`

If editor still reports unresolved import:

1. Re-select Python interpreter to `backend/.venv/bin/python`
2. Reload language server/editor window
3. Re-run `make verify-compat`

## Manual Verification (Before Delivery)

Use this checklist manually on your machine:

```bash
cd /Users/anthony/Desktop/dev/SecondBrain
make verify-compat
make verify-fast
make verify
```

Functional smoke tests:

```bash
cd /Users/anthony/Desktop/dev/SecondBrain/backend
./.venv/bin/python -m uvicorn app.main:app --reload
```

Then in another terminal:

```bash
curl -s http://127.0.0.1:8000/health
curl -s -X POST http://127.0.0.1:8000/api/v1/notes/from-file \
  -H "Content-Type: application/json" \
  -d '{"file_path":"<absolute-path-to-a-local-md-file>"}'
curl -s "http://127.0.0.1:8000/api/v1/search?q=your+query"
```

## Project Overview

Second Brain is a personal knowledge management system that integrates with Obsidian. It provides:
- CLI tool for adding content (URLs, files)
- Automatic content extraction and summarization via Ollama
- Smart categorization and tagging
- Note linking based on AI-analyzed similarity
- System tray app with Web UI

## Technology Stack

| Layer | Technology |
|-------|------------|
| Backend | Python + FastAPI |
| Frontend | React + Vite + TypeScript |
| Database | SQLite (metadata) |
| Storage | Obsidian Vault (Markdown files) |
| AI | Local Ollama |
| CLI | Python (Click/Typer) |
| Tray | Python (pystray) |

## Project Structure

```
second-brain/
├── backend/                    # Python FastAPI 後端
│   ├── app/
│   │   ├── main.py            # FastAPI 入口
│   │   ├── config.py          # 配置管理
│   │   ├── models/            # SQLAlchemy 模型
│   │   ├── services/          # 核心服務
│   │   ├── api/               # API 路由
│   │   └── utils/             # 工具函數
│   ├── requirements.txt
│   └── pyproject.toml
│
├── frontend/                   # React + Vite 前端
│   ├── src/
│   │   ├── components/        # React 組件
│   │   ├── hooks/             # 自定義 hooks
│   │   ├── pages/             # 頁面組件
│   │   ├── services/          # API 調用
│   │   ├── stores/            # Zustand 狀態管理
│   │   └── main.tsx
│   ├── package.json
│   └── vite.config.ts
│
├── cli/                        # CLI 工具
│   ├── brain/
│   │   ├── commands.py        # 命令定義
│   │   └── cli.py             # CLI 入口
│   └── pyproject.toml
│
├── tray/                       # 系統托盤服務
│   ├── src/
│   │   └── main.py            # 托盤應用入口
│   └── pyproject.toml
│
└── docs/
    └── plans/                  # 設計文檔
```

## Core Services

### Backend Services (`backend/app/services/`)

| Module | Responsibility |
|--------|----------------|
| `extractor.py` | Content extraction from URL/PDF/MD/DOCX |
| `ollama.py` | AI integration (summarize, categorize, find similar) |
| `categorizer.py` | Determine folders and generate tags |
| `linker.py` | Find related notes and update backlinks |
| `watcher.py` | Folder monitoring for new files |

### URL Fetching Strategy

1. Send request with `Accept: text/markdown` header
2. If response is Markdown → use directly
3. If response is HTML → use readability-lxml to extract → convert to Markdown

## API Endpoints

Base URL: `http://localhost:8000/api/v1`

### Key Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | /notes | List all notes (paginated, filterable) |
| POST | /notes/from-url | Create note from URL |
| POST | /notes/from-file | Create note from file |
| GET | /search | Full-text search |
| GET | /tags | List all tags |
| GET/PUT | /config | System configuration |
| GET | /ollama/models | List available models |
| POST | /watcher/start | Start folder monitoring |

## CLI Commands

```bash
brain init                    # First-time initialization
brain add <url>               # Add from URL
brain add <file_path>         # Add from file
brain search <query>          # Full-text search
brain search --tag <tag>      # Search by tag
brain list                    # List recent notes
brain config list             # List all config
brain config set <key> <value># Set config
brain serve                   # Start backend API
brain tray                    # Start system tray
```

## Database Schema

### SQLite Tables

- **notes**: id, title, file_path, source_type, source_url, summary, created_at, updated_at
- **tags**: id, name, category, created_at
- **note_tags**: note_id, tag_id (junction table)
- **note_links**: source_note_id, target_note_id, link_type, similarity_score
- **system_config**: key, value, updated_at

## Markdown File Structure

Each note includes YAML front matter:

```markdown
---
id: 123
title: Note Title
created: 2026-02-15T10:30:00
updated: 2026-02-15T10:30:00
source:
  type: url
  url: https://example.com/article
tags:
  - tag1
  - tag2
related:
  - 45
  - 67
---

# Note Title

## Summary
[AI-generated summary with main points, keywords, conclusions]

[Original content...]

## Related Notes
- [[45|Related Note Title]]
```

## Vault Directory Structure

```
vault/
├── inbox/              # Unprocessed/uncategorized
├── programming/         # By topic
├── research/            # Research materials
├── learning/            # Learning notes
├── reading/             # Reading summaries
├── templates/           # Templates
└── moc/                 # Map of Content index pages
```

## Frontend Stack

- React 18 + Vite + TypeScript
- State Management: Zustand
- Data Fetching: TanStack Query
- UI: Tailwind CSS + shadcn/ui
- Markdown: react-markdown + remark-gfm

## Development Guidelines

### Python Backend
- Use FastAPI dependency injection for database sessions
- Follow service layer pattern for business logic
- Use SQLAlchemy ORM for database operations
- Implement proper error handling with HTTPException

### React Frontend
- Follow Vercel React best practices
- Use server components pattern where applicable
- Keep components small and focused
- Use TanStack Query for data fetching
- Zustand for global state

### General
- Keep solutions simple and focused
- Avoid over-engineering
- Don't add features beyond what's requested
- No unnecessary comments or type annotations

## Running the Project

```bash
# Start backend
cd backend && python -m uvicorn app.main:app --reload

# Start frontend
cd frontend && npm run dev

# Start CLI
brain serve

# Start tray app
brain tray
```

---

## claude-mem 分析：LTM 實作方式與 SecondBrain 適配性討論

> 分析日期：2026-02-22
> 參考來源：https://github.com/thedotmack/claude-mem

### claude-mem 是什麼？

claude-mem 是一個讓 **Claude Code 自身**擁有跨 session 記憶的系統 —— 不是幫用戶管理知識庫，而是讓 AI agent 記得它自己在過去的工作 session 裡做了什麼事。

### claude-mem 的 LTM 架構

```
Claude Code session
  │
  ├── PostToolUse hook ──► 平行 SDK Agent（第二個 AI）
  │                              │
  │                    結構化 XML observation：
  │                    {type, title, subtitle,
  │                     facts[], narrative,
  │                     concepts[], files_modified[]}
  │                              │
  │                    SQLite + Chroma DB
  │
  └── SessionStart hook ──► 注入相關的過去 observations
                             進新 session 的 context window
```

**五個核心機制：**

1. **Hook 自動捕捉**
   - `PostToolUse`：每次工具呼叫 → 觸發 SDK agent 提取語意 observation
   - `Stop/SessionEnd`：AI 壓縮整個 session → `{request, investigated, learned, completed, next_steps}`
   - `SessionStart`：將相關過去 context 注入新 session

2. **AI 驅動壓縮（SDK agent）**
   - 平行運行的 AI agent 監看所有工具使用
   - 產出結構化 XML（非原始 log）：`{type, title, subtitle, facts[], narrative, concepts[], files_modified[]}`

3. **SQLite + Chroma 混合儲存**
   - SQLite：sessions, observations, session_summaries, memories，含 FTS5 索引
   - Chroma：向量嵌入用於語意搜尋
   - FTS5 trigger 在 insert/update/delete 時自動同步（與 SecondBrain 相同！）

4. **三層漸進式檢索（節省約 10x token）**
   ```
   Layer 1: search()             → 50–100 tokens/筆（精簡索引）
   Layer 2: timeline(anchor=ID)  → 圍繞某筆結果的時序上下文
   Layer 3: get_observations([]) → 500–1000 tokens/筆（只取篩選後的全文）
   ```
   先過濾再取全文，大幅降低 context 消耗。

5. **背景 Worker 服務（port 37777）**
   - 所有處理皆非同步，不阻塞主流程
   - 提供 Web UI 瀏覽記憶內容

### SecondBrain 目前的 LTM 實作

| 層次 | 我們現有的實作 |
|------|--------------|
| 儲存 | SQLite (SQLAlchemy)：notes, note_chunks, note_chunk_embeddings |
| 嵌入 | JSON 序列化向量，直接存在 SQLite（embedded，無外部相依） |
| 詞彙搜尋 | FTS5 on note_chunks，含 insert/update/delete trigger |
| 混合搜尋 | 45% BM25 + 55% cosine → `search.py:HybridSearchService` |
| RAG 管線 | `answering.py`：query routing → local search → web fallback → synthesis |
| Self-RAG | 信心不足時 rewrite query，最多重試 2 次 |
| 自動學習 | `create_from_web_research()` 將 web fallback 結果持久化為新筆記 |
| 增量索引 | SHA256 content hash 跳過未修改筆記的重新索引 |

### 適配性比較

**根本目的不同：**

| 維度 | claude-mem | SecondBrain |
|------|-----------|-------------|
| **LTM 服務對象** | Claude AI 自身 | 使用者 |
| **資料來源** | 自動捕捉（Claude 的工具呼叫） | 主動輸入（用戶新增的檔案/URL） |
| **消費者** | 未來 session 的 Claude Code | 使用者透過 UI / CLI / API |
| **觸發方式** | Hook 驅動（全自動） | API 驅動（主動使用） |
| **向量 DB** | Chroma（外部服務） | SQLite JSON 向量（內嵌） |
| **壓縮** | AI 語意壓縮 per session | 原始 chunk 儲存 |
| **檢索模式** | 三層漸進式（token budget 感知） | 單次混合搜尋 |

**已對齊之處 ✅**

1. SQLite + FTS5 + trigger 自動同步 — 完全相同的架構
2. 混合搜尋（詞彙 + 語意）— 兩者皆結合 BM25 + cosine
3. 從外部來源自動學習 — `create_from_web_research()` 正是這個模式
4. Query routing + 自我評估重試 — SecondBrain 的 `QueryRouterService` + `judge_retrieval()` 甚至比 claude-mem 更完整
5. 增量重新索引 — 兩者皆使用 content hash

**設計理念上的差異（非缺陷）❌**

1. **全自動捕捉**：claude-mem 自動記錄 Claude 所做的一切；SecondBrain 是主動策展的個人知識庫，不需要也不應該自動記錄所有工具呼叫。
2. **Session 粒度**：claude-mem 以 AI session 為單位；SecondBrain 以文件為單位。
3. **Chroma 外部 DB**：對個人知識庫規模是不必要的複雜度。

### 可考慮採用的模式（未來優化方向）

| 模式 | 效益 |
|------|------|
| **三層檢索 API** | 若將 SecondBrain 暴露為 MCP tool，可拆分為 `/search/index` → `/search/context` → `/search/full`，讓 token budget 感知的 caller 受益 |
| **結構化 chunk metadata** | 在 NoteChunk 加入 `facts[]`、`concepts[]` 欄位，比純 `content` + `section` 更豐富 |
| **背景 Worker** | 將嵌入/切塊移出 FastAPI request path，大型文件的 ingestion 不再阻塞 API 回應 |

### 結論

**SecondBrain 和 claude-mem 解決不同的問題，兩者互補而非競爭。**

- claude-mem 讓 Claude AI 記得它過去的工作 session
- SecondBrain 讓使用者擁有永久可查詢的個人知識庫

SecondBrain 已獨立實現了與 claude-mem 相同的核心 LTM 模式（SQLite + FTS5 + 混合搜尋 + web 自動學習）。主要差距在於：

1. **三層漸進式檢索**（若暴露為 MCP tool 時才有意義）
2. **更豐富的 chunk 結構化 metadata**（`facts[]`, `concepts[]`, `narrative`）

目前架構無需為了「符合」claude-mem 而做任何修改，因為兩者服務對象根本不同。
