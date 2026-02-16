# Project Git Workflow

This repository uses an ECC-inspired Git workflow with explicit quality gates.

## 1) Branching

- Start new task branches with prefix `codex/`.
- Keep one branch focused on one feature or fix.
- Avoid mixing unrelated changes.

## 2) Development Loop

For each meaningful milestone:

1. Implement code changes
2. Run `make verify-fast`
3. Review `git diff`
4. Commit with a conventional commit message

For task completion:

1. Run `make verify`
2. Re-check `git diff --stat`
3. Commit final task state

## 3) Commit Policy

Message format:

```text
<type>: <short description>
```

Types:
- `feat`
- `fix`
- `refactor`
- `docs`
- `test`
- `chore`
- `perf`
- `ci`

Examples:
- `feat: add note ingestion endpoint`
- `fix: handle empty source url in parser`

## 4) Safety Checks Before Commit

- No secrets or credentials in diff.
- No generated caches/build artifacts unless intentional.
- Verification gates pass.

## 5) PR Readiness

- Provide concise change summary.
- Include test/verification evidence.
- Mention known limitations and follow-ups.

## 6) Default Agent Behavior in This Repo

- After implementation completion and passing gates, create a commit by default.
- If verification fails, do not commit until fixed or user approves exceptions.
