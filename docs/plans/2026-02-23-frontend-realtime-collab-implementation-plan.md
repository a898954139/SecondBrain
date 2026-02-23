# Frontend Import + Ask/Learn + Graph Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Deliver a testable dark-mode zh-TW frontend with independent Home and Import pages, memory ingestion, and automatic graph visualization updates.

**Architecture:** Split pages by intent (`/prototype` and `/prototype/import`), keep shared request/error parsing helpers, and refresh graph both on ask success and periodic auto-refresh.

**Tech Stack:** FastAPI routes + static HTML/CSS/JS modules, pytest, project make verification gates.

---

### Task 1: Route and page split (Home + Import)

**Files:**
- Modify: `/Users/anthony/Desktop/dev/SecondBrain/backend/app/main.py`
- Create/Modify: `/Users/anthony/Desktop/dev/SecondBrain/backend/app/ui/home.html`
- Create/Modify: `/Users/anthony/Desktop/dev/SecondBrain/backend/app/ui/import.html`
- Create: `/Users/anthony/Desktop/dev/SecondBrain/backend/app/ui/ui-shared.js`
- Test: `/Users/anthony/Desktop/dev/SecondBrain/backend/tests/test_main.py`

### Task 2: Dark mode zh-TW UI

**Files:**
- Create: `/Users/anthony/Desktop/dev/SecondBrain/backend/app/ui/home.css`
- Create: `/Users/anthony/Desktop/dev/SecondBrain/backend/app/ui/import.css`
- Modify: `/Users/anthony/Desktop/dev/SecondBrain/backend/app/ui/home.html`
- Modify: `/Users/anthony/Desktop/dev/SecondBrain/backend/app/ui/import.html`

### Task 3: Ask + Learn + Graph on Home

**Files:**
- Create/Modify: `/Users/anthony/Desktop/dev/SecondBrain/backend/app/ui/home.js`
- Verify no regressions in existing `/api/v1/ask` and `/api/v1/graph` usage.

### Task 4: Import flow on Import page

**Files:**
- Create/Modify: `/Users/anthony/Desktop/dev/SecondBrain/backend/app/ui/import.js`
- Confirm `/api/v1/notes/from-url` and `/api/v1/notes/from-file` behavior.

### Task 5: Reliability baseline (current)

**Files:**
- Modify: `/Users/anthony/Desktop/dev/SecondBrain/backend/app/ui/home.js`

**Implementation:**
- Trigger graph refresh after successful ask.
- Add periodic graph refresh (12s) while page is visible.

### Task 6: Verification gates

**Pre-review commands:**
- `git status --short`
- `git diff --name-only`
- `cd backend && ./.venv/bin/python --version`

**Required gates:**
- `make verify-compat`
- `make verify-e2e`
- `make verify-fast`
- `make verify`

