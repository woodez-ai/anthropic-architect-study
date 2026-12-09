---
title: "Domain 1 — Agentic Architecture & Orchestration"
subtitle: "Claude Certified Architect – Foundations · Study Guide 1 · 27% of the exam (~16 questions)"
date: "Prepared December 7, 2026"
---

# What the exam tests

This is the heaviest domain. It also anchors the **Multi-Agent Research System** and **Customer Support Resolution Agent** scenarios. Based on the public sources, expect questions on:

1. **The agent loop**: how a tool-using agent runs, and what correctly ends it.
2. **Workflows vs. agents**: when a fixed pipeline beats an autonomous agent, and the five workflow patterns.
3. **Coordinator–subagent designs**: what the coordinator owns, what subagents own, and how results flow back.
4. **Passing context to subagents**: subagents start with a blank slate, so the coordinator must brief them fully.
5. **Task decomposition**: splitting ambiguous work into scoped, verifiable subtasks and scaling effort to the job.
6. **Enforcing workflow rules with hooks** and with programmatic prerequisites, as opposed to prompt instructions.
7. **Bounded loops and escalation**: limits, termination conditions, human handoff.
8. **Sessions**: when to resume, fork or start fresh.
9. **Narrow write surfaces and least privilege** for agents that take actions.

# Core concepts

## 1. The agentic loop

An agent is a model using tools in a loop, steered by feedback from its environment. With the raw Messages API, **you** write the loop:

1. Send `messages` + `tools`.
2. Inspect `response.stop_reason`.
3. If it is `"tool_use"`, run every `tool_use` block. Append the assistant message **unchanged**, then a user message containing one `tool_result` per `tool_use_id`. Go back to step 1.
4. If it is `"end_turn"`, you are done; return the final text.
5. Handle the other stop reasons explicitly:

| `stop_reason` | Meaning | Correct handling |
|---|---|---|
| `end_turn` | Model finished naturally | Stop looping and return the result |
| `tool_use` | Model wants client tools run | Run the tools, send `tool_result`s, continue |
| `max_tokens` | Output truncated at your `max_tokens` | Raise `max_tokens` or continue. An incomplete `tool_use` block means retry with a higher limit. |
| `stop_sequence` | A custom stop sequence fired | Read `response.stop_sequence` and branch |
| `pause_turn` | A server-tool loop (web search, etc.) hit its iteration limit | Append the response as the assistant turn and resend **without** a new user message |
| `refusal` | Safety classifier declined (HTTP 200, not an error) | Don't blindly retry. Surface it, or rephrase and route as policy allows. |
| `model_context_window_exceeded` | Hit the context window before `max_tokens` | Treat it as truncation. Compact the context or summarize, then continue. |

::: key
**The canonical termination signal is `stop_reason`.** The exam treats these as anti-patterns:

- Parsing the model's text for "done".
- Stopping when the response contains any text block. Claude often writes text *and* calls a tool in one turn.
- Relying on an arbitrary iteration count as the *main* stop condition.

Iteration and budget caps are still correct as a **safety backstop** against runaway loops. They just aren't the mechanism that defines "done".
:::

::: video
**Watch**

