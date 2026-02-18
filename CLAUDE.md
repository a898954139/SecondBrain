# Second Brain - Claude Code Configuration

## Policy Source

Repository policy and enforcement rules are defined in `AGENTS.md`.
Use this file for project architecture/context, not as the policy source of truth.
Workflow routing details are in `docs/workflows/ecc-codex-workflow.md`.
Git execution details are in `docs/workflows/git-workflow.md`.
Compatibility precheck is enforced by `scripts/check-compat.sh`.

## Current Implementation Context (2026-02-18)

This repository currently includes an implemented LTM v1 baseline:

- Multi-stage ingestion (file/url input -> normalize -> chunk -> embed -> index)
- Chunked storage (`note_chunks`) and embedding storage (`note_chunk_embeddings`)
- FTS5 lexical index (`note_chunks_fts`) with insert/update/delete sync triggers
- Hybrid search (`/api/v1/search`) combining FTS and embedding similarity
- Incremental indexing using `notes.content_hash` (skip unchanged reindex)

Current limitations (planned for v2):

- No cross-encoder reranker yet
- sqlite-vec table creation is optional/fallback; primary semantic scoring currently uses stored JSON vectors
- URL extraction currently uses basic HTML cleanup fallback, not full readability pipeline yet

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
