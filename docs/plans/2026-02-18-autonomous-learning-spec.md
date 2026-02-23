# Second Brain Autonomous Learning Spec (v2)

**Date**: 2026-02-18  
**Status**: Active - v1 Implemented (Ask + Learn + Vault API)

## 1. Product Goal

Build a "second self" workflow:

1. User asks a question in natural language.
2. System searches local vault memory first.
3. If confidence is low, system performs web research.
4. System answers with explicit sources.
5. System writes learned knowledge back into vault and index.
6. Future queries can reuse learned knowledge from local memory.

This is not tool chaining only; it is a continuous learn-and-recall loop.

## 2. Current v2 Scope (Implemented)

### 2.1 New API

- `POST /api/v1/ask`
  - Input:
    - `query: str`
    - `limit: int` (1-20)
    - `auto_learn: bool`
  - Output:
    - `answer: str`
    - `used_web: bool`
    - `confidence: float`
    - `sources[]` (vault/web)
    - `learned_note_id`
    - `learned_file_path`

### 2.2 Retrieval and Fallback Strategy

- Step A: run hybrid local search (FTS5 + embeddings).
- Step B: estimate local confidence from top score.
- Step C: if low confidence, call web research provider.
- Step D: return a source-traceable answer composed from local + web findings.

### 2.5 Query Router + Self-RAG Loop

- `QueryRouterService` adds:
  - intent classification (`chat`, `vault_lookup`, `web_research`) via LLM-first policy
  - query rewrite and comparison decomposition via LLM JSON output
  - heuristic fallback when LLM is unavailable
- `AnswerService` now runs retrieval with retry:
  - `search(query)` -> judge quality
  - judge step is LLM-first with score/hit fallback
  - if quality low -> rewrite broader query -> search again
  - stop on sufficient recall or max retries
- This introduces "think-before-retrieve" behavior without breaking existing `/ask` API shape.

### 2.6 LLM Synthesis Layer (Local Ollama)

- `ReasoningService` attempts answer synthesis with local Ollama model (`SECOND_BRAIN_OLLAMA_MODEL_AGENT`).
- Prompt enforces citation markers (`[S1]`, `[S2]`) and no-fabrication behavior.
- If Ollama/model is unavailable, service falls back to deterministic template answer composition.

### 2.7 Ask Observability Fields

- `/ask` response now exposes execution telemetry:
  - `route_used_llm`
  - `judge_used_llm_count`
  - `synthesis_used_llm`
  - `decision_reason`
- Goal: make agent behavior auditable in UI and logs.

### 2.8 Crawl Content Focusing

- Web markdown is filtered by query relevance before:
  - source snippet extraction
  - learning-note persistence
- Goal: reduce noisy page sections and improve answer grounding.

### 2.9 Golden Query Regression Set

- Add deterministic golden-query tests to prevent router/fallback behavior drift.
- Covers chat, vault lookup, and web-research fallback expectations.

### 2.10 Vault API (v1)

- Add vault visibility/control endpoints:
  - `GET /api/v1/vault/files` list markdown files in configured vault
  - `GET /api/v1/vault/file?path=...` read single vault file content + metadata
  - `POST /api/v1/vault/file` write/update markdown file
  - `POST /api/v1/vault/reindex` reindex selected vault file paths into retrieval DB
- Add `VaultService` with path traversal protection and safe relative-path resolution.
- Reindex path uses `IngestionService.create_from_vault_file(...)` so DB index can be synced from existing vault notes.

### 2.3 Autonomous Learning Writeback

- When web fallback is used and `auto_learn=true`:
  - Generate a learning note under `learning/`.
  - Save:
    - original question
    - generated answer
    - source links/snippets
  - Ingest, chunk, embed, and index this note.

### 2.4 Vault Visibility

- Ingestion now writes physical markdown files into configured vault path.
- Markdown file includes front matter metadata:
  - `id`, `title`, `file_path`, `source_type`, `source_url/source_file`, `indexed_at`

## 3. System Design

### 3.1 Components

- `HybridSearchService`: local lexical + semantic retrieval.
- `WebResearchService`: web snippet lookup provider.
- `AnswerService`: orchestrates ask flow and confidence routing.
- `IngestionService`: persists and indexes normal notes + learned notes.
- `VaultService`: file-level vault read/write/list and secure path handling.

### 3.2 Data Flow

1. `POST /ask`
2. `AnswerService.ask(query)`
3. local search
4. optional web fallback
5. compose answer + sources
6. optional `create_from_web_research(...)`
7. vault markdown write + chunk + embedding + FTS index
8. response

## 4. Source and Trust Contract

- Every answer must include source entries.
- Source entries include:
  - `source_type`: `vault` or `web`
  - `title`
  - `url` (if web)
  - `snippet`
  - `score` (if vault)

## 5. Non-Goals in This Iteration

- Multi-hop crawler/deep browsing
- Claim-level contradiction detection
- Source credibility scoring model
- Long-horizon autonomous planning
- Knowledge graph visualization UI

## 6. Next Iteration (Required for "Second Self")

1. Add `knowledge_claims` and `knowledge_sources` tables with versioning and confidence.
2. Add scheduled refresh jobs for stale web-learned notes.
3. Add contradiction detection across claims/sources.
4. Add vault "knowledge map" pages (MOC) auto-generated from learned notes.
5. Add answer synthesis with local LLM and structured citations.

## 7. Verification Requirements

For each change set:

1. `make verify-compat`
2. `make verify-e2e`
3. `make verify-fast`
4. `make verify`

Delivery note must report e2e result explicitly.

## 8. Ollama Runtime Prerequisites

- Router/Judge model: `qwen2.5:7b-instruct`
- Synthesis model: `llama3.2`
- Embeddings model: `nomic-embed-text`

Recommended pull commands:

```bash
ollama pull qwen2.5:7b-instruct
ollama pull llama3.2
ollama pull nomic-embed-text
```
