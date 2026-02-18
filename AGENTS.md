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

- `/Users/anthony/.codex/rules/common/agents.md`
- `/Users/anthony/.codex/rules/common/coding-style.md`
- `/Users/anthony/.codex/rules/common/git-workflow.md`
- `/Users/anthony/.codex/rules/common/hooks.md`
- `/Users/anthony/.codex/rules/common/patterns.md`
- `/Users/anthony/.codex/rules/common/performance.md`
- `/Users/anthony/.codex/rules/common/security.md`
- `/Users/anthony/.codex/rules/common/testing.md`
- `/Users/anthony/.codex/rules/python/coding-style.md`
- `/Users/anthony/.codex/rules/python/hooks.md`
- `/Users/anthony/.codex/rules/python/patterns.md`
- `/Users/anthony/.codex/rules/python/security.md`
- `/Users/anthony/.codex/rules/python/testing.md`
- `/Users/anthony/.codex/rules/typescript/coding-style.md`
- `/Users/anthony/.codex/rules/typescript/hooks.md`
- `/Users/anthony/.codex/rules/typescript/patterns.md`
- `/Users/anthony/.codex/rules/typescript/security.md`
- `/Users/anthony/.codex/rules/typescript/testing.md`

## Required Engineering Gates

Before proposing completion for code changes, run:

- `make verify-compat` before coding or debugging environment issues
- `make verify-e2e` for UI/API integration changes
- `make verify-fast` for quick feedback
- `make verify` for final gate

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
