# Project Notes

This project uses Everything Claude Code (ECC) plugin with the following configurations:

## Token Efficiency Strategy

From ECC's token-optimization.md, the following settings are recommended:

| Setting | Recommended | Purpose |
|---------|-------------|---------|
| `model` | sonnet | Default for 80% of tasks |
| `MAX_THINKING_TOKENS` | 10000 | ~70% cost reduction |
| `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE` | 50 | Compact earlier (not at 95%) |
| `CLAUDE_CODE_SUBAGENT_MODEL` | haiku | Subagents use cheap model |

## Sub-Agent Parallel Workflows

From ECC's rules/common/agents.md:

- **Always use parallel Task execution** for independent operations
- Launch multiple agents concurrently with `run_in_background: true`
- Wait for results with `TaskOutput`

### When to Use Parallel Agents

- Security analysis + Performance review + Type checking
- Multiple file searches in different areas
- Independent code reviews

### Strategic Compaction

From ECC's strategic-compact skill:
- Compact after planning phase
- Compact after debugging
- Don't compact mid-implementation
- Use `/compact` at logical breakpoints

## Commands

- `/model sonnet` - Default for most work
- `/model opus` - Complex reasoning only
- `/model haiku` - Quick lookups
- `/clear` - Between unrelated tasks
- `/compact` - At logical breakpoints
- `/cost` - Check token spending
