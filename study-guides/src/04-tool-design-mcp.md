---
title: "Domain 4 — Tool Design & MCP Integration"
subtitle: "Claude Certified Architect – Foundations · Study Guide 4 · 18% of the exam (~11 questions)"
date: "Prepared December 7, 2026"
---

# What the exam tests

This domain is the primary one for **Customer Support Resolution Agent** (custom MCP tools) and **Developer Productivity with Claude** (built-in tools plus MCP servers). It is also implicit wherever an agent calls tools. Expect questions on:

1. **Tool descriptions** that let Claude choose correctly between similar tools.
2. **Tool schema design**: parameters, naming, granularity, and consolidated workflow-level tools vs. thin API wrappers.
3. **Structured, actionable error responses** (`is_error`, error categories, retry guidance).
4. **Permission scoping**: read-only vs. scoped-write tools, and least privilege.
5. **Distributing tools across agents**, so no single agent carries too many tools.
6. **MCP architecture**: hosts, clients and servers; tools, resources and prompts; transports; capability negotiation.
7. **MCP server configuration** in Claude Code and the Agent SDK.
8. **Built-in tools** (Read, Write, Edit, Bash, Grep, Glob, WebFetch, WebSearch, Agent) and when to use them.
9. **Tool-response design**: token efficiency, pagination, meaningful identifiers.

# Core concepts

## 1. The tool description is the interface

Claude decides **whether** and **which** tool to call almost entirely from each tool's `name`, `description` and `input_schema`. Anthropic's guidance is to write descriptions the way you would **brief a new teammate**. It recommends **at least 3–4 sentences** for any non-trivial tool, covering:

- **What it does**, and what it **returns**.
- **When to use it**, and **when *not* to** (name the sibling tool to use instead).
- **What each parameter means**, with formats and examples.
- **Caveats and limits**: rate limits, maximum results, side effects, irreversibility.

```json
{
  "name": "orders_search",
  "description": "Search a customer's orders by customer_id, optionally filtered by status or date range. Returns up to 20 orders (order_id, date, status, total), newest first. Use this when the customer does NOT know their order ID. If you already have an order_id, use orders_get instead — it returns full line items and refund eligibility. Read-only; no side effects.",
  "input_schema": {
    "type": "object",
    "properties": {
      "customer_id": {"type": "string", "description": "Internal customer ID, e.g. C-10442 (from customers_lookup)"},
      "status": {"type": "string", "enum": ["open", "shipped", "delivered", "returned"]},
      "since": {"type": "string", "description": "ISO date YYYY-MM-DD; default 90 days ago"}
    },
    "required": ["customer_id"]
  }
}
```

::: key
**The proportionate fix for wrong tool selection is better descriptions.** When an agent confuses `get_customer` and `search_customers`, rewrite the descriptions so they are **distinct** and **cross-reference** each other. Do that **before** you add routing layers, classifiers, extra models or a pile of few-shot examples. Anthropic reports large gains from description rewrites alone, including one rewrite that cut task time by about 40%.
:::

::: video
**Watch**