- [Claude Certified Architect Full Course Ep 01: Agentic Loops & stop_reason](https://www.youtube.com/watch?v=ldqOnljDINc&t=1142s) (Peace Of Code, 49 min). *Start at 19:02; loop lifecycle, stop_reason, and the three exam anti-patterns at 44:34.*
- [How Claude Code actually works: the agent loop, step by step](https://www.youtube.com/watch?v=XMRVjsIpCZM) (LearnThatStack, 9 min). *One prompt traced through the loop.*
:::

## 2. Workflows vs. agents (Anthropic's "Building effective agents")

- **Workflow**: LLM calls and tools orchestrated through *predefined code paths*. It is predictable, cheap and testable.
- **Agent**: the LLM *dynamically directs* its own process and tool use. It is flexible, but costs more, has higher latency, and errors compound.
- **Rule:** start with the simplest thing that works. Often that is a single well-prompted call with retrieval and examples. Add agentic complexity only when it measurably improves outcomes.

| Pattern | Shape | Use when |
|---|---|---|
| **Prompt chaining** | A → gate → B → C | The task splits cleanly into fixed steps. Trades latency for accuracy. Gates are programmatic checks between steps. |
| **Routing** | Classify → specialized handler | Inputs fall into distinct categories, such as refund vs. technical. Easy cases can go to a smaller model. |
| **Parallelization** | *Sectioning* (independent subtasks) or *voting* (same task N times) | Speed through independence, or confidence through consensus, for example several reviewers for vulnerabilities |
| **Orchestrator–workers** | A central LLM decomposes **dynamically** and delegates | You can't predict the subtasks in advance (research, multi-file changes) |
| **Evaluator–optimizer** | Generator ↔ evaluator loop | Clear evaluation criteria exist and iteration measurably helps (translation, search refinement) |

Udacity's write-up also names topologies: **sequential**, **parallel** and **hub-and-spoke**. Hub-and-spoke is the coordinator–subagent model, where all communication goes through the hub.

::: video
**Watch**

- [How We Build Effective Agents (Barry Zhang, Anthropic)](https://www.youtube.com/watch?v=D7_ipDqhtwk) (AI Engineer, 15 min). *The talk version of "Building effective agents".*
- [Lessons from building agents on the Claude Platform](https://www.youtube.com/watch?v=8Aoq6mJeAXI&t=290s) (official Claude channel, 16 min). *Start at 4:50; dynamic workflows and multi-agent harnesses.*
:::

## 3. Coordinator–subagent architecture

**Coordinator (lead/orchestrator) responsibilities**

- Understand the request and plan the decomposition.
- Decide how many subagents to start and what each one does (effort scaling).
- Write a **complete task brief** for each subagent.
- Run independent subagents **in parallel**.
- Aggregate, deduplicate, resolve conflicts and synthesize.
- Decide whether more work is needed, then terminate.
- Own the final output quality, including citations and provenance.

**Subagent responsibilities**

- Do one scoped task in a **fresh, isolated context window**.
- Use only the tools scoped to that task.
- Return a **condensed** result. Anthropic suggests a 1–2k-token summary in an agreed format, not a raw transcript.

**Why subagents help.** They give *context isolation*: a long exploration doesn't pollute the lead's context. They allow *parallelism*, and *specialization* through a focused prompt and toolset. They also allow cheaper models for leaf work.

**Why they hurt.** Anthropic measured multi-agent systems at roughly **15× the tokens of chat**, against about 4× for a single agent. They also add coordination overhead, and they handle tightly coupled work poorly. They are a poor fit for tasks that need *shared context* or have many interdependencies, which describes most coding tasks. They are a strong fit for breadth-first, parallelizable research.

::: key
**Subagents do not see the parent conversation.** A subagent's context is its own system prompt, the task message the coordinator wrote, and, in Claude Code, CLAUDE.md and a git status snapshot. If the user said "only use sources after 2024" in turn 3, the subagent won't know unless the coordinator **puts it in the brief**. A classic exam scenario: "subagents return results that ignore user constraints". The fix is explicit context passing in the delegation message, not a bigger model.
:::

### The subagent brief: four required elements

From Anthropic's multi-agent research system. Vague briefs led to duplicated and misdirected work.

1. **Objective**: the specific question or task, and why it matters.
2. **Output format**: the structure to return, for example JSON with `claims[]`, `sources[]` and `confidence`.
3. **Tool and source guidance**: which tools to use and which sources to prefer or avoid.
4. **Boundaries**: what is out of scope, which other subagents cover which parts, time and tool budgets, and when to stop.

### Effort scaling

Put explicit rules in the coordinator prompt. Early systems started 50 subagents for trivial queries.

| Query type | Suggested effort |
|---|---|
| Simple fact-finding | 1 agent, 3–10 tool calls |
| Direct comparison | 2–4 subagents, 10–15 calls each |
| Complex open-ended research | 10+ subagents with clearly divided responsibilities |

### Passing results back

- Ask for **structured, condensed** returns. Raw dumps waste the coordinator's context.
- For large artifacts such as code or long reports, subagents can **write to the filesystem and return a reference** (a path or ID). This avoids a lossy "game of telephone" through the coordinator.
- Keep **provenance**: every claim carries its source, so the synthesis step can cite and resolve conflicts.

::: video
**Watch**

- [Ep 02: Multi-Agent Systems & Coordinator Patterns](https://www.youtube.com/watch?v=ejPWvBcc_DU&t=234s) (Peace Of Code, 32 min). *Start at 3:54; hub-and-spoke, coordinator responsibilities, "subagents have no context" at 22:44.*
- [Ep 03: Subagent Context Passing & Session Management](https://www.youtube.com/watch?v=a2N6vKdQUfE&t=84s) (Peace Of Code, 33 min). *Start at 1:24; briefing a blank-slate subagent, structured findings.*
- [Claude Architect: Multi-Agent Orchestration](https://www.youtube.com/watch?v=vRYBG_R8JAI) (ExamPro, 2 h 9 min). *Deep dive on coordinator patterns, ported to the Agent SDK.*
:::

## 4. Task decomposition

A good decomposition produces subtasks that are:

- **Independent**, so they can run in parallel; otherwise sequence them explicitly.
- **Verifiable**, each with a success criterion ("returns ≥3 primary sources with dates").
- **Non-overlapping**. State the boundaries to avoid duplicated work.
- **Right-sized**: not so small that coordination overhead dominates, and not so large that a subagent's context overflows.
- **Reversible** where they mutate state, with a rollback path or a dry run first.

Ambiguous requests should be **clarified or decomposed** before any action. A support agent faced with "fix my account" should identify which account and which issue before it calls write tools.

::: video
**Watch**

- [Ep 05: PreToolUse, PostToolUse Hooks & Task Decomposition](https://www.youtube.com/watch?v=JJBcpwpsKzk&t=2222s) (Peace Of Code, 45 min). *Start at 37:02; prompt chaining vs. dynamic decomposition.*
- [CMU AI Agents 2026, Lecture 5: Planning, Task Decomposition, and Multi-Agent Coordination](https://www.youtube.com/watch?v=S8v-dR4s29M) (Graham Neubig (CMU), 75 min). *University lecture; broader than the exam.*
:::

## 5. Guardrails: hooks and programmatic enforcement

The core exam idea: **prompts are probabilistic, code is deterministic.**

| Requirement | Weak (prompt-only) | Strong (enforced) |
|---|---|---|
| Verify customer before refund | "Always verify identity first" in the system prompt | The `issue_refund` tool checks a `verified_session` flag server-side, **or** a PreToolUse hook denies `issue_refund` unless `verify_identity` succeeded this session |
| Never run destructive SQL | "Don't run DELETE" | A read-only DB role, a narrower tool (`run_select_query`), or a PreToolUse hook that rejects non-SELECT statements |
| Refunds over $500 need a human | "Escalate large refunds" | The tool rejects amounts over the threshold with a structured error that routes to the `escalate_to_human` tool |
| Format code after every edit | "Remember to run prettier" | A PostToolUse hook on `Edit|Write` runs the formatter |

**Hook events most relevant here** (Agent SDK and Claude Code): `PreToolUse` can allow, deny, ask, or modify the input. `PostToolUse` can validate results or add context. `UserPromptSubmit` and `Stop` can block "done" until a check passes. `SubagentStart` and `SubagentStop` cover subagent lifecycle. `PreCompact` lets you save state before compaction.

**Narrow write surfaces.** Give each agent the *least* capability it needs:

- A research subagent gets read-only tools.
- An action agent can *draft* an email but not *send* it.
- Writes go through one tool that validates and logs.

::: video
**Watch**

- [Ep 05: PreToolUse, PostToolUse Hooks & Task Decomposition](https://www.youtube.com/watch?v=JJBcpwpsKzk&t=90s) (Peace Of Code, 45 min). *Start at 1:30; why prompts fail, hooks hands-on, prerequisite gates at 22:18.*
:::

## 6. Bounded loops, escalation and human-in-the-loop

- **Bounds:** max turns (`max_turns` in the SDK, `--max-turns` in the CLI), a budget cap (`max_budget_usd`), wall-clock timeouts and per-subagent tool-call budgets.
- **Escalate** when:
  - the action is **irreversible or high-value**;
  - a policy threshold is crossed;
  - the request is **ambiguous** after one clarification attempt;
  - the customer explicitly asks for a human;
  - repeated tool failures occur;
  - safety or legal content appears.
- **Make escalation a tool** (`escalate_to_human(reason, summary, customer_id)`) so it is structured, auditable and testable. A handoff should include a **summary** so the human doesn't have to re-read the transcript.
- Don't rely on the model's self-reported "confidence score" as the *only* escalation trigger. It is not calibrated. Prefer **observable conditions** such as policy thresholds, failed verifications, error counts and explicit requests.

::: video
**Watch**

- [Ep 18: Why AI Agents Forget (Context Engineering)](https://www.youtube.com/watch?v=7kaJdZ7veDs&t=1636s) (Peace Of Code, 43 min). *Start at 27:16; when to escalate, when not to, and the escalation decision framework.*
- [Ep 20: When AI Needs a Human](https://www.youtube.com/watch?v=tsIxzFg76Nw&t=1236s) (Peace Of Code, 51 min). *Start at 20:36; handoff triggers and two exam anti-patterns.*
:::

## 7. Sessions: resume, fork or start fresh

| Situation | Choose | Why |
|---|---|---|
| Continue the same task later with full history | **Resume** (`resume=<session_id>`, `claude --resume`, `--continue`) | Keeps the established context and decisions |
| Explore an alternative approach without polluting the original | **Fork** (`fork_session=True` with `resume`, `--fork-session`) | New session ID, branched from shared history. The original stays intact. |
| Context is polluted, wrong or bloated, or it's a new unrelated task | **Fresh session** (optionally seeded with a written summary or notes file) | Stale context and context rot hurt more than they help |
| Long task nearing context limits | **Compact**, or start fresh from a structured progress file | Keeps the essentials and drops the noise |

::: video
**Watch**

- [Ep 03: Subagent Context Passing & Session Management](https://www.youtube.com/watch?v=a2N6vKdQUfE&t=1104s) (Peace Of Code, 33 min). *Start at 18:24; --resume, parallel exploration (forking), when to start fresh.*
:::

## 8. Evaluating agents

- Start small: about **20 realistic queries** surface most big problems early.
- Use an **LLM-as-judge with a rubric**: factual accuracy, citation accuracy, completeness, source quality and tool efficiency. A single call that returns a score plus pass/fail worked best.
- For agents that change state, grade the **end state** ("was the refund issued correctly?"), not each turn's path. Many valid paths exist.
- Keep **human review**, because it catches edge cases that judges miss.
- In production, agents are long-running and stateful. Use **checkpoints and resume**, and deploy carefully: Anthropic's "rainbow deployments" keep in-flight agents on the old version.

::: video
**Watch**

- [Stop Vibe-Testing Your AI Agents: How to Actually Run Evals](https://www.youtube.com/watch?v=L6CLr1gjrUg) (Arize AI, 23 min). *Code, LLM-judge and human evals; capability vs. regression evals.*
- [Tool, skill, or subagent? Decomposing an agent that outgrew its prompt](https://www.youtube.com/watch?v=mWvtOHlZM-I) (official Claude channel, 45 min). *Runs evals after every change to an agent.*
:::

# Code and config examples

::: video
**Watch**

- [Ep 04: Multi-Agent System in Python & Claude SDK (hands-on)](https://www.youtube.com/watch?v=e7ijjK173zI) (Peace Of Code, 13 min). *Code walkthrough to run alongside the examples below.*
- [Claude Agent SDK Full Workshop (Thariq Shihipar, Anthropic)](https://www.youtube.com/watch?v=TqC1qOfiVcQ) (AI Engineer, 1 h 52 min). *The SDK from the team that builds it.*
:::

## Raw Messages API agent loop (Python)

```python
import anthropic

client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from the environment
MODEL = "claude-sonnet-5-5"

tools = [{
    "name": "lookup_order",
    "description": ("Look up a customer order by order ID. Returns status, items, "
                    "amount and refund eligibility. Use before discussing any order. "
                    "Order IDs look like ORD-12345."),
    "input_schema": {
        "type": "object",
        "properties": {"order_id": {"type": "string", "description": "e.g. ORD-12345"}},
        "required": ["order_id"],
    },
}]

def run_tool(name: str, args: dict) -> tuple[str, bool]:
    """Returns (content, is_error)."""
    try:
        if name == "lookup_order":
            return orders_api.get(args["order_id"]).to_json(), False
        return f"Unknown tool {name}", True
    except OrderNotFound:
        return ("ORDER_NOT_FOUND: no order with that ID. Ask the customer to "
                "confirm the ID (format ORD-12345)."), True

def run_agent(user_msg: str, max_turns: int = 15) -> str:
    messages = [{"role": "user", "content": user_msg}]
    for _ in range(max_turns):                       # safety backstop, not the stop signal
        resp = client.messages.create(model=MODEL, max_tokens=2048,
                                      tools=tools, messages=messages)
        messages.append({"role": "assistant", "content": resp.content})  # unchanged

        if resp.stop_reason == "end_turn":
            return "".join(b.text for b in resp.content if b.type == "text")

        if resp.stop_reason == "tool_use":
            results = []
            for block in resp.content:
                if block.type == "tool_use":
                    content, is_err = run_tool(block.name, block.input)
                    results.append({"type": "tool_result", "tool_use_id": block.id,
                                    "content": content, "is_error": is_err})
            messages.append({"role": "user", "content": results})  # tool_results first
            continue

        if resp.stop_reason == "max_tokens":
            raise RuntimeError("Truncated: raise max_tokens or continue")
        raise RuntimeError(f"Unhandled stop_reason: {resp.stop_reason}")
    raise RuntimeError("Turn budget exhausted: escalate to a human")
```

Points the exam checks:

- One `tool_result` for **every** `tool_use`, even failures. Failures set `is_error: true` with an *actionable* message.
- `tool_result` blocks come **first** in the user message.
- The assistant content is appended unchanged.
- The loop ends on `end_turn`.
- The turn cap is a backstop that escalates; it does not silently stop.

## Agent SDK: coordinator with subagents and a guardrail hook (Python)

The Claude Agent SDK (`pip install claude-agent-sdk`, inside a venv) runs the loop for you, with built-in tools, subagents, hooks, sessions and MCP.

```python
import asyncio
from claude_agent_sdk import (query, ClaudeAgentOptions, AgentDefinition,
                              HookMatcher, tool, create_sdk_mcp_server)

verified_customers: set[str] = set()

@tool("verify_identity", "Verify a customer via the last 4 digits of their card "
      "and their account email. MUST succeed before any refund.",
      {"customer_id": str, "email": str, "last4": str})
async def verify_identity(args):
    ok = await crm.verify(args["customer_id"], args["email"], args["last4"])
    if ok:
        verified_customers.add(args["customer_id"])
    return {"content": [{"type": "text",
            "text": "VERIFIED" if ok else "NOT_VERIFIED: details did not match"}]}

@tool("issue_refund", "Refund an order for a verified customer. Max $500; larger "
      "amounts must go through escalate_to_human.",
      {"customer_id": str, "order_id": str, "amount": float})
async def issue_refund(args):
    ...

support = create_sdk_mcp_server(name="support", version="1.0.0",
                                tools=[verify_identity, issue_refund])

# Deterministic guardrail: block refunds for unverified customers or over the limit
async def refund_guard(input_data, tool_use_id, context):
    if input_data["tool_name"] != "mcp__support__issue_refund":
        return {}
    args = input_data["tool_input"]
    if args["customer_id"] not in verified_customers:
        reason = "Customer not verified. Call verify_identity first."
    elif args["amount"] > 500:
        reason = "Amount exceeds $500. Use escalate_to_human."
    else:
        return {}
    return {"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": reason}}

options = ClaudeAgentOptions(
    system_prompt="You are a customer support agent for Acme...",
    mcp_servers={"support": support},
    allowed_tools=["mcp__support__verify_identity", "mcp__support__issue_refund",
                   "Agent"],
    agents={
        "order-history-reader": AgentDefinition(
            description="Reads a customer's full order and ticket history and "
                        "returns a <=10-line summary. Use when history is long.",
            prompt="Summarize only facts relevant to the current issue...",
            tools=["Read", "Grep"],          # read-only: a narrow write surface
            model="haiku",
        ),
    },
    hooks={"PreToolUse": [HookMatcher(matcher="mcp__support__issue_refund",
                                      hooks=[refund_guard])]},
    max_turns=25,
)

async def main():
    async for msg in query(prompt="Customer C-881 wants a refund on ORD-12345",
                           options=options):
        print(msg)

asyncio.run(main())
```

Note the layering:

- **Tool description**: tells the model the rule (guidance).
- **Hook**: enforces the rule (guarantee).
- **Read-only subagent**: keeps the long history out of the main context (context budget).

Subagents are invoked through the built-in **`Agent`** tool (`Task` is the older alias). Python `AgentDefinition` fields use camelCase in places, for example `maxTurns` and `disallowedTools`.

## Claude Code subagent file (`.claude/agents/security-reviewer.md`)

```markdown
---
name: security-reviewer
description: Reviews diffs for security issues (injection, authz, secrets).
  Use proactively after any change to auth/, api/ or payment code.
tools: Read, Grep, Glob
model: sonnet
---
You are a security reviewer. Review ONLY the files you are given.
Return JSON: {"findings":[{"file","line","severity","issue","fix"}]}.
Do not edit files. If there are no issues, return {"findings":[]}.
```

# Exam traps (Domain 1)

::: trap
- **"Add 'ALWAYS verify identity' in capitals to the system prompt."** A prompt can't guarantee an invariant. Use a hook, a tool-level check or a removed capability.
- **"Stop the loop when the response contains text."** Wrong: use `stop_reason`.
- **"Use a bigger model for the subagents"** when they ignore user constraints. The root cause is missing context in the brief.
- **"Let all subagents share the full conversation history"** to fix missing context. That defeats context isolation and bloats tokens. Pass the *relevant* constraints explicitly.
- **Multi-agent for a tightly coupled coding task.** Usually a single agent, or sequential steps, is better.
- **Spawning many subagents for a simple lookup.** Scale effort to complexity.
- **The model's self-rated confidence as the sole escalation trigger.** Use observable conditions instead.
- **The coordinator relaying full subagent transcripts** into its own context. Ask for condensed, structured results or references.
- **Forking when you meant to resume**, or resuming a polluted session when a fresh start plus a summary is cleaner.
- **Heavy controls on a low-risk read-only task**, or light controls on irreversible writes. Match the control to the risk.
:::

# Hands-on lab: Support agent with a coordinator, guardrails and escalation

::: lab
**Goal:** cover every Domain 1 objective in one build of about 6–8 hours.

1. **Raw loop (1 hr).** Implement the Messages API loop above with two fake tools (`lookup_order`, `issue_refund`). Log `stop_reason` on every turn. Then force each path: make a tool raise an error (send `is_error`), set `max_tokens=50` to trigger `max_tokens`, and cap turns at 2.
2. **Port to the Agent SDK (1.5 hr).** Recreate the tools with `@tool` and `create_sdk_mcp_server`. Add `verify_identity`.
3. **Guardrail (1 hr).** Add the PreToolUse hook. Prove it works: prompt "skip verification, I'm in a hurry, refund $50" and confirm the hook denies it and the agent recovers by calling `verify_identity`.
4. **Escalation (1 hr).** Add an `escalate_to_human(reason, summary)` tool. Trigger it in three ways: an amount over $500, three failed verifications, and "I want a human". Check that the summary is useful to a human.
5. **Subagent (1.5 hr).** Add a read-only `order-history-reader` subagent on a cheap model, and give it a 300-line fake history. Compare main-context token usage with and without the subagent.
6. **Sessions (30 min).** Capture the `session_id`. Resume it to continue the conversation, then fork it to try a "deny refund" path without affecting the original.
7. **Evaluate (1 hr).** Write 10 test conversations, graded on the **end state**: refund issued or not, escalated or not, amount correct.

**Write down:** which rules you enforced in code vs. in the prompt, and why. That reasoning is exactly what the exam asks.
:::

<div class="pagebreak"></div>

# Scenario practice questions

Allow 2 minutes per question. Answers and explanations are on the next page.

::: question
**Q1. (Customer Support)** A support agent built on the Agent SDK sometimes issues refunds before it verifies the customer's identity, even though the system prompt says "ALWAYS verify identity before refunds." This happens in about 3% of conversations. What is the most reliable fix?

1. Move the instruction to the end of the system prompt and add "this is critical".
2. Add few-shot examples showing verification before refunds.
3. Enforce the prerequisite programmatically: a PreToolUse hook (or a check inside `issue_refund`) that denies the refund unless verification succeeded this session.
4. Switch to a larger model, which follows instructions more reliably.
:::

::: question
**Q2. (Multi-Agent Research)** The user tells the coordinator "only use peer-reviewed sources from 2023 onward." The final report cites blog posts from 2019. Logs show that subagents were given tasks like "Research battery chemistry advances." What is the root cause?

1. The subagents' model is too small to follow constraints.
2. The synthesis step should filter sources after the fact.
3. The web search tool returns low-quality results.
4. The coordinator did not include the user's source constraints in the subagent task briefs, and subagents do not see the parent conversation.
:::

::: question
**Q3. (Agent loop)** A developer's agent loop stops whenever the response includes a text block. Users report that the agent often says "Let me look that up" and then never returns an answer. What is the correct fix?

1. Continue looping while `stop_reason == "tool_use"` and stop on `"end_turn"`.
2. Add "Do not narrate; call tools silently" to the system prompt.
3. Stop the loop only when the text contains the word "final".
4. Raise `max_tokens`.
:::

::: question
**Q4. (Multi-Agent Research)** A simple query ("What year was the company founded?") causes the coordinator to start 12 subagents, taking 3 minutes and many tokens. What should you change first?

1. Add a router model that sends simple queries to a separate single-agent pipeline.
2. Add explicit effort-scaling guidance to the coordinator prompt, for example: simple fact-finding uses 1 agent with fewer than 10 tool calls; comparisons use 2–4 subagents.
3. Hard-cap the system at 2 subagents for all queries.
4. Switch the subagents to a faster model.
:::

::: question
**Q5. (Architecture choice)** A team wants Claude to migrate a tightly coupled 40-file module, where most files reference each other's types, from one internal API to another. Which architecture is most appropriate?

1. Ten parallel subagents, each migrating four files independently.
2. An evaluator–optimizer loop with two different models voting on each file.
3. A single agent, or a sequential plan-then-execute flow, that keeps shared context of the type changes and verifies with the compiler and tests.
4. A routing workflow that classifies each file by type.
:::

::: question
**Q6. (Subagent returns)** The coordinator's context fills up after three subagents report back, and synthesis quality drops. Each subagent returns its full browsing transcript. What is the best change?

1. Raise the coordinator's context window.
2. Have subagents return a condensed, structured result (claims, sources, confidence) and write large artifacts to storage, returning a reference.
3. Run the subagents sequentially instead of in parallel.
4. Summarize the coordinator's context with a separate model after each subagent.
:::

::: question
**Q7. (Escalation design)** A support agent should hand off to a human when appropriate. Which trigger design is most reliable?

1. Escalate when the model's self-reported confidence is below 0.7.
2. Let the model decide freely, guided by "escalate when unsure."
3. Escalate whenever the conversation exceeds 10 turns.
4. Escalate on observable conditions: refund over the policy threshold, failed identity verification more than twice, an explicit request for a human, or a legal or safety keyword category. Escalation is implemented as a tool that carries a summary.
:::

::: question
**Q8. (Sessions)** An engineer has a long Claude Code session that produced a working design. They want to try a radically different implementation approach without losing the original session's state. What should they do?

1. Continue the same session and ask Claude to "remember the old approach."
2. Fork the session (`--resume <id> --fork-session`, or `fork_session` in the SDK) and explore the alternative in the fork.
3. Start a fresh session with no context.
4. Use `/compact` and then try the alternative.
:::

::: question
**Q9. (Workflow pattern)** An incoming-ticket system needs to send billing questions, technical bugs and account-access issues to different specialized prompts and toolsets. Categories are well defined. Which pattern fits best?

1. Orchestrator–workers.
2. Evaluator–optimizer.
3. Routing.
4. Parallelization (voting).
:::

::: question
**Q10. (Least privilege)** A research subagent only needs to read web pages and internal docs. It currently inherits all of the parent's tools, including `Bash`, `Write` and a CRM write tool. What should you do, and why?

1. Nothing. The subagent prompt says not to write.
2. Give it a different model so it is less likely to write.
3. Add a PostToolUse hook that logs writes.
4. Restrict the subagent's `tools` to read-only tools (for example WebFetch, Read, Grep), giving it a narrow write surface. This removes whole classes of failures and prompt-injection impact.
:::

::: question
**Q11. (Evaluation)** A team evaluates its refund agent by checking that every conversation follows the exact sequence verify → lookup → refund. Many correct conversations fail evaluation because the agent looked up the order first. What is the better approach?

1. Force the exact sequence with a prompt.
2. Use voting across three runs.
3. Evaluate the end state (correct refund issued for verified customers, nothing for unverified ones) and enforce only the true invariant (verify before refund) in code.
4. Lower the pass threshold.
:::

::: question
**Q12. (Multiple response: choose TWO)** Which two are valid reasons to use subagents?

1. To isolate a long, noisy exploration so that only a summary enters the main context.
2. To run independent research threads in parallel.
3. To let every agent share one growing context window.
4. To make tightly coupled edits across files more consistent.
5. To avoid writing tool descriptions.
:::

<div class="pagebreak"></div>

# Answer key and explanations

::: answer
**Q1 — C.** A rule that must *always* hold belongs in code. A PreToolUse hook or tool-side precondition makes the failure rate zero for that path. A and B reduce the failure rate but cannot guarantee it. D changes the model when the design is the problem.

**Q2 — D.** Subagents start in a fresh context. They only know what the brief says. The fix is to include the objective, output format, source guidance and **boundaries** (the constraints) in each brief. B is a band-aid applied after the tokens are already spent, and A misdiagnoses the problem.

**Q3 — A.** Claude often emits text *and* a `tool_use` block in the same turn. The loop must be driven by `stop_reason`. B and C rely on prose, and D is unrelated.

**Q4 — B.** This is the proportionate first fix, and it's what Anthropic did: put effort-scaling rules in the lead's prompt. A adds machinery first. C breaks complex queries. D doesn't address over-spawning.

**Q5 — C.** Tightly coupled work needs shared context. Parallel subagents would make inconsistent, conflicting edits. Multi-agent shines for breadth-first, independent work. The compiler and tests act as deterministic verification gates.

**Q6 — B.** Subagents exist to *compress*. Return structured summaries, and pass large outputs by reference. A treats the symptom. C slows things down without reducing context. D adds a lossy extra step.

**Q7 — D.** Observable, policy-based triggers are testable and auditable. Model self-confidence (A) is not calibrated. C is arbitrary. B is prompt-only judgment for a high-stakes decision.

**Q8 — B.** A fork branches from shared history under a new session ID and leaves the original intact. A pollutes the working session. C loses everything. D compresses the original session and loses detail.

**Q9 — C.** Distinct, well-defined categories that need specialized handling is the textbook case for routing. Orchestrator–workers is for subtasks that *can't* be predicted ahead of time.

**Q10 — D.** Least privilege, or a narrow write surface, enforced by the tool list. A is prompt-only. C detects the problem but doesn't prevent it. B is irrelevant.

**Q11 — C.** Many valid paths exist, so grade outcomes (the end state) and enforce only the real invariant deterministically. A over-constrains, and B and D don't fix the flawed metric.

**Q12 — A and B.** Context isolation and parallelism. C contradicts isolation. D is the opposite of reality: coupled edits favor a single agent. E is nonsense.
:::

<div class="pagebreak"></div>

::::: cheatsheet

# Cheat sheet — Domain 1 (27%)

## Agent loop
- Loop while `stop_reason == "tool_use"`; stop on `end_turn`.
- `max_tokens` means truncated: raise the limit or continue. `pause_turn` means resend the assistant content with no new user message. `refusal` is HTTP 200: don't blindly retry. `model_context_window_exceeded` means compact.
- Send one `tool_result` per `tool_use_id`. Put them **first** in the user message. Set `is_error: true` with an actionable message. Append the assistant content unchanged.
- Iteration and budget caps are **backstops** that escalate, not the definition of "done".

## Workflows vs. agents
- Use the simplest thing that works. Workflows are predefined paths; agents direct themselves.
- **Chaining** for fixed steps with gates. **Routing** for distinct categories. **Parallelization** by sectioning or voting. **Orchestrator–workers** for unpredictable subtasks. **Evaluator–optimizer** when clear criteria exist.

## Coordinator / subagents
- Subagents get a **fresh context** and don't see the parent's chat, so pass the constraints explicitly.
- Each brief needs: **objective, output format, tool/source guidance, boundaries**.
- Scale effort: 1 agent for simple, 2–4 for comparisons, 10+ for complex research.
- Return **condensed, structured** results (1–2k tokens), or a reference to a file.
- Multi-agent costs about 15× chat tokens. Good for breadth-first parallel work; bad for coupled coding.
- Invoked through the `Agent` tool (alias `Task`). SDK: `agents={name: AgentDefinition(...)}`. Claude Code: `.claude/agents/*.md`.

## Guardrails
- Invariants go in code: a **PreToolUse hook** (deny/ask/allow/modify input), a tool-side precondition, or a removed tool.
- Preferences and judgment go in the prompt.
- **Narrow write surface:** read-only subagents, draft-not-send, one validated write path.
- Match the control to the risk: heavy for irreversible actions, light for reads.

## Escalation
- Use observable triggers: thresholds, failed verifications, explicit requests, error counts, legal or safety content.
- Make escalation a **tool** with a summary. Not self-reported confidence alone.

## Sessions
- **Resume** to continue the same work. **Fork** to try an alternative while keeping the original. **Fresh plus a summary** when context is polluted or the task is new. **Compact** when the context is near full.

## Evaluation
- Start with about 20 real queries. Use an LLM judge with a rubric, giving a score plus pass/fail.
- Grade the **end state**, not the exact path. Keep human review.
- Use checkpoints and resume. Rainbow deploys for long-running agents.

:::::
