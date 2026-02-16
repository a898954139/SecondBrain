# Second Brain - Design Document

**Date**: 2026-02-15
**Status**: Approved - Ready for Implementation

---

## Requirements Summary

| 項目 | 決策 |
|------|------|
| 輸入方式 | CLI + 資料夾監控 + 快捷鍵觸發 |
| Vault | 系統建立全新 Vault |
| 分類 | 標籤 + 資料夾雙重組織 |
| 連結 | AI 分析主題相似度 |
| 摘要 | 結構化摘要（觀點、關鍵詞、結論） |
| URL 處理 | `Accept: text/markdown` header 優先 + HTML Fallback |
| 檔案限制 | 設上限，超過警告用戶 |
| 背景 UI | 系統托盤 + Web UI |
| CLI 功能 | add, search, list, config |
| 存儲位置 | 首次運行引導自定義 |
| AI 模型 | 可配置，支援不同任務用不同模型 |

---

## Technology Stack

| Layer | Technology |
|-------|------------|
| Backend | Python + FastAPI |
| Frontend | React + Vite |
| Database | SQLite (metadata) |
| Storage | Obsidian Vault (Markdown files) |
| AI | Local Ollama |
| CLI | Python (Click/Typer) |
| Tray | Python (pystray) |

---

## System Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Second Brain System                   │
├─────────────────────────────────────────────────────────┤
│  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────────┐  │
│  │   CLI   │  │ Folder  │  │ Hotkey  │  │   Web UI    │  │
│  │  Tool   │  │ Watcher │  │ Service │  │  (React)    │  │
│  └────┬────┘  └────┬────┘  └────┬────┘  └──────┬──────┘  │
│       │            │            │              │         │
│       └────────────┴─────┬──────┴──────────────┘         │
│                          ▼                              │
│  ┌────────────────────────────────────────────────────┐ │
│  │              Python Core Service (FastAPI)          │ │
│  │  • Content Extraction (URL/PDF/MD/DOCX)            │ │
│  │  • Ollama Integration (Summary/Categorize/Link)    │ │
│  │  • Vault Management                                │ │
│  │  • Database (SQLite for metadata)                  │ │
│  └────────────────────────────────────────────────────┘ │
│                          │                              │
│                          ▼                              │
│  ┌────────────────────────────────────────────────────┐ │
│  │              Obsidian Vault (Markdown)              │ │
│  └────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────┘
```

---

## Project Structure

```
second-brain/
├── backend/                    # Python FastAPI 後端
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py            # FastAPI 入口
│   │   ├── config.py          # 配置管理
│   │   ├── models/            # SQLAlchemy 模型
│   │   │   ├── __init__.py
│   │   │   ├── note.py        # 筆記元數據
│   │   │   └── config.py      # 系統配置
│   │   ├── services/          # 核心服務
│   │   │   ├── __init__.py
│   │   │   ├── extractor.py   # 內容提取
│   │   │   ├── ollama.py      # Ollama 整合
│   │   │   ├── categorizer.py # 分類服務
│   │   │   ├── linker.py      # 連結服務
│   │   │   └── watcher.py     # 資料夾監控
│   │   ├── api/               # API 路由
│   │   │   ├── __init__.py
│   │   │   ├── notes.py       # 筆記 CRUD
│   │   │   ├── config.py      # 配置 API
│   │   │   └── ollama.py      # 模型相關
│   │   └── utils/             # 工具函數
│   │       ├── __init__.py
│   │       ├── url_fetcher.py # URL 抓取
│   │       └── file_parser.py # 檔案解析
│   ├── requirements.txt
│   └── pyproject.toml
│
├── frontend/                   # React + Vite 前端
│   ├── src/
│   │   ├── components/        # React 組件
│   │   ├── hooks/             # 自定義 hooks
│   │   ├── pages/             # 頁面組件
│   │   ├── services/          # API 調用
│   │   ├── stores/            # 狀態管理
│   │   └── main.tsx
│   ├── package.json
│   └── vite.config.ts
│
├── cli/                        # CLI 工具
│   ├── brain/
│   │   ├── __init__.py
│   │   ├── commands.py        # 命令定義
│   │   └── cli.py             # CLI 入口
│   └── pyproject.toml
│
├── tray/                       # 系統托盤服務
│   ├── src/
│   │   └── main.py            # 托盤應用入口
│   └── pyproject.toml
│
├── docs/
│   └── plans/                  # 設計文檔
│
└── README.md
```

---

## Part 2: Core Modules Design

### 2.1 內容提取服務

```python
# 服務職責
extractor.py:
- extract_from_url(url) → Markdown content
- extract_from_pdf(file_path) → Markdown content
- extract_from_docx(file_path) → Markdown content
- extract_from_markdown(file_path) → Markdown content

