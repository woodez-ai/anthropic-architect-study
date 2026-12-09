---
title: "Domain 2 — Claude Code Configuration & Workflows"
subtitle: "Claude Certified Architect – Foundations · Study Guide 2 · 20% of the exam (~12 questions)"
date: "Prepared December 7, 2026"
---

# What the exam tests

This domain anchors the **Code Generation with Claude Code** and **Claude Code for CI/CD** scenarios, and it also appears in **Developer Productivity**. Expect questions on:

1. **The CLAUDE.md hierarchy**: which file goes where, how files combine, and what belongs in them.
2. **Path-specific rules** (`.claude/rules/` with `paths:` frontmatter) and `@` imports.
3. **Custom slash commands and skills**: when to use each, compared with CLAUDE.md and hooks.
4. **Subagents in Claude Code** (`.claude/agents/`).
5. **Hooks**: events, matchers, exit codes, JSON decisions.
6. **Settings and permissions**: file precedence, allow/ask/deny rules, permission modes.
7. **Plan mode vs. direct execution**, and iterative refinement.
8. **Headless and CI/CD use**: `claude -p`, output formats, `--json-schema`, `--allowedTools`, `--max-turns`, and the GitHub Action.
9. **Team configuration**: what to commit and what to keep personal, MCP scopes, managed policy.

# Core concepts

## 1. CLAUDE.md: persistent project memory

CLAUDE.md is plain Markdown that Claude Code loads into context **at session start**. It holds **facts and standing guidance**: build and test commands, architecture notes, conventions and gotchas.

| Scope | Location | Shared? | Use for |
|---|---|---|---|
| **Managed policy** | macOS `/Library/Application Support/ClaudeCode/CLAUDE.md`, Linux `/etc/claude-code/CLAUDE.md`, Windows `C:\Program Files\ClaudeCode\CLAUDE.md` | Org-wide (IT-deployed) | Company-wide standards, security policy |
| **User** | `~/.claude/CLAUDE.md` | Just you, all projects | Personal preferences, such as "use pnpm" or your style |
| **Project** | `./CLAUDE.md` or `./.claude/CLAUDE.md` | **Committed**, so the whole team gets it | Build/test commands, architecture, team conventions |
| **Local** | `./CLAUDE.local.md` (gitignored) | Just you, this project | Your sandbox URLs, personal test data |
| **Subdirectory** | `packages/api/CLAUDE.md` | Committed | Rules for that part of the tree |

**How they combine:**

- Files in the working directory and **every ancestor directory** load at launch. They are **concatenated, not overridden**, ordered from the filesystem root down to the working directory, so the most specific file is read last. Within a directory, `CLAUDE.local.md` comes after `CLAUDE.md`.
- **Subdirectory CLAUDE.md files load on demand**, when Claude reads or edits files in that subdirectory. This keeps context lean in monorepos.
- **Imports:** `@docs/architecture.md` or `@~/.claude/my-prefs.md` pull other files in. Paths are relative to the importing file, with a maximum depth of 4 hops. Imports aren't expanded inside code spans or fences.
- Keep each file **concise** (target under about 200 lines). Every line costs context on every session. Use `/init` to bootstrap a CLAUDE.md, `/memory` to view and edit memory, and `/context` to see what's loaded.

::: key
**What does NOT belong in CLAUDE.md:**

- **Must-always-happen rules.** CLAUDE.md is guidance that the model usually follows, so use a **hook** or a **permission deny rule** for these.
- **Long procedures used occasionally.** Make them a **skill**, which loads only when used.
- **Secrets.**
- **Huge reference docs.** Link or import them on demand, or use path-scoped rules.
:::

::: video
**Watch**