- [Ep 06: Tool Descriptions & Tool Misrouting](https://www.youtube.com/watch?v=s1j1vTnCKns) (Peace Of Code, 24 min). *Description template, overlap, troubleshooting misrouting.*
:::

## 2. Tool schema and granularity

- **Workflow-level tools beat thin API wrappers.** One `schedule_meeting(attendees, duration, window)` beats `list_users` + `list_events` + `create_event`. One `get_customer_context(customer_id)` beats three separate getters. Fewer calls mean fewer errors and fewer tokens.
- **Avoid overlapping tools.** If a human engineer couldn't say which tool to use, the model can't either.
- **Namespacing:** use clear prefixes when many servers coexist, for example `asana_projects_search` and `jira_issues_search`. MCP tools appear in Claude Code as `mcp__<server>__<tool>`.
- **Unambiguous parameter names:** `user_id`, not `user`. Use `enum`s for closed sets, and give formats in descriptions.
- **Return meaningful context:**
  - Return human-readable names and semantic IDs, not bare UUIDs or MIME types.
  - Offer a `response_format: "concise" | "detailed"` parameter. Anthropic's concise example used about ⅓ of the tokens.
  - **Paginate, filter and truncate** with sensible defaults. Claude Code caps tool responses at about 25k tokens by default.
  - When you truncate, **say so** and say how to get more.
- Use **`input_examples`** on complex tools if formats are tricky (each costs about 100–200 input tokens).
- Mark tools with **MCP annotations**: `readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`. Clients can use these to decide on confirmation prompts.

::: video
**Watch**

- [Ep 06: Tool Descriptions & Tool Misrouting](https://www.youtube.com/watch?v=s1j1vTnCKns&t=886s) (Peace Of Code, 24 min). *Start at 14:46; splitting and naming tools.*
- [Ep 07: Agent Error Handling & tool_choice](https://www.youtube.com/watch?v=eZj6FtTVV58&t=1396s) (Peace Of Code, 38 min). *Start at 23:16; the tool-overload problem, tool_choice at 29:28.*
:::

## 3. Structured, actionable errors

The model reads your error and decides what to do next. Make the next step obvious.

| Bad | Good |
|---|---|
| `Error 500` | `{"error_type":"upstream_timeout","retryable":true,"message":"CRM did not respond in 10s. Retry once; if it fails again, tell the customer lookups are delayed."}` |
| `Traceback (most recent call last)...` | `{"error_type":"validation","retryable":false,"message":"order_id must look like ORD-12345; got '12345'. Ask the customer to confirm."}` |
| `Forbidden` | `{"error_type":"permission","retryable":false,"message":"Refunds over $500 require a supervisor. Use escalate_to_human."}` |
| `[]` (ambiguous empty result) | `{"results":[],"message":"No orders in the last 90 days. Try a wider 'since' date."}` |

**Error categories:**

- **Transient** (timeouts, 429, 5xx): retryable with backoff, ideally *inside the tool or the client layer* so the model sees only the final outcome.
- **Validation** (bad input): not retryable as-is. Tell the model what to fix.
- **Permission or policy:** not retryable. Point to the correct path (escalate).
- **Not found / empty:** not an error. Return an explicit message.

**Mechanics:**

- In the Messages API, return a `tool_result` with `"is_error": true` and an instructive message.
- In MCP, return a `CallToolResult` with `isError: true`. FastMCP does this when the tool raises.
- **Never** swallow errors or return fake success.
- **Decide who owns retries.** Transient retries belong in the tool or client layer. Semantic retries belong to the orchestrator. Don't stack them.
- In multi-agent systems, **propagate** structured errors upward, so the coordinator can decide to retry, reroute, degrade or escalate. Include the failing subagent, the tool and partial results.

::: video
**Watch**

- [Ep 07: Agent Error Handling & tool_choice](https://www.youtube.com/watch?v=eZj6FtTVV58&t=200s) (Peace Of Code, 38 min). *Start at 3:20; isError, four categories of tool failure, structured error metadata.*
- [Ep 19: Subagent Error Propagation & Context Management](https://www.youtube.com/watch?v=MqnElZw6NYk&t=368s) (Peace Of Code, 42 min). *Start at 6:08; vague vs. structured errors.*
:::

## 4. Permission scoping and least privilege

- Split tools by risk: `orders_get` (read) vs. `refund_issue` (write, capped) vs. no tool at all for account deletion (human only).
- **Scope credentials at the server.** The MCP server for analytics connects with a **read-only DB role**; the agent never gets a general `run_sql`.
- **Enforce at the tool or server, not in the prompt.** For example: the refund tool rejects amounts over the limit; the server checks that the session is verified; a PreToolUse hook or permission rule denies dangerous calls.
- In Claude Code and the SDK:
  - `allowedTools` and allow rules **pre-approve** tools.
  - `disallowedTools` and deny rules **block** them. Denying a bare tool name removes it from context entirely.
  - Per-subagent `tools:` lists restrict each specialist.
  - `mcp__server__*` patterns scope whole servers.
- **Indirect prompt injection.** Tool results (web pages, emails, tickets) are *untrusted data*. Keep them in `tool_result` blocks, and don't give an agent that reads untrusted content high-privilege write tools without a gate.

::: video
**Watch**

- [Ep 07: Agent Error Handling & tool_choice](https://www.youtube.com/watch?v=eZj6FtTVV58&t=1702s) (Peace Of Code, 38 min). *Start at 28:22; scoped access example.*
- [Ep 02: Multi-Agent Systems & Coordinator Patterns](https://www.youtube.com/watch?v=ejPWvBcc_DU&t=932s) (Peace Of Code, 32 min). *Start at 15:32; per-subagent tool permission matrix.*
:::

## 5. Distributing tools across agents

- **Too many tools degrades selection** and burns context on tool definitions. A few dozen overlapping tools on one agent is a classic failure.
- **Split by specialty:** a billing subagent with billing tools, a shipping subagent with shipping tools, and a coordinator with routing plus delegation.
- Alternatively, use **deferred loading or tool search**, so tool definitions load on demand (for example `defer_loading` on large tool catalogs).
- Give each subagent **only** the tools its task requires: smaller surface, better selection, safer.

::: video
**Watch**

- [Tool, skill, or subagent? Decomposing an agent that outgrew its prompt](https://www.youtube.com/watch?v=mWvtOHlZM-I) (official Claude channel, 45 min). *Decision framework for where logic belongs.*
- [Ep 07: Agent Error Handling & tool_choice](https://www.youtube.com/watch?v=eZj6FtTVV58&t=1396s) (Peace Of Code, 38 min). *Start at 23:16; why one agent with too many tools misroutes.*
:::

## 6. MCP architecture

| Concept | What it is |
|---|---|
| **Host** | The AI application (Claude Code, Claude Desktop, your Agent SDK app) |
| **Client** | A connection manager inside the host; **one client per server** |
| **Server** | A program that exposes capabilities, such as a CRM, GitHub or a database |
| **Tools** | *Model-controlled* actions with input schemas (the model decides to call them) |
| **Resources** | *Application-controlled* data addressable by URI (files, records) that the host can attach as context |
| **Prompts** | *User-controlled* templates (often surfaced as slash commands) |
| **Transports** | **stdio** (a local subprocess); **Streamable HTTP** (remote; recommended); SSE (legacy and deprecated) |
| **Lifecycle** | `initialize` handshake → **capability negotiation** (which features each side supports) → `tools/list`, `tools/call`, `resources/read`... |
| **Protocol** | JSON-RPC 2.0 messages |

**Choosing a transport:** stdio suits a local tool tied to the developer's machine, such as a filesystem or local git. HTTP suits a shared remote service with auth (OAuth or headers), such as a company CRM.

**Minimal MCP server (Python SDK, FastMCP):**

```python
# crm_server.py  — run inside a venv: pip install mcp
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("crm")

@mcp.tool()
def customers_lookup(email: str) -> dict:
    """Find a customer by email. Returns customer_id, name, tier and verified status.
    Use this first when a customer contacts support; other tools need customer_id.
    Read-only."""
    row = db_readonly.fetch_customer(email)
    if row is None:
        return {"found": False, "message": "No customer with that email. Ask for the "
                "email used at checkout."}
    return {"found": True, **row}

if __name__ == "__main__":
    mcp.run()          # stdio transport by default
```

**Configure it:**

```bash
# Claude Code: stdio server, shared with the team via .mcp.json
claude mcp add --transport stdio --scope project crm -- python crm_server.py
# Remote HTTP server with auth header from env
claude mcp add --transport http --scope project billing https://mcp.example.com/mcp \
  --header "Authorization: Bearer ${BILLING_TOKEN}"
```

```json
// .mcp.json (committed; secrets via env-var expansion)
{ "mcpServers": {
    "crm":     { "type": "stdio", "command": "python", "args": ["crm_server.py"],
                 "env": { "CRM_DSN": "${CRM_READONLY_DSN}" } },
    "billing": { "type": "http", "url": "https://mcp.example.com/mcp",
                 "headers": { "Authorization": "Bearer ${BILLING_TOKEN}" } } } }
```

- In the **Agent SDK**: `mcp_servers={"crm": {"type": "stdio", "command": "python", "args": ["crm_server.py"]}}`, or in-process with `create_sdk_mcp_server(...)`. Allow tools with `allowed_tools=["mcp__crm__customers_lookup"]`.
- **Claude Code scopes:** local (the default; private to you in this project), **project** (`.mcp.json`, shared; approval required), user (all projects).

::: video
**Watch**

- [MCP 201 (David Soria Parra, Code w/ Claude)](https://www.youtube.com/watch?v=HNzH5Us1Rvg) (official Anthropic channel, 26 min). *From MCP's co-creator.*
- [Building with MCP and the Claude API](https://www.youtube.com/watch?v=aZLr962R6Ag&t=860s) (official Anthropic channel, 25 min). *Start at 14:20; best practices for managing context and tools.*
- [Ep 08: MCP Servers, Config, Cline & More](https://www.youtube.com/watch?v=IVUxGTxSuH8&t=516s) (Peace Of Code, 89 min). *Start at 8:36; architecture, MCP Inspector, .mcp.json, resources.*
:::

## 7. Built-in tools (Claude Code / Agent SDK)

| Tool | Purpose | Notes |
|---|---|---|
| **Read** | Read a file (text, images, PDFs, notebooks) | Prefer it over `cat` through Bash |
| **Write** | Create or overwrite a file | |
| **Edit** | Exact string replacement in a file | Must read the file first; `old_string` must be unique |
| **Glob** | Find files by name pattern (`**/*.ts`) | Fast discovery of structure |
| **Grep** | Search file contents (ripgrep) | Find symbols and usages: just-in-time context |
| **Bash** | Run shell commands | The most powerful and the riskiest, so scope it with permission rules |
| **WebFetch / WebSearch** | Fetch a URL or search the web | Scope by domain |
| **Agent** (alias Task) | Start a subagent | Context isolation |

**Exploring an unfamiliar codebase** (Developer Productivity scenario): start with **Glob** for structure and **Grep** for entry points and symbols, then **Read** the specific files. Load context **just in time** rather than reading everything. Delegate broad searches to a read-only **Explore** subagent that returns a summary. Use **CLAUDE.md** for the facts every session needs.

::: video
**Watch**

- [Ep 09: Claude Built-in Tools Explained](https://www.youtube.com/watch?v=eh-xxQpfBBY) (Peace Of Code, 35 min). *Grep vs. Glob, Read/Write/Edit, the Edit fallback.*
:::

# Exam traps (Domain 4)

::: trap
- **Adding a routing model or classifier** when the root cause is vague, overlapping tool descriptions.
- **Adding few-shot examples to the system prompt** to fix tool confusion. That might help, but better descriptions are the cleaner, cheaper fix.
- **Thin CRUD wrappers** (`get_user`, `get_orders`, `get_tickets`) instead of a workflow-level `get_customer_context`.
- **Returning raw stack traces or bare error codes.** Return a category, whether it's retryable, and what to do next.
- **Returning empty results indistinguishable from failures.**
- **A general `execute_sql` tool with write access** for an analytics assistant. Scope it to read-only (a read-only DB role, or a specific query tool).
- **50 tools on one agent.** Distribute them across specialists, or use deferred loading.
- **Hard-coding secrets in `.mcp.json`.** Use `${ENV_VAR}` expansion.
- **SSE for new remote servers.** Use Streamable HTTP. **stdio for a shared team service.** Use HTTP.
- **Confusing tools, resources and prompts.** Tools are model-controlled, resources are app-controlled, prompts are user-controlled.
:::

# Hands-on lab: A scoped, well-described MCP server

::: lab
**Goal:** about 4–5 hours. Build a support MCP server over SQLite.

1. **Data (30 min).** A SQLite DB with `customers`, `orders` and `tickets`, plus a read-only connection and a separate write connection.
2. **Tools (1.5 hr).**
   - `customers_lookup` (read).
   - `orders_search` and `orders_get` (read; deliberately similar, so you can test the descriptions).
   - `refund_issue` (write; capped at $500; requires `verified=true`).
   - `escalate_to_human` (write; creates a ticket with a summary).
   - Add MCP annotations (`readOnlyHint`, `destructiveHint`).
3. **Description A/B (1 hr).** Start with one-line descriptions. Run 15 test prompts and log wrong-tool choices. Rewrite the descriptions with when-to-use, when-not-to and cross-references, rerun, and compare.
4. **Errors (45 min).** Make every failure return a structured error (`error_type`, `retryable`, `message` with the next step). Simulate a timeout, a bad ID and an over-limit refund, then check how the agent recovers in each case.
5. **Wire it up (45 min).** Add it to Claude Code with `claude mcp add --scope project` (verify `.mcp.json` uses `${VAR}` for the DSN). Then connect it from an Agent SDK script with `allowed_tools` limited to the read tools for a "research" subagent.
6. **Write down:** which rules you enforced in the server vs. in descriptions, and why.
:::

<div class="pagebreak"></div>

# Scenario practice questions

::: question
**Q1. (Customer Support)** An agent has `get_customer` (by ID) and `search_customers` (by name or email). It often calls `get_customer` with an email address and fails. What is the best first fix?

1. Add a routing classifier that chooses the tool before Claude runs.
2. Add 10 few-shot examples to the system prompt.
3. Rewrite both tool descriptions to state clearly what each takes and returns, when to use each, and that email lookups must use `search_customers`. Make the parameter names explicit (`customer_id`).
4. Merge both tools into one tool that accepts any string.
:::

::: question
**Q2. (Customer Support)** When the CRM times out, the tool returns `"Error"`. The agent then tells customers their account doesn't exist. What is the best fix?

1. Add "if you see Error, don't assume the account is missing" to the system prompt.
2. Remove the CRM tool.
3. Raise the tool timeout to 5 minutes.
4. Return a structured error (`error_type: "upstream_timeout"`, `retryable: true`, plus guidance on what to tell the customer) with `is_error: true`. Retry transient failures once inside the tool.
:::

::: question
**Q3. (Developer Productivity)** An analytics assistant needs to answer questions from the production database. The current design exposes `execute_sql(query)` with the app's read-write credentials. What is the best redesign?

1. Keep it, and add "only run SELECT statements" to the tool description.
2. Connect the MCP server with a read-only database role (or expose purpose-built read-only query tools), so writes are impossible regardless of what the model generates.
3. Add a PostToolUse hook that logs all queries.
4. Ask users to review each query.
:::

::: question
**Q4. (Tool design)** To schedule a meeting, an agent currently calls `list_users`, then `get_calendar` for each attendee, then `find_free_slots`, then `create_event`. It is often slow and makes errors. What is the best improvement?

1. Provide a single workflow-level tool `schedule_meeting(attendees, duration, window)` that does the orchestration in code and returns the booked slot or the conflicts.
2. Add extended thinking.
3. Give the agent a larger `max_turns`.
4. Run the tool calls in parallel subagents.
:::

::: question
**Q5. (Multi-agent tools)** A single support agent has 48 tools across billing, shipping, returns, accounts and marketing, and tool-selection accuracy is poor. What is the best architectural change?

1. Add more detail to the system prompt about which tool to use.
2. Use a larger model.
3. Distribute the tools across specialist subagents (billing, shipping, returns, account) with a coordinator that routes and delegates, giving each subagent only its own tools.
4. Merge everything into 5 generic tools with a `type` parameter.
:::

::: question
**Q6. (MCP architecture)** A team wants to expose its internal ticketing system so that every engineer's Claude Code, and a hosted support agent, can use it with SSO-based auth. Which setup fits best?

1. A stdio MCP server that each engineer runs locally with a shared admin token.
2. Paste ticket exports into CLAUDE.md.
3. An SSE server with the token hard-coded in `.mcp.json`.
4. A remote MCP server over Streamable HTTP with OAuth or header-based auth, registered in a committed `.mcp.json` with `${VAR}` expansion for credentials.
:::

::: question
**Q7. (MCP concepts)** Which statement correctly describes MCP primitives?

1. Tools are user-controlled templates; prompts are model-controlled actions.
2. Tools are model-invoked actions with input schemas; resources are application-controlled data identified by URIs; prompts are user-invoked templates.
3. Resources are executable functions; tools are static data.
4. All three are interchangeable names for functions.
:::

::: question
**Q8. (Tool responses)** A `search_logs` tool returns full raw log lines, often more than 40k tokens. The agent's context fills up and it loses track of the task. What is the best fix?

1. Raise the context window.
2. Tell the agent to read logs faster.
3. Redesign the tool response: filter server-side, paginate, return concise summaries or matched excerpts by default (with a `response_format: "detailed"` option), and say when results are truncated.
4. Use batches.
:::

::: question
**Q9. (Developer Productivity)** An engineer asks Claude Code to explain how authentication works in a 2-million-line codebase it has never seen. What is the most effective approach?

1. Read every file into context first.
2. Use Glob and Grep to locate auth entry points, Read only the relevant files (or delegate the search to an Explore subagent that returns a summary), and build understanding just in time.
3. Ask the engineer to paste the files.
4. Use plan mode, which reads the whole repository automatically.
:::

::: question
**Q10. (Security)** An email-triage agent reads incoming customer emails and also has a `send_wire_transfer` tool. What is the main risk, and what is the best mitigation?

1. Hallucination. Mitigate with a lower temperature.
2. Context overflow. Use caching.
3. Rate limits. Use backoff.
4. Indirect prompt injection from untrusted email content. Remove the high-privilege tool from this agent (or gate it behind human approval and a deterministic policy check), keeping untrusted content and privileged actions separate.
:::

::: question
**Q11. (Multiple response: choose TWO)** Which two elements most improve a tool description's usefulness to Claude?

1. When to use the tool and when to use a named alternative instead.
2. The internal Git commit hash of the tool's implementation.
3. The parameter formats with examples, and what the tool returns.
4. The marketing name of the product.
5. The author's name.
:::

<div class="pagebreak"></div>

# Answer key and explanations

::: answer
**Q1 — C.** Wrong tool selection is a description problem first. Distinct, cross-referencing descriptions and explicit parameter names are the proportionate fix. A adds machinery. B might help but is heavier and less targeted. D creates an ambiguous tool.

**Q2 — D.** Structured, categorized errors tell the model what happened and what to do next, and transient retries belong inside the tool. A is a prompt patch. C hurts the user experience.

**Q3 — B.** Enforce least privilege at the credential or server level, so a write is *impossible* rather than discouraged. A is prompt-only. C detects but doesn't prevent. D doesn't scale.

**Q4 — A.** Workflow-level tools beat thin API wrappers: deterministic orchestration in code, fewer calls, fewer errors.

**Q5 — C.** Too many tools degrades selection. Splitting tools across specialists (or loading them on demand) fixes the root cause. D creates vague, overlapping tools.

**Q6 — D.** A shared remote service means HTTP transport, proper auth and a committed config with env-var secrets. A and C leak or share credentials. SSE is deprecated.

**Q7 — B.** Tools are model-controlled, resources are application-controlled (URIs), and prompts are user-controlled templates.

**Q8 — C.** Token-efficient tool responses: filter, paginate, keep them concise by default and flag truncation. A is the bigger-window distractor.

**Q9 — B.** Just-in-time exploration with Glob/Grep/Read, plus a subagent for broad searches. A causes context rot and won't fit. D is wrong because plan mode doesn't read everything.

**Q10 — D.** Untrusted content plus privileged actions is the classic injection risk. Separate them, or gate the action deterministically with human approval.

**Q11 — A and C.** When and when not to use the tool, and its inputs and outputs. The rest is noise that wastes tokens.
:::

<div class="pagebreak"></div>

::::: cheatsheet

# Cheat sheet — Domain 4 (18%)

## Descriptions (the interface)
- 3–4+ sentences: what it does and returns; **when to use it and when not to** (name the sibling); parameter formats and examples; limits and side effects.
- Wrong tool choice: **rewrite the descriptions first**, before routers, extra models or few-shot piles.
- Unambiguous parameters (`customer_id`), `enum`s, namespaced names (`service_resource_action`). MCP tools appear as `mcp__srv__tool`.

## Schema and granularity
- **Workflow-level tools** (`schedule_meeting`, `get_customer_context`) over thin CRUD wrappers. No overlapping tools.
- Responses: semantic names (not UUIDs), `response_format` concise/detailed, paginate/filter/truncate, and **say when truncated** (Claude Code caps at about 25k tokens).
- Annotations: `readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`.

## Errors
- Structured: `error_type`, `retryable`, `message` with the next step. Send `is_error: true` (API) or `isError: true` (MCP).
- Transient errors retry **inside the tool or client**. Validation errors: tell the model what to fix. Permission errors: point to escalation. Empty results are not errors, so say so.
- One retry owner. Propagate errors upward with context in multi-agent systems. Never fake success.

## Permissions
- Split read from write. Cap the writes. Leave dangerous actions out (human only).
- Scope **credentials at the server** (a read-only DB role). Enforce in the tool, server or hook, not in the prompt.
- Untrusted tool output (web pages, email) means **injection risk**. Keep it away from privileged tools or gate those tools.

## Distribution
- Too many tools means poor selection and wasted context. Use **specialist subagents with only their own tools**, or deferred loading and tool search.

## MCP
- Host → **client (1 per server)** → server. JSON-RPC 2.0. `initialize` plus **capability negotiation**.
- **Tools** are model-controlled. **Resources** are app-controlled (URIs). **Prompts** are user-controlled templates.
- Transports: **stdio** (local) / **Streamable HTTP** (remote, recommended) / SSE (deprecated).
- Claude Code: `claude mcp add --transport http|stdio --scope local|project|user`. `.mcp.json` with `${VAR}`. Project servers need approval.
- SDK: `mcp_servers={...}`, `create_sdk_mcp_server`, `@tool`, `allowed_tools=["mcp__srv__tool"]`.

## Built-in tools
- Read, Write, Edit (unique `old_string`), Glob (find files), Grep (search contents), Bash (scope it!), WebFetch, WebSearch, Agent/Task.
- Unfamiliar codebase: Glob → Grep → Read just in time, plus an Explore subagent for broad searches.

:::::