# URL 抓取策略
url_fetcher.py:
1. 發送請求，Header: Accept: text/markdown
2. 若回應是 Markdown → 直接使用
3. 若回應是 HTML → 使用 readability-lxml 提取正文 → 轉 Markdown
```

### 2.2 Ollama 整合服務

```python
ollama.py:
- summarize(content, model) → StructuredSummary
  - 主要觀點
  - 關鍵詞
  - 結論

- categorize(content, model) → Category
  - 資料夾路徑
  - 標籤列表

- find_similar(note_id, all_notes, model) → List[SimilarNote]
  - 相似度分數
  - 連結理由
```

### 2.3 分類服務

```python
categorizer.py:
- determine_folder(content, categories) → folder_path
- generate_tags(content, existing_tags) → List[tag]
- ensure_folder_exists(vault_path, folder_path)
```

### 2.4 連結服務

```python
linker.py:
- find_related_notes(note, all_notes) → List[RelatedNote]
- update_backlinks(note_id, related_notes)
- generate_moc(topic) → Map of Content page
```

### 2.5 資料夾監控服務

```python
watcher.py:
- start_watch(watch_folder)
- on_file_created(event) → trigger extraction
- on_file_modified(event) → trigger re-processing
```

---

## Part 3: Data Structure & Database

### 3.1 SQLite 資料庫結構

```sql
-- 筆記元數據表
CREATE TABLE notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    file_path TEXT UNIQUE NOT NULL,  -- Vault 中的相對路徑
    source_type TEXT,                -- 'url', 'pdf', 'docx', 'markdown'
    source_url TEXT,                 -- 原始 URL（若有）
    source_file TEXT,                -- 原始檔案路徑（若有）
    summary TEXT,                    -- AI 生成的摘要
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    word_count INTEGER,
    processing_status TEXT DEFAULT 'completed'  -- 'pending', 'processing', 'completed', 'failed'
);

