# Repository Guidelines

## Scope and Precedence

This file is the active policy entrypoint for this repository.

Policy precedence:
1. System/developer runtime instructions
2. This file (`AGENTS.md`)
3. Project context docs (for example `CLAUDE.md`)

When rules conflict, follow the higher item in the list above.

## Active Rule Sources

This repository adopts and enforces the following rule packs as active policy:

- `$CODEX_HOME/rules/common/agents.md`
- `$CODEX_HOME/rules/common/coding-style.md`
- `$CODEX_HOME/rules/common/git-workflow.md`
- `$CODEX_HOME/rules/common/hooks.md`
- `$CODEX_HOME/rules/common/patterns.md`
- `$CODEX_HOME/rules/common/performance.md`
- `$CODEX_HOME/rules/common/security.md`
- `$CODEX_HOME/rules/common/testing.md`
- `$CODEX_HOME/rules/python/coding-style.md`
- `$CODEX_HOME/rules/python/hooks.md`
- `$CODEX_HOME/rules/python/patterns.md`
- `$CODEX_HOME/rules/python/security.md`
- `$CODEX_HOME/rules/python/testing.md`
- `$CODEX_HOME/rules/typescript/coding-style.md`
- `$CODEX_HOME/rules/typescript/hooks.md`
- `$CODEX_HOME/rules/typescript/patterns.md`
- `$CODEX_HOME/rules/typescript/security.md`
- `$CODEX_HOME/rules/typescript/testing.md`

## Required Engineering Gates

Before proposing completion for code changes, run:

- `make verify-compat` before coding or debugging environment issues
- `make verify-e2e` for UI/API integration changes
- `make verify-fast` for quick feedback
- `make verify` for final gate

### Compatibility Review Gate (Required)

Before running `make verify-compat`, do a quick review pass first:

- confirm current task scope and touched files (`git status`, `git diff --name-only`)
- confirm expected runtime/interpreter (project `.venv`)
- confirm no unrelated local drift will skew compatibility debugging

Rule:

- **Review first, check second**. Do not start compatibility debugging without this pre-review.

Current enforced checks are repository-level and include:

- Environment compatibility precheck (`scripts/check-compat.sh`)
- Prototype e2e smoke check (`scripts/e2e-prototype-smoke.sh`)
- Python lint: `ruff check`
- Python type checks: `mypy`
- Python tests with coverage gate: `pytest --cov-fail-under=80`
- Optional Python security scan when available: `bandit`

## Non-Negotiable Rules

- No hardcoded secrets or credentials in source.
- Validate external/user input at boundaries.
- Prefer immutable update patterns over in-place mutation.
- Keep files and functions focused and small.
- No silent error swallowing; return clear errors and log useful context.
- Use conventional commit message types: `feat`, `fix`, `refactor`, `docs`, `test`, `chore`, `perf`, `ci`.

## Practical Notes

- `CLAUDE.md` is project context and architecture guidance, not the policy source of truth.
- CI and pre-commit must mirror local checks to avoid drift.
- Git process details are in `docs/workflows/git-workflow.md`.

## ECC-Style Workflow Routing (Project Level)

Use these two orchestration modes for task execution in this repo.

### Mode 1: `orchestrate` (single-track, sequential)

Use when work is focused in one area and can be handled by a single track:

- One bounded feature/bug/refactor/security task
- Primarily one layer (backend-only or frontend-only)
- Limited blast radius (roughly 1-2 modules)

Standard agent chain by task type:

- `feature`: `planner -> tdd-guide -> code-reviewer -> security-reviewer`
- `bugfix`: `planner -> tdd-guide -> code-reviewer`
- `refactor`: `architect -> code-reviewer -> tdd-guide`
- `security`: `security-reviewer -> code-reviewer -> architect`

### Mode 2: `multi-workflow` (phase-based, multi-track)

Use when work spans domains or needs cross-perspective analysis:

- Touches both backend and frontend
- Affects 3+ modules/services
- Has major architecture/API boundary impact
- Requirements are incomplete/ambiguous and need structured discovery
- Needs explicit phase gates: Research, Ideation, Plan, Execute, Optimize, Review

### Invocation Rule (deterministic)

