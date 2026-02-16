# ECC-to-Codex Workflow Playbook

This document defines when to use `orchestrate` vs `multi-workflow` in this project.

## Selection Criteria

Use `orchestrate` when:

- The task is single-track and bounded.
- The work is mostly one layer (backend or frontend).
- Scope is limited to a small set of modules.

Use `multi-workflow` when any of the following is true:

- Both backend and frontend are affected.
- 3 or more modules/services are involved.
- Architecture/API boundary decisions are required.
- Requirements are ambiguous and need explicit discovery first.
- Risk is high enough to require phase gates.

## Why Two Modes

- `orchestrate` optimizes speed on focused tasks.
- `multi-workflow` optimizes correctness on cross-cutting tasks.

## Orchestrate Flow

Task-type chains:

- `feature`: planner -> tdd-guide -> code-reviewer -> security-reviewer
- `bugfix`: planner -> tdd-guide -> code-reviewer
- `refactor`: architect -> code-reviewer -> tdd-guide
- `security`: security-reviewer -> code-reviewer -> architect

Each step must emit a handoff with:

- Context
- Findings/decisions
- Files touched
- Open questions
- Recommended next step

## Multi-Workflow Flow

Run these phases in order:

1. Research
2. Ideation
3. Plan
4. Execute
5. Optimize
6. Review

Required outputs per phase:

- Research: clarified requirements + unknowns
- Ideation: option comparison + chosen direction
- Plan: implementation plan with risk/test strategy
- Execute: delivered changes matching plan
- Optimize: improvements from review signals
- Review: final verification and ship/no-ship status

## Quality Gates

Before completion:

- `make verify-fast`
- `make verify`

If gates fail, work is not complete.

## Continuous Learning Loop

Capture patterns during/after tasks:

- Corrections: `make learn-correction MSG="..."`
- Workflow preferences: `make learn-pattern TRIGGER="..." ACTION="..."`

Review and propose policy updates:

- `make learn-status`
- `make learn-suggest`