- [Ep 10: CLAUDE.md Hierarchy & Config Rules](https://www.youtube.com/watch?v=qIee1aqSAwY&t=164s) (Peace Of Code, 31 min). *Start at 2:44; the three-level hierarchy, @import at 16:00, /memory at 27:30.*
- [Claude Code best practices (Cal Rueb, Code w/ Claude)](https://www.youtube.com/watch?v=gv0WHhKelSE) (official Anthropic channel, 25 min).
- [Rethinking Claude Code Best Practices (Lydia Hallie, Anthropic)](https://www.youtube.com/watch?v=vlfCjWuv4es) (AI Engineer, 17 min). *What to keep and drop in your setup for current models.*
:::

## 2. Path-specific rules (`.claude/rules/`)

Every `.md` file under `.claude/rules/` is discovered recursively.

- **Without** frontmatter, a rule loads at launch, like CLAUDE.md.
- **With** `paths:` frontmatter, it loads **only when Claude reads or edits a matching file**.

```markdown
---
paths:
  - "src/api/**/*.ts"
  - "src/**/*.{ts,tsx}"
---
# API rules
- Every handler validates input with zod schemas from src/api/schemas.
- Return errors as { code, message } with an HTTP status from errors.ts.
```

Use path rules when conventions differ by area: API vs. UI, tests vs. source, migrations. They beat a giant root CLAUDE.md because they load *just in time*. User-level rules live in `~/.claude/rules/`.

::: video
**Watch**

- [Ep 10: CLAUDE.md Hierarchy & Config Rules](https://www.youtube.com/watch?v=qIee1aqSAwY&t=1154s) (Peace Of Code, 31 min). *Start at 19:14; .claude/rules directory and glob patterns.*
:::

## 3. Skills and custom slash commands

**Skills** live in `.claude/skills/<name>/SKILL.md` (project), `~/.claude/skills/<name>/SKILL.md` (personal), or in plugins and managed settings.

- A skill can be invoked as `/name` by the user, or **automatically by Claude** when its `description` matches the task.
- Only the name and description sit in context until the skill is used; then the body loads (progressive disclosure).
- A skill can bundle **supporting files** (scripts, templates, references).

Custom **commands** (`.claude/commands/deploy.md`, which becomes `/deploy`) still work and have been **merged into skills**.

```markdown
---
name: fix-issue
description: Fix a GitHub issue end to end. Use when asked to fix issue #N.
argument-hint: <issue-number>
allowed-tools: Bash(gh issue view *) Bash(npm test *) Read Edit
disable-model-invocation: true     # only the user can trigger it
---
Fix GitHub issue $ARGUMENTS.
Current branch state: !`git status --short`
1. Read the issue with `gh issue view $ARGUMENTS`.
2. Write a failing test first, then fix, then run `npm test`.
```

- `$ARGUMENTS` is the full argument string. `$0`, `$1` (or `$ARGUMENTS[N]`) are positional.
- `` !`cmd` `` injects command output **before** Claude sees the prompt.
- `allowed-tools` pre-approves tools while the skill is active.
- `context: fork` runs the skill in a subagent.
- `disable-model-invocation: true` means user-only; `user-invocable: false` means Claude-only.

**Choosing the mechanism:**

| Need | Use |
|---|---|
| Facts and conventions Claude should always know | **CLAUDE.md** (or a path rule if area-specific) |
| A repeatable procedure or workflow, invoked on demand | **Skill / slash command** |
| A must-always-happen or must-never-happen rule | **Hook** or **permission rule** |
| A specialist with its own context and tool limits | **Subagent** (`.claude/agents/`) |
| An external system (DB, Jira, browser) | **MCP server** |

::: video
**Watch**

- [Ep 11: Custom Slash Commands & Skills](https://www.youtube.com/watch?v=v3tMqTmgg2Q) (Peace Of Code, 33 min). *Scopes, SKILL.md anatomy, context: fork at 18:34.*
- [Claude Skills clearly explained in under 10 minutes](https://www.youtube.com/watch?v=DB_t1v4xOfQ) (DigitalOcean, 8 min). *Building a skill from scratch.*
:::

## 4. Hooks

Hooks are **deterministic** handlers that run on lifecycle events. They are configured in settings files (`~/.claude/settings.json`, `.claude/settings.json`, `.claude/settings.local.json`, managed settings), in plugins, and in skill or subagent frontmatter.

**Key events:**

| Event | When it fires | Typical use |
|---|---|---|
| `SessionStart` | Session starts, resumes, clears or compacts | Inject context, for example today's open tickets |
| `UserPromptSubmit` | Before your prompt is processed | Add context, or block prompts that contain secrets |
| `PreToolUse` | Before a tool runs. **Can block.** | Block `rm -rf` or edits to `.env`/prod files; require a ticket ID |
| `PermissionRequest` | When a permission dialog would show | Auto-approve or deny programmatically |
| `PostToolUse` | After a tool succeeds | Run the formatter or linter after `Edit|Write`; run tests |
| `PostToolUseFailure` | After a tool fails | Log, notify |
| `Stop` / `SubagentStop` | When Claude or a subagent finishes responding | Block "done" until tests pass |
| `PreCompact` / `PostCompact` | Around context compaction | Save state or notes before compacting |
| `Notification` | Claude needs input | Desktop or Slack notification |
| `SessionEnd` | Session ends | Cleanup, logging |

The current docs list 30+ events, including `SubagentStart`, `TaskCreated`, `TaskCompleted`, `FileChanged` and `ConfigChange`. Know the core ones above well.

**Configuration shape** (event → matcher group → handlers):

```json
{
  "hooks": {
    "PostToolUse": [
      { "matcher": "Edit|Write",
        "hooks": [{ "type": "command",
                    "command": "npx prettier --write \"$(jq -r .tool_input.file_path)\"" }] }
    ],
    "PreToolUse": [
      { "matcher": "Bash",
        "hooks": [{ "type": "command",
                    "command": "${CLAUDE_PROJECT_DIR}/.claude/hooks/block-dangerous.sh" }] }
    ]
  }
}
```

- **Matcher:** an exact tool name, `Edit|Write`, or a regex such as `mcp__github__.*`. Use `*`, an empty string, or omit it to match all.
- **Handler types:** `command` (most common), `http`, `mcp_tool`, `prompt` (LLM-evaluated), `agent`.
- The hook receives **JSON on stdin** (`tool_name`, `tool_input`, `session_id`, ...).

**Exit codes and decisions:**

| Result | Effect |
|---|---|
| Exit **0** | Success. Stdout JSON (if any) is parsed for decisions. |
| Exit **2** | **Blocking error.** Stderr is fed back to Claude as the reason. Blocks on PreToolUse, UserPromptSubmit, Stop and others. |
| Any other non-zero exit | Non-blocking error. The action proceeds. |
| JSON `hookSpecificOutput.permissionDecision` | `"allow"`, `"deny"`, `"ask"` (or `"defer"`) for PreToolUse, with `permissionDecisionReason`. `updatedInput` can rewrite the tool input. |
| JSON `decision: "block"` + `reason` | Used by PostToolUse, Stop, UserPromptSubmit |
| JSON `additionalContext` | Inject context for Claude |

```bash
#!/usr/bin/env bash
# .claude/hooks/block-dangerous.sh  (PreToolUse, matcher: Bash)
cmd=$(jq -r '.tool_input.command')
if echo "$cmd" | grep -Eq 'rm -rf /|git push --force|DROP TABLE'; then
  echo "Blocked dangerous command: $cmd. Ask the user to run it manually." >&2
  exit 2
fi
exit 0
```

::: video
**Watch**

- [Ep 05: PreToolUse, PostToolUse Hooks & Task Decomposition](https://www.youtube.com/watch?v=JJBcpwpsKzk&t=346s) (Peace Of Code, 45 min). *Start at 5:46; what hooks are, PostToolUse and PreToolUse hands-on.*
- [I'm HOOKED on Claude Code Hooks: Advanced Agentic Coding](https://www.youtube.com/watch?v=J5B9UGTuNoM) (IndyDevDan, 30 min). *July 2025; the hook event list has grown since, so check the docs.*
:::

## 5. Settings, permissions and permission modes

**Settings files and precedence (highest first):**

1. **Managed** settings (IT/admin policy; can't be overridden).
2. **Command-line** arguments.
3. **Local project**: `.claude/settings.local.json` (personal, gitignored).
4. **Shared project**: `.claude/settings.json` (**committed**, team-wide).
5. **User**: `~/.claude/settings.json`.

A higher level overrides the same scalar key. **Permission lists merge** across levels.

**Permission rules** are evaluated **deny → ask → allow**, and the first match wins. A **deny can't be overridden** by an allow at any level.

```json
{
  "permissions": {
    "allow": ["Bash(npm run test *)", "Bash(npm run lint)", "Read(./src/**)"],
    "ask":   ["Bash(git push *)"],
    "deny":  ["Read(./.env)", "Read(./secrets/**)", "Bash(curl *)", "mcp__prod_db__*"],
    "defaultMode": "acceptEdits"
  }
}
```

Syntax examples:

- `Bash(npm run build)` matches an exact command; `Bash(npm run *)` is a wildcard. `Bash(ls:*)` is the older equivalent suffix form.
- `Read(./.env)` and `Edit(src/**)` use gitignore-style paths.
- `WebFetch(domain:example.com)`.
- `mcp__server__tool` or `mcp__server__*`.
- `Agent(Explore)`.
- Note: Bash wildcard patterns are **not a security boundary** on their own. Combine them with sandboxing and deny rules.

**Permission modes:**

| Mode | Behavior | Use when |
|---|---|---|
| `default` | Prompts before most edits and commands | Normal interactive work, unfamiliar repos |
| `acceptEdits` | Auto-accepts file edits (and basic file ops) in the working dir | Trusted iteration on code you'll review in the diff |
| `plan` | **Read-only** exploration; proposes a plan and makes no edits until it's approved | Complex, multi-file or risky changes; unfamiliar code |
| `auto` | A classifier reviews actions instead of prompting you | Longer autonomous runs with safety review |
| `dontAsk` | Auto-**denies** anything not pre-approved | Locked-down automation with an explicit allowlist |
| `bypassPermissions` | Skips prompts (except protected paths) | **Only** in isolated sandboxes or containers with no sensitive access |

Switch modes with **Shift+Tab** (cycling default → acceptEdits → plan), with `--permission-mode <mode>`, or with `permissions.defaultMode` in settings.

::: video
**Watch**

- [How Claude Code actually works: the agent loop, step by step](https://www.youtube.com/watch?v=XMRVjsIpCZM&t=422s) (LearnThatStack, 9 min). *Start at 7:02; permissions: who decides what runs.*
- [Beyond the basics with Claude Code](https://www.youtube.com/watch?v=tuY2ChJIx48) (official Claude channel, 47 min). *CLAUDE.md, MCP, skills, and using auto mode safely.*
:::

## 6. Plan mode vs. direct execution, and iterative refinement

- **Use plan mode** for multi-file changes, architectural decisions, unfamiliar codebases, ambiguous requirements and risky migrations. You review and correct the plan *before* any edits, which is cheap; fixing bad edits is expensive.
- **Skip plan mode** for small, well-specified changes ("rename this variable", "fix this typo", a one-function bug with a clear repro).
- **Iterative refinement loop:** explore → plan → implement → **verify** (tests, typecheck, screenshot) → commit. Give Claude a **verification target** such as a test, an expected output or a mock. That is the single biggest quality lever.
- Course-correct early: interrupt with **Esc**, use `/rewind` to go back to checkpoints, use `/clear` between unrelated tasks to avoid context pollution, and use `/compact` with instructions in long sessions.

::: video
**Watch**

- [The Explore → Plan → Code → Commit workflow in Claude Code](https://www.youtube.com/watch?v=xJQuF02NAK8) (official Claude channel, 3 min).
- [Ep 12: Plan Mode vs Execute](https://www.youtube.com/watch?v=q-n1cut5e7c&t=90s) (Peace Of Code, 51 min). *Start at 1:30; decision tree, demo build, iterative refinement patterns at 42:18.*
:::

## 7. Headless mode and CI/CD

```bash
# Non-interactive review in CI, with structured JSON output and a bounded run
claude -p "Review the diff in this PR for bugs and security issues. \
Only report issues you are confident about." \
  --output-format json \
  --json-schema "$(cat review-schema.json)" \
  --allowedTools "Read" "Grep" "Glob" "Bash(git diff *)" \
  --permission-mode dontAsk \
  --max-turns 15 \
  > review.json
jq '.structured_output.findings' review.json
```

| Flag | Purpose |
|---|---|
| `-p` / `--print` | Non-interactive: run once, print, exit (exit code 0 on success) |
| `--output-format text\|json\|stream-json` | `json` gives a result object with metadata (cost, session_id); `stream-json` streams events (needs `--verbose`) |
| `--json-schema '<schema>'` | Validated structured output in the `structured_output` field (print mode) |
| `--allowedTools` / `--disallowedTools` | Pre-approve or deny specific tools, for example `"Bash(npm test *)"` |
| `--permission-mode` | For example `dontAsk` or `acceptEdits` for unattended runs |
| `--max-turns N`, `--max-budget-usd N` | Bound the run |
| `--continue` / `--resume <id>` / `--fork-session` | Session control in scripts |
| `--append-system-prompt` | Add CI-specific instructions |
| `--bare` | Skip auto-discovery of CLAUDE.md, hooks, skills and MCP, for reproducible scripts. Note that hooks then don't run. |

**GitHub Actions:** `anthropics/claude-code-action@v1`.

- Set it up with `/install-github-app`, or manually: install the Claude GitHub App, add an `ANTHROPIC_API_KEY` secret, and copy the example workflow.
- **Interactive mode** (no `prompt` input) responds to `@claude` mentions in issues and PRs.
- **Automation mode** (with a `prompt`) runs on any event, such as `pull_request` or `schedule`.
- Pass CLI flags through `claude_args` (for example `--max-turns 10 --allowedTools ...`).
- Store the key in **repository secrets**, never in the workflow file. Declare least-privilege `permissions:` (`contents`, `pull-requests`, `issues`).
- The project's **CLAUDE.md applies in CI too**, so put review standards there.

**CI design principles:**

- Make output **machine-readable** (`--json-schema` or `--output-format json`) so the pipeline can gate on it.
- **Bound** the run (`--max-turns`, tool allowlist, `dontAsk`).
- **Least privilege.** A reviewer needs read-only access and doesn't need push.
- **Reduce noise.** Instruct it to report only high-confidence issues, give explicit review criteria, and run multiple focused passes (security, correctness, style) instead of one "find everything" pass.
- For **large-scale test generation**, run per-file or per-module jobs in parallel, each scoped and verified by actually running the tests.

::: video
**Watch**

- [Ep 13: Claude Code CI/CD Pipelines](https://www.youtube.com/watch?v=GWCnDhgH840&t=342s) (Peace Of Code, 31 min). *Start at 5:42; -p, machine-readable output, session isolation.*
- [Claude Code + GitHub Actions](https://www.youtube.com/watch?v=L_WFEgry87M) (official Anthropic channel, short demo). *May 2025.*
:::

## 8. Team configuration: what to commit

| Commit (team) | Keep personal (gitignored) |
|---|---|
| `CLAUDE.md`, `.claude/rules/`, `.claude/settings.json` | `CLAUDE.local.md`, `.claude/settings.local.json` |
| `.claude/skills/`, `.claude/commands/`, `.claude/agents/` | `~/.claude/*` user-level files |
| `.mcp.json` (project MCP servers, with `${ENV_VAR}` for secrets) | Tokens and secrets (environment, keychain) |
| Hook scripts in `.claude/hooks/` | Personal preference tweaks |

**MCP scopes in Claude Code:**

- **local** (the default; this project, only you, stored in `~/.claude.json`).
- **project** (`.mcp.json` in the repo, shared; requires approval on first use).
- **user** (all your projects).

For example: `claude mcp add --transport http --scope project github https://api.githubcopilot.com/mcp/`.

Org-wide enforcement uses **managed settings**: managed CLAUDE.md, permission deny rules, `allowManagedHooksOnly`, and an MCP allowlist.

::: video
**Watch**

- [Ep 10: CLAUDE.md Hierarchy & Config Rules](https://www.youtube.com/watch?v=qIee1aqSAwY&t=500s) (Peace Of Code, 31 min). *Start at 8:20; project-level vs. user-level config.*
- [Ep 08: MCP Servers, Config, Cline & More](https://www.youtube.com/watch?v=IVUxGTxSuH8&t=3666s) (Peace Of Code, 89 min). *Start at 1:01:06; .mcp.json vs. .claude.json, environment variables.*
:::

# Exam traps (Domain 2)

::: trap
- **Putting a hard rule in CLAUDE.md** ("never edit migrations/") when it must hold. Use `permissions.deny` (`Edit(migrations/**)`) or a PreToolUse hook.
- **A personal preference in the committed CLAUDE.md** (it forces it on the team). Use `~/.claude/CLAUDE.md` or `CLAUDE.local.md`.
- **A team-wide convention only in your user-level file.** Teammates and CI never see it, so put it in the project CLAUDE.md.
- **A giant root CLAUDE.md for a monorepo.** Use subdirectory CLAUDE.md files or path-scoped rules that load on demand.
- **A long, occasional procedure in CLAUDE.md.** Make it a skill.
- **`bypassPermissions` in CI on a runner with secrets or prod access.** Prefer `dontAsk` with an explicit allowlist, or run inside an isolated container.
- **Expecting an allow rule to override a deny.** Deny always wins.
- **Hook exit code 1 to block.** Blocking is **exit 2** (or a JSON deny). Other non-zero exits are non-blocking.
- **Parsing free text from `claude -p` in a pipeline.** Use `--output-format json` or `--json-schema`.
- **Plan mode for a one-line fix** (wasteful), or skipping it for a 30-file migration (risky).
:::

# Hands-on lab: Configure a real team repo for Claude Code

::: lab
**Goal:** about 5–6 hours. Use a real project, such as this study repo or a side project.

1. **CLAUDE.md hierarchy (45 min).** Run `/init`. Trim the result to under 100 lines: commands, architecture and conventions only. Add `CLAUDE.local.md` with a personal note and confirm it's gitignored. Add one subdirectory CLAUDE.md, then use `/context` (or `/memory`) to see when it loads.
2. **Path rule (30 min).** Add `.claude/rules/tests.md` with `paths: ["**/*.test.*"]`. Ask Claude to edit a test and a non-test file, and confirm the rule applies only to the test.
3. **Skill (45 min).** Create `.claude/skills/release-notes/SKILL.md` using `$ARGUMENTS` and a `` !`git log` `` injection. Invoke it with `/release-notes v1.2`. Then remove `disable-model-invocation` and see whether Claude invokes it automatically.
4. **Hooks (1 hr).** Add a PostToolUse formatter on `Edit|Write`. Add a PreToolUse hook that blocks reading `.env` with exit 2. Verify both, and check that Claude sees the stderr reason.
5. **Permissions (30 min).** In `.claude/settings.json`, allow `npm test`, ask on `git push`, and deny `.env`. Try to override the deny in `settings.local.json` and observe that the deny wins.
6. **Subagent (30 min).** Create `.claude/agents/reviewer.md` with read-only tools, then invoke it with `@agent-reviewer`.
7. **Headless + CI (1.5 hr).** Run `claude -p ... --output-format json --json-schema ... --max-turns 10`. Then add a GitHub Actions workflow using `anthropics/claude-code-action@v1` that reviews PRs. Pin the action to a commit SHA, declare least-privilege `permissions:`, and keep the API key in a repository secret.
:::

<div class="pagebreak"></div>

# Scenario practice questions

::: question
**Q1. (Code Generation)** A team's coding standard says "never modify files in `db/migrations/` once merged." Claude occasionally edits old migrations despite this rule being in the project CLAUDE.md. What is the most reliable fix?

1. Repeat the rule in capitals at the top of CLAUDE.md.
2. Add the rule to each developer's `~/.claude/CLAUDE.md`.
3. Move the rule into a skill.
4. Add a permission deny rule such as `Edit(db/migrations/**)` (and `Write`) in the committed `.claude/settings.json`, or a PreToolUse hook that blocks edits there.
:::

::: question
**Q2. (Code Generation)** In a monorepo, the React frontend and the Go backend have very different conventions. The root CLAUDE.md has grown to 900 lines and Claude's adherence is getting worse. What is the best restructuring?

1. Split conventions into `frontend/CLAUDE.md` and `backend/CLAUDE.md` (or path-scoped `.claude/rules/` files), keeping the root file short with only shared commands and architecture.
2. Move everything to `~/.claude/CLAUDE.md`.
3. Convert the CLAUDE.md into one large skill.
4. Use a larger model with a bigger context window.
:::

::: question
**Q3. (CI/CD)** A pipeline runs `claude -p "review this PR"` and uses a regex to find "CRITICAL" in the output to decide whether to fail the build. It's flaky. What is the best fix?

1. Ask Claude to always write "CRITICAL" in capitals.
2. Use `--output-format json` with `--json-schema` defining `findings[]` with a `severity` enum, and gate on `structured_output`.
3. Run the review three times and take the majority.
4. Raise `--max-turns`.
:::

::: question
**Q4. (CI/CD)** A security team wants Claude Code in CI to review PRs. It must not modify files, push code or call the network beyond the repo. Which configuration is most appropriate?

1. `--permission-mode bypassPermissions` to avoid prompts blocking the pipeline.
2. `--permission-mode acceptEdits` and a prompt saying "do not modify files."
3. `--permission-mode dontAsk` with `--allowedTools "Read" "Grep" "Glob" "Bash(git diff *)"`, a bounded `--max-turns`, and the API key from a repository secret.
4. Default mode, with a human approving prompts in the CI logs.
:::

::: question
**Q5. (Developer Productivity)** A developer prefers verbose explanations and Vim-style keybinding hints. They added these preferences to the repo's `CLAUDE.md`, and teammates complain. Where should these preferences go?

1. `.claude/settings.json`.
2. `~/.claude/CLAUDE.md` (all their projects) or `CLAUDE.local.md` (just this project, gitignored).
3. A path-scoped rule.
4. A managed policy file.
:::

::: question
**Q6. (Hooks)** A team wants every file Claude edits to be auto-formatted, with no reliance on Claude remembering. Which is correct?

1. Add "run prettier after edits" to CLAUDE.md.
2. A skill called `/format` that developers run manually.
3. A `PreToolUse` hook on `Bash`.
4. A `PostToolUse` hook with matcher `Edit|Write` that runs the formatter on the edited file.
:::

::: question
**Q7. (Hooks)** A PreToolUse hook script detects a forbidden command and runs `exit 1` with a message on stderr. The command still executes. Why?

1. Hooks can't block tools.
2. The matcher must be `*`.
3. Only exit code **2** (or a JSON `permissionDecision: "deny"`) blocks. Other non-zero codes are non-blocking errors.
4. Stderr is ignored. The message must go to stdout.
:::

::: question
**Q8. (Plan mode)** Which task most benefits from starting in plan mode?

1. Fix a typo in a README.
2. Rename a local variable in one function.
3. Migrate authentication across 25 files from session cookies to JWTs in an unfamiliar codebase.
4. Add a missing import that the compiler flagged.
:::

::: question
**Q9. (Skills vs. CLAUDE.md)** The team has a 60-line procedure for cutting a release (changelog, version bump, tag, notes). It is used about twice a month. Where should it live?

1. In the root CLAUDE.md so Claude always knows it.
2. As a project skill (`.claude/skills/release/SKILL.md`), invoked with `/release` and loaded only when used.
3. In each developer's user CLAUDE.md.
4. As a PreToolUse hook.
:::

::: question
**Q10. (Permissions)** `.claude/settings.json` (committed) denies `Read(./.env)`. A developer adds `"allow": ["Read(./.env)"]` to their `.claude/settings.local.json`. What happens?

1. Local settings take precedence, so `.env` can be read.
2. The settings files conflict and Claude Code refuses to start.
3. Claude asks each time.
4. The deny still applies. Deny rules are checked first and can't be overridden by allow rules at any level.
:::

::: question
**Q11. (MCP scope)** The team wants everyone to have the same GitHub and Sentry MCP servers when they open the repo, without committing tokens. What should they do?

1. Each person runs `claude mcp add` with the default local scope.
2. Put the server configs in CLAUDE.md.
3. Commit a `.mcp.json` (project scope) that references tokens with `${GITHUB_TOKEN}`-style environment variable expansion.
4. Use user scope on a shared machine.
:::

::: question
**Q12. (CI noise)** An automated PR reviewer produces many low-value nitpicks, and developers start ignoring it. What is the best first improvement?

1. Switch to a larger model.
2. Turn on `bypassPermissions` so it can fix the nitpicks itself.
3. Limit it to 3 comments per PR, chosen at random.
4. Give explicit review criteria (what counts as a bug or a security issue, and what to ignore), instruct it to report only high-confidence findings with a severity, and consider separate focused passes.
:::

<div class="pagebreak"></div>

# Answer key and explanations

::: answer
**Q1 — D.** CLAUDE.md is guidance, not enforcement. A deny rule or hook makes it deterministic, and committing it to the shared settings applies it to the whole team. A and B are still prompt-only, and B isn't shared.

**Q2 — A.** Subdirectory CLAUDE.md files and path rules load **on demand**, so context stays lean and relevant. B makes the conventions personal and unshared. C misuses skills for always-needed conventions. D is the "bigger model" distractor.

**Q3 — B.** Machine signals over prose: schema-validated structured output gives the pipeline a field to gate on. A and C still parse prose.

**Q4 — C.** Least privilege, unattended (`dontAsk` auto-denies anything not pre-approved), bounded, with secrets handled properly. A is dangerous on a runner with credentials. B is prompt-only. D can't work in CI.

**Q5 — B.** Personal preferences go in user-level or local memory, not the shared project file. `settings.json` isn't for natural-language preferences.

**Q6 — D.** A deterministic PostToolUse hook on edits. A is probabilistic. B relies on humans.

**Q7 — C.** Exit 2 is the blocking code. Exit 0 parses JSON, and other codes are non-blocking errors. Stderr is what's fed back on exit 2.

**Q8 — C.** Plan mode suits multi-file, risky changes in unfamiliar code. The others are small, well-specified edits.

**Q9 — B.** An occasional, procedural workflow is a skill, loaded only when invoked, which saves context in every other session.

**Q10 — D.** Evaluation order is deny → ask → allow, and deny can't be overridden.

**Q11 — C.** Project scope (`.mcp.json`) is shared through git, and `${VAR}` expansion keeps secrets out of the repo. A isn't shared. B isn't how MCP is configured.

**Q12 — D.** Explicit criteria and a confidence bar are the proportionate fix for precision problems. Multi-pass focused review is a known pattern. A is the model-swap distractor. C is arbitrary. B is dangerous.
:::

<div class="pagebreak"></div>

::::: cheatsheet

# Cheat sheet — Domain 2 (20%)

## CLAUDE.md
- Scopes: **Managed** (IT) → **User** `~/.claude/CLAUDE.md` → **Project** `./CLAUDE.md` or `./.claude/CLAUDE.md` (committed) → **Local** `CLAUDE.local.md` (gitignored).
- Ancestors are **concatenated** (root → cwd; most specific last). Subdirectory files load **on demand**.
- `@path` imports (relative, max depth 4). Keep files under about 200 lines. Commands: `/init`, `/memory`, `/context`.
- It holds facts and conventions. It does **not** hold invariants (use hooks or deny rules), long procedures (use skills) or secrets.

## Rules, skills, agents
- `.claude/rules/*.md` with `paths:` frontmatter load when matching files are touched.
- Skills: `.claude/skills/<name>/SKILL.md`. `/name` or automatic via `description`. `$ARGUMENTS`, `$0`. `` !`cmd` `` injection. `allowed-tools`, `disable-model-invocation`, `context: fork`. Commands are merged into skills.
- Subagents: `.claude/agents/*.md`. `name`, `description`, `tools`, `model`, `permissionMode`. Separate context; returns a summary.

## Hooks
- Key events: `SessionStart`, `UserPromptSubmit`, **`PreToolUse`** (can block), `PermissionRequest`, **`PostToolUse`**, `Stop`, `SubagentStop`, `PreCompact`, `Notification`, `SessionEnd`.
- Shape: `{"hooks":{"Event":[{"matcher":"Edit|Write","hooks":[{"type":"command","command":"..."}]}]}}`.
- **Exit 0** means OK (JSON parsed). **Exit 2** blocks (stderr goes to Claude). Other exits are non-blocking.
- JSON: `permissionDecision: allow|deny|ask`, `decision: "block"`, `additionalContext`, `updatedInput`.

## Settings and permissions
- Precedence: **Managed > CLI > Local project > Shared project > User**. Permission lists merge.
- Rules: **deny → ask → allow**, first match wins, deny is never overridden.
- Syntax: `Bash(npm run *)`, `Read(./.env)`, `WebFetch(domain:x.com)`, `mcp__srv__*`.
- Modes: `default`, `acceptEdits`, **`plan`** (read-only), `auto`, `dontAsk` (deny unless pre-approved), `bypassPermissions` (sandbox only). Shift+Tab or `--permission-mode`.

## Workflow
- Plan mode for multi-file, risky or unfamiliar work. Direct execution for small, clear edits.
- Explore → plan → implement → **verify** → commit. Give Claude a test or target. Use `/clear` between tasks, `/compact`, `/rewind`, and Esc to interrupt.

## Headless and CI
- `claude -p` · `--output-format json|stream-json` · `--json-schema` (gives `structured_output`) · `--allowedTools` · `--permission-mode dontAsk` · `--max-turns` · `--max-budget-usd` · `--resume`/`--continue`/`--fork-session` · `--bare`.
- `anthropics/claude-code-action@v1`: `@claude` mentions or a `prompt`; `claude_args`; key in secrets; least-privilege `permissions:`.

## Team config
- Commit: CLAUDE.md, rules, `settings.json`, skills, agents, hooks, `.mcp.json` (with `${VAR}`).
- Personal: `CLAUDE.local.md`, `settings.local.json`, `~/.claude/*`.
- MCP scopes: local (default) / project (`.mcp.json`) / user.

:::::