- If any `multi-workflow` condition is true, use `multi-workflow`.
- Otherwise, use `orchestrate`.

### Required Handoff Discipline

- Each phase/agent step must produce a concise handoff:
  - context, findings, changed files, open questions, next step
- Never skip testing/security gates at workflow end.

See workflow playbook: `docs/workflows/ecc-codex-workflow.md`.

## Git Workflow (Required)

Use the project Git workflow for every implementation task.

### Branching

- Use feature branches prefixed with `codex/` for new work.
- Keep branch scope to one task/theme.

### Commit Gates

Before commit:

- `make verify-compat` must pass.
- `make verify-fast` must pass.
- `make verify` should pass for final task completion.
- For UI/API UX deliverables, `make verify-e2e` must pass.
- Review `git diff` for accidental files/secrets.

### Commit Behavior

Default project behavior:

- After requested implementation is complete and gates pass, create a commit unless the user explicitly says no-commit.
- If gates fail, do not commit; report blockers first.
- Use conventional commit types: `feat`, `fix`, `refactor`, `docs`, `test`, `chore`, `perf`, `ci`.

### Pull Request Readiness

- Summarize what changed and why.
- Include verification results and any known risks.
- Keep commits logically grouped and reviewable.

## Continuous Learning (Instinct-Lite)

This repo keeps a lightweight, project-local learning loop (no global daemon required):

- Observations log: `.project-memory/observations.jsonl`
- Learned instincts: `.project-memory/instincts.md`

Commands:

- `make learn-correction MSG="..."`
- `make learn-pattern TRIGGER="..." ACTION="..."`
- `make learn-status`
- `make learn-suggest`

Purpose:

- Capture repeated corrections/workflows
- Convert frequent patterns into explicit repo policy updates
- Keep learning scoped to this repository

## Incident Memory (Must Not Repeat)

### 2026-02-18 Prototype Search Delivery Failure

Observed failure:

- Hybrid search UI showed `Unexpected token ... is not valid JSON`.

Root causes:

- Backend returned raw `Internal Server Error` when semantic table was missing.
- Frontend assumed all error responses were JSON and called `response.json()` unguarded.
- Delivery was made without a true UI e2e smoke check.

Mandatory prevention controls:

- Backend search paths must degrade gracefully to lexical-only when semantic data/table is unavailable.
- Frontend fetch handlers must parse by `Content-Type` and handle non-JSON error bodies safely.
- Every UI/API delivery must pass `make verify-e2e` before completion.
- Final delivery message must state which e2e checks were run and results.

### 2026-02-18 Learning-Mode Delivery Gaps

Observed gaps:

- The system was treated as "hybrid retrieval only" and shipped without ask-time web fallback.
- Notes were indexed in DB but not always persisted as markdown files inside vault path.
- Project docs diverged from implementation scope, causing mismatched expectations.

Mandatory prevention controls:

- `/ask`-style flow must be the default interaction path for "answer questions" UX.
- Ingestion paths must persist markdown artifacts under configured vault path, not metadata only.
- Every major capability change must update spec docs in `docs/plans/` within the same delivery.

### 2026-02-18 LLM Router Runtime Prerequisite Drift

Observed gaps:

- LLM-first router/judge flows were implemented, but local Ollama model availability can drift across machines.
- Environments with only remote/cloud aliases may silently degrade to heuristic fallback.

Mandatory prevention controls:

- Before validating LLM-router behavior, run `ollama list` and confirm required local models exist.
- Keep explicit env keys for router/synthesis models and document pull commands in delivery notes.

### 2026-02-18 FTS5 Wrong-Answer Regression (Content + Retrieval)

Observed gaps:

- URL ingestion from HTML produced nav/script-heavy markdown, polluting retrieval chunks.
- `create_from_file` generated `.md.md` vault paths, causing identity drift and duplicate note paths.
- Query terms with English stopwords (`what is ...`) hurt lexical precision for definition queries.
- Retrieval judge short-circuited on score/hit threshold, skipping LLM relevance checks in critical cases.

Mandatory prevention controls:

