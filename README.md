# anthropic-architect-study

Study material for the **Claude Certified Architect – Foundations (CCAR-F)** exam.

## Study guides (PDF)

| Guide | Domain | Weight |
|---|---|---|
| [00 Overview](study-guides/pdf/00-overview.pdf) | Exam format, scenario map, principles, 6-week plan | — |
| [01 Agentic Architecture](study-guides/pdf/01-agentic-architecture.pdf) | Agent loop, coordinator/subagents, hooks, escalation, sessions | 27% |
| [02 Claude Code](study-guides/pdf/02-claude-code.pdf) | CLAUDE.md, rules, skills, hooks, permissions, plan mode, CI/CD | 20% |
| [03 Prompt Engineering](study-guides/pdf/03-prompt-engineering.pdf) | Prompts, few-shot vs CoT, structured output, validation-retry, batches | 20% |
| [04 Tool Design & MCP](study-guides/pdf/04-tool-design-mcp.pdf) | Tool descriptions, errors, scoping, MCP architecture, built-in tools | 18% |
| [05 Context & Reliability](study-guides/pdf/05-context-reliability.pdf) | Context budget, caching, retries, circuit breakers, provenance | 15% |

Each domain guide has core concepts, code and config examples, exam traps, a hands-on lab, scenario practice questions with an answer key, and a one-page cheat sheet.

## Rebuilding

Sources are Markdown in `study-guides/src/`. To rebuild, you need `pandoc` and Google Chrome:

```bash
./study-guides/build.sh                    # all guides
./study-guides/build.sh 02-claude-code     # one guide
```

The official exam guide (Anthropic Partner Academy) requires a partner login and was not used directly. Compare its task statements against these guides.