-- 標籤表
CREATE TABLE tags (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    category TEXT,                  -- 標籤分類（可選）
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 筆記-標籤關聯表
CREATE TABLE note_tags (
    note_id INTEGER REFERENCES notes(id) ON DELETE CASCADE,
    tag_id INTEGER REFERENCES tags(id) ON DELETE CASCADE,
    PRIMARY KEY (note_id, tag_id)
);

-- 筆記連結表（雙向連結）
CREATE TABLE note_links (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_note_id INTEGER REFERENCES notes(id) ON DELETE CASCADE,
    target_note_id INTEGER REFERENCES notes(id) ON DELETE CASCADE,
    link_type TEXT DEFAULT 'related',  -- 'related', 'reference', 'parent', 'child'
    similarity_score REAL,             -- AI 計算的相似度
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(source_note_id, target_note_id)
);

-- 系統配置表
CREATE TABLE system_config (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

### 3.2 Markdown 檔案結構

每個筆記檔案包含 YAML Front Matter：

```markdown
---
id: 123
title: 理解 Python 裝飾器
created: 2026-02-15T10:30:00
updated: 2026-02-15T10:30:00
source:
  type: url
  url: https://example.com/python-decorators
tags:
  - python
  - programming
  - decorators
related:
  - 45
  - 67
---

# 理解 Python 裝飾器

## 摘要

### 主要觀點
- 裝飾器是修改函數行為的語法糖
- 本質上是高階函數
- 常用於日誌、權限檢查、緩存

### 關鍵詞
- decorator, wrapper, higher-order function, closure

### 結論
裝飾器提供了一種優雅的方式來擴展函數功能...

---

[原文內容或提取的正文...]

## 相關筆記
- [[45|Python 基礎語法]]
- [[67|進階 Python 技巧]]
```

### 3.3 目錄結構（Vault）

```
vault/
├── inbox/              # 待處理/未分類
├── programming/         # 按主題分類
│   ├── python/
│   └── javascript/
├── research/            # 研究資料
├── learning/            # 學習筆記
├── reading/             # 閱讀摘要
├── templates/           # 模板
│   └── note-template.md
└── moc/                 # Map of Content 索引頁
    ├── programming-moc.md
    └── research-moc.md
```

---

## Part 4: API Design

### 4.1 RESTful API 端點

```
Base URL: http://localhost:8000/api/v1

┌─────────────────────────────────────────────────────────────┐
│                     Notes API                                │
├─────────────────────────────────────────────────────────────┤
│ GET    /notes                 # 列出所有筆記（支援分頁、篩選）│
│ GET    /notes/{id}            # 取得單一筆記詳情              │
│ POST   /notes                 # 新增筆記                      │
│ PUT    /notes/{id}            # 更新筆記                      │
│ DELETE /notes/{id}            # 刪除筆記                      │
│ POST   /notes/from-url        # 從 URL 建立筆記               │
│ POST   /notes/from-file       # 從檔案建立筆記                │
├─────────────────────────────────────────────────────────────┤
│                     Search API                                │
├─────────────────────────────────────────────────────────────┤
│ GET    /search                # 全文搜尋                      │
│ GET    /search/by-tag/{tag}   # 按標籤搜尋                    │
│ GET    /search/by-folder/{path}# 按資料夾搜尋                 │
├─────────────────────────────────────────────────────────────┤
│                     Tags API                                  │
├─────────────────────────────────────────────────────────────┤
│ GET    /tags                  # 列出所有標籤                  │
│ POST   /tags                  # 建立新標籤                    │
│ DELETE /tags/{id}             # 刪除標籤                      │
├─────────────────────────────────────────────────────────────┤
│                     Config API                                │
├─────────────────────────────────────────────────────────────┤
│ GET    /config                # 取得所有配置                  │
│ PUT    /config                # 更新配置                      │
│ GET    /config/vault-path     # 取得 Vault 路徑               │
│ PUT    /config/vault-path     # 設定 Vault 路徑               │
├─────────────────────────────────────────────────────────────┤
│                     Ollama API                                │
├─────────────────────────────────────────────────────────────┤
│ GET    /ollama/models         # 列出可用模型                  │
│ GET    /ollama/status         # 檢查 Ollama 連線狀態          │
│ POST   /ollama/models/pull    # 下載新模型                    │
├─────────────────────────────────────────────────────────────┤
│                     System API                                │
├─────────────────────────────────────────────────────────────┤
│ GET    /health                # 健康檢查                      │
│ POST   /watcher/start         # 啟動資料夾監控                │
│ POST   /watcher/stop          # 停止資料夾監控                │
│ GET    /watcher/status        # 監控狀態                      │
└─────────────────────────────────────────────────────────────┘
```

### 4.2 請求/回應範例

```python
# POST /notes/from-url
# Request
{
    "url": "https://example.com/article",
    "auto_categorize": true,
    "auto_link": true
}

# Response
{
    "id": 123,
    "title": "Example Article",
    "file_path": "programming/python/example-article.md",
    "summary": {
        "main_points": ["...", "..."],
        "keywords": ["python", "example"],
        "conclusion": "..."
    },
    "tags": ["python", "programming"],
    "related_notes": [
        {"id": 45, "title": "...", "similarity": 0.85}
    ],
    "created_at": "2026-02-15T10:30:00Z"
}
```

### 4.3 WebSocket 事件（即時更新）

```
ws://localhost:8000/ws

Events:
- note:created      # 新筆記建立
- note:updated      # 筆記更新
- note:deleted      # 筆記刪除
- watcher:triggered # 資料夾監控觸發
- ollama:processing # AI 處理中（進度更新）
```

---

## Part 5: Frontend Architecture

### 5.1 技術棧詳情

```
React 18 + Vite + TypeScript
├── State Management: Zustand (輕量、簡單)
├── Data Fetching: TanStack Query (React Query)
├── Routing: React Router v6
├── UI Components: Tailwind CSS + shadcn/ui
├── Markdown Rendering: react-markdown + remark-gfm
└── Icons: Lucide React
```

### 5.2 組件架構（遵循 Vercel React Best Practices）

```
src/
├── components/
│   ├── ui/                    # 基礎 UI 組件
│   │   ├── button.tsx
│   │   ├── card.tsx
│   │   ├── dialog.tsx
│   │   ├── input.tsx
│   │   ├── toast.tsx
│   │   └── ...
│   │
│   ├── notes/                 # 筆記相關組件
│   │   ├── NoteCard.tsx       # 單一筆記卡片
│   │   ├── NoteList.tsx       # 筆記列表
│   │   ├── NoteEditor.tsx     # 筆記編輯器
│   │   ├── NoteViewer.tsx     # Markdown 渲染器
│   │   └── NoteForm.tsx       # 新增筆記表單
│   │
│   ├── search/                # 搜尋相關組件
│   │   ├── SearchBar.tsx
│   │   ├── SearchResults.tsx
│   │   └── TagFilter.tsx
│   │
│   ├── layout/                # 佈局組件
│   │   ├── Sidebar.tsx
│   │   ├── Header.tsx
│   │   └── MainLayout.tsx
│   │
│   └── common/                # 通用組件
│       ├── Loading.tsx
│       ├── ErrorBoundary.tsx
│       └── EmptyState.tsx
│
├── hooks/                     # 自定義 Hooks
│   ├── useNotes.ts
│   ├── useSearch.ts
│   ├── useOllama.ts
│   └── useWebSocket.ts
│
├── pages/                     # 頁面組件
│   ├── HomePage.tsx           # 儀表板
│   ├── NotesPage.tsx          # 筆記列表
│   ├── NoteDetailPage.tsx     # 筆記詳情
│   ├── AddNotePage.tsx        # 新增筆記
│   ├── SearchPage.tsx         # 搜尋頁面
│   └── SettingsPage.tsx       # 設定頁面
│
├── stores/                    # Zustand Stores
│   ├── noteStore.ts
│   ├── configStore.ts
│   └── uiStore.ts
│
├── services/                  # API 服務
│   ├── api.ts                 # Axios 實例
│   ├── noteService.ts
│   ├── searchService.ts
│   └── configService.ts
│
└── types/                     # TypeScript 類型
    ├── note.ts
    ├── tag.ts
    └── config.ts
```

---

## Part 6: CLI Commands

### 6.1 命令總覽

```bash
brain <command> [options]

Commands:
  add       添加 URL 或檔案到知識庫
  search    搜尋已存知識
  list      列出筆記
  config    配置系統設定
  init      初始化系統（首次運行）
  serve     啟動後端服務
  tray      啟動系統托盤
```

### 6.2 各命令詳情

```bash
# brain init - 首次初始化
brain init

# brain add - 添加內容
brain add <url>                    # 從 URL 添加
brain add <file_path>              # 從檔案添加
brain add <url> --model llama3.2   # 指定模型

# brain search - 搜尋知識
brain search <query>               # 全文搜尋
brain search --tag python          # 按標籤搜尋

# brain list - 列出筆記
brain list                         # 列出最近 10 筆
brain list --all                   # 列出所有

# brain config - 配置管理
brain config list                  # 列出所有配置
brain config set <key> <value>     # 設定配置

# brain serve - 啟動服務
brain serve                        # 啟動後端 API 服務

# brain tray - 系統托盤
brain tray                         # 啟動系統托盤
```

---

## Part 7: System Tray Service

### 7.1 托盤應用架構

```python
托盤功能:
├── 圖示狀態顯示
│   ├── 綠色：服務運行中
│   ├── 黃色：處理中
│   └── 紅色：服務停止
│
├── 右鍵選單
│   ├── 開啟 Web UI
│   ├── 快速添加 (URL/檔案)
│   ├── 監控資料夾
│   ├── 設定
│   ├── 啟動/停止服務
│   └── 結束
│
└── 快捷鍵
    └── Ctrl+Shift+B → 開啟快速添加視窗
```

---

## Design Complete ✓

All design sections have been reviewed and approved.

- [x] Part 1: Project Structure
- [x] Part 2: Core Modules Design
- [x] Part 3: Data Structure & Database
- [x] Part 4: API Design
- [x] Part 5: Frontend Architecture
- [x] Part 6: CLI Commands
- [x] Part 7: System Tray Service