- Re-crawl authoritative docs into clean markdown before debugging answer quality.
- Ensure file ingestion normalizes vault path to one `.md` suffix only.
- Filter high-frequency stopwords in FTS query preparation for better lexical precision.
- For web_research intent, force at least one LLM retrieval-judge call before finalizing no-web path.

### 2026-02-19 Crawl Fallback Not Triggering in Web-Research Intent

Observed gaps:

- For `web_research` intent, low-confidence local retrieval still returned `used_web=false` when web search source discovery returned empty.
- Search fallback relied only on Instant Answer API, which can return sparse/empty data.

Mandatory prevention controls:

- `web_research` with low confidence must force web fallback attempt regardless of `allow_web_fallback`.
- Web discovery must include multi-path fallback (Instant API -> HTML results parse -> known authoritative URL fallback for key topics).
- Use `Skills/web-crawling` workflow to fetch markdown and feed learned source content back into ingestion.

### 2026-02-23 Local Test Runtime Drift (System Python vs Project Venv)

Observed gaps:

- Direct `pytest` from shell can use system Python and fail imports (for example `sqlalchemy`) even when project dependencies are installed in `backend/.venv`.
- This causes false negatives during implementation and wastes debugging time.

Mandatory prevention controls:

- Run validation through project gates (`make verify-compat`, `make verify-fast`, `make verify`, `make verify-e2e`) instead of raw global commands.
- When running one-off Python checks manually, prefer explicit project interpreter paths (for example `backend/.venv/bin/python -m pytest`).

### 2026-02-23 Vault API Visibility + Reindex Consistency

Observed gaps:

- Prior workflow lacked a direct vault read/write/list API, making it hard to inspect what the assistant has learned.
- Existing vault markdown files could drift from DB index without an explicit reindex-by-path flow.

Mandatory prevention controls:

- Keep `GET/POST /api/v1/vault/*` endpoints available for vault observability and controlled writeback.
- Maintain secure relative path resolution in vault operations (reject path traversal outside configured vault root).
- Preserve `POST /api/v1/vault/reindex` path-based indexing so vault content can be synchronized into retrieval on demand.

### 2026-02-23 Uvicorn Startup Path Drift (`ModuleNotFoundError: app`)

Observed gaps:

- Launching `uvicorn app.main:app` from repository root fails because `app` package lives under `backend/`.
- This creates avoidable startup failures during prototype/demo runs.

Mandatory prevention controls:

- Default startup command must run from `backend/`:
  - `cd backend && ./.venv/bin/python -m uvicorn app.main:app --reload`
- If launching from repository root, `--app-dir backend` is required.

## Skills
A skill is a set of local instructions to follow that is stored in a `SKILL.md` file.

### Skill sources
- Project-level skills root: `./Skills/`
- Global-level skills root: `$CODEX_HOME/skills/`

### Project-level auto-discovery (required)
- Do not require manual one-by-one registration of project skills in this file.
- Treat any file matching `./Skills/*/SKILL.md` as an available project skill.
- When a task matches one of these project skills, use it automatically for that turn.
- If a project skill path exists but cannot be read, report briefly and continue with fallback behavior.

### How to use skills
- Discovery: Use both sources:
  1. Auto-discovered project skills from `./Skills/*/SKILL.md`
  2. Global skills from `$CODEX_HOME/skills/*/SKILL.md`
- Trigger rules: If the user names a skill (with `$SkillName` or plain text) OR the task clearly matches a skill description, you must use that skill for that turn.
- Missing/blocked: If a named skill is not in the list or cannot be read, say so briefly and continue with the best fallback.
- How to use a skill (progressive disclosure):
  1. After deciding to use a skill, open its `SKILL.md` and read only enough to follow the workflow.
  2. Resolve relative paths from the skill directory first.
  3. Load only specific referenced files needed for the request.
  4. Prefer provided scripts/templates over rebuilding from scratch.
- Coordination and sequencing:
  - If multiple skills apply, choose the minimal set that covers the request and state the order used.
  - If an obvious skill is skipped, state why.
- Context hygiene:
  - Keep context small; summarize long sections.
  - Avoid deep reference chasing unless blocked.
- Safety and fallback: If a skill cannot be applied cleanly, state the issue and continue with the next-best approach.
