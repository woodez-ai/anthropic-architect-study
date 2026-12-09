---
title: "Domain 5 — Context Management & Reliability"
subtitle: "Claude Certified Architect – Foundations · Study Guide 5 · 15% of the exam (~9 questions)"
date: "Prepared December 7, 2026"
---

# What the exam tests

This domain has the smallest weight, but it is a **primary domain in four of the six scenarios**: Multi-Agent Research, Customer Support, Developer Productivity and CI/CD. It also shows up inside many questions that are nominally about other domains. Expect questions on:

1. **Context as a finite budget**: context rot, what to keep, compress or drop.
2. **Keeping critical facts intact across long sessions**: pinned facts, structured notes, compaction.
3. **Just-in-time retrieval** vs. loading everything up front, and exploring large codebases.
4. **Prompt caching**: structure, TTLs, economics, invalidation.
5. **Rate limits, retries and backoff**: 429/529, `retry-after`, jitter.
6. **Circuit breakers and graceful degradation**: fallbacks, partial results, queues.
7. **Error propagation between agents** in multi-agent systems.
8. **Escalation, ambiguity handling and human-review workflows.**
9. **Provenance** when combining information from multiple sources.

# Core concepts

## 1. Context is a finite attention budget

- **Context rot:** as the token count grows, the model's ability to recall and use specific details degrades. More context is **not** free, even when it fits.
- **Goal:** the *smallest set of high-signal tokens* that maximizes the chance of the right outcome.
- **Budget the window explicitly.** Here is an illustrative split for a long-running support agent:

| Slice | Approx. budget | Strategy |
|---|---|---|
| System prompt + tool definitions | Small and **stable** | Put it first and **cache** it. Keep tools minimal. |
| Pinned case facts (customer ID, verified status, order, amounts, decisions) | Small | A structured "facts" block that is **never summarized away** |
| Conversation history | Medium | Keep the last N turns verbatim and summarize older ones |
| Tool results | Variable, often the biggest risk | Filter and paginate at the source. Clear stale results. Summarize via subagents. |
| Output headroom | Reserved | Size `max_tokens` for the task |

::: video
**Watch**

- [Ep 18: Why AI Agents Forget (Context Engineering)](https://www.youtube.com/watch?v=7kaJdZ7veDs&t=206s) (Peace Of Code, 43 min). *Start at 3:26; context window, attention curve, tool results as the silent context eater.*
- [Claude Certified Architect Professional Ep 05: Prompt Engineering, Context Windows & Caching](https://www.youtube.com/watch?v=9JqzNnY7cxc&t=1226s) (Peace Of Code, 66 min). *Start at 20:26; context window management, lost in the middle.*
:::

## 2. Keeping critical facts intact over long sessions

A long session gets **compacted** (summarized) when it nears the window, and summaries can lose details: an exact refund amount, a customer's stated constraint, a decision already made. Techniques:

- **Pinned facts block.** Keep a structured record (JSON or a short list) of the critical facts. Re-inject it every turn, or keep it in the system prompt. It is never paraphrased.
- **Structured note-taking / external memory.** The agent writes progress, decisions and open questions to a file (such as `NOTES.md`, a todo list or a memory tool) and reads it back after compaction or in a new session.
- **Compaction with instructions.** Tell the compactor what must survive ("preserve all IDs, amounts, decisions and unresolved user requests verbatim"). Tune for recall first, then trim. **Tool-result clearing** (dropping old, already-used raw tool outputs) is the lightest-touch form.
- **Fresh session + handoff summary.** When context is polluted, start clean with a written state summary rather than dragging the noise along.
- **Claude Code specifics:**
  - `/compact <instructions>`.
  - `/clear` between unrelated tasks.
  - The `PreCompact` hook to save state first.
  - CLAUDE.md for facts every session needs.
  - Auto-memory (`MEMORY.md`) for learned facts.

| Technique | Best for |
|---|---|
| Compaction | Long conversational flows that need continuity |
| Structured notes / memory | Iterative work with milestones (coding, multi-day research) |
| Subagents | Parallel exploration; isolating big reads; returning 1–2k-token summaries |
| Fresh session + summary | A polluted, confused or off-track context |

::: video
**Watch**

- [Ep 18: Why AI Agents Forget (Context Engineering)](https://www.youtube.com/watch?v=7kaJdZ7veDs&t=452s) (Peace Of Code, 43 min). *Start at 7:32; progressive summarisation, the case-facts method at 20:32.*
- [Ep 19: Subagent Error Propagation & Context Management](https://www.youtube.com/watch?v=MqnElZw6NYk&t=1536s) (Peace Of Code, 42 min). *Start at 25:36; context degradation, scratchpad files, /compact.*
- [Anthropic Workshop: Build Agents That Run for Hours (Ash Prabaker & Andrew Wilson)](https://www.youtube.com/watch?v=mR-WAvEPRwE) (AI Engineer, 75 min). *Why compaction alone doesn't stop drift and structured handoffs do.*
:::

## 3. Just-in-time retrieval

- **Don't preload everything.** Keep lightweight references (file paths, URLs, record IDs, queries) and **load the data with tools when it's needed**.
- **Hybrid approach** (what Claude Code does): load a small amount of high-value context up front (CLAUDE.md), then explore on demand with Glob, Grep and Read.
- **Large codebases:** explore the structure (Glob), locate symbols (Grep), read only the relevant files, and delegate broad searches to a read-only subagent that returns a summary. The model should *navigate* the code, not ingest all of it.
- **Tool design supports this:** filtering, pagination, concise response formats, and returning identifiers that the model can expand later.

::: video
**Watch**

- [Ep 09: Claude Built-in Tools Explained](https://www.youtube.com/watch?v=eh-xxQpfBBY&t=1466s) (Peace Of Code, 35 min). *Start at 24:26; the incremental exploration pattern; don't bulk-read large codebases.*
:::

## 4. Prompt caching

**What it does:** it reuses the processed **prefix** of a prompt across requests. That cuts the cost of the cached part by about 90% and reduces latency.

| Fact | Value |
|---|---|
| Syntax | `cache_control: {"type": "ephemeral"}` on a content block, or one top-level `cache_control` for **automatic** caching (the breakpoint moves forward each turn) |
| Breakpoints | Up to **4** per request |
| Prefix order | **`tools` → `system` → `messages`**. A breakpoint caches everything up to and including its block. |
| TTL | **5 minutes** by default (refreshed on each hit), or **1 hour** with `"ttl": "1h"` |
| Price | Cache **write**: 1.25× base input (5m) or 2× (1h). Cache **read**: about 0.1× base input (lower on some newest models). |
| Minimum size | Model-dependent (on the order of 512–4,096 tokens). Shorter prefixes silently don't cache. |
| Verify | `usage.cache_creation_input_tokens` and `usage.cache_read_input_tokens`. If both are 0, nothing was cached. |
| Rate limits | **Cache reads don't count toward ITPM** on current models, so caching also raises your effective throughput |

**What breaks the cache:**

- Any change **at or before** a breakpoint: a timestamp in the system prompt, reordered tools, an edited example.
- Changing tool definitions invalidates everything.
- Changing `tool_choice`, images or thinking settings invalidates the messages portion.
- TTL expiry.

**Design rules:**

- Put **stable content first**: tools, system prompt, few-shot examples, large reference docs.
- Put **volatile content last**: the user's question, timestamps, per-request data.
- Never put `datetime.now()` at the top of the system prompt.
- Use the **1-hour TTL** when requests are spaced more than 5 minutes apart but the prefix is reused, such as a low-traffic agent or a batch spread over time.

```python
resp = client.messages.create(
    model="claude-sonnet-5-5", max_tokens=1024,
    tools=TOOLS,                                     # stable (cached via the system breakpoint)
    system=[
        {"type": "text", "text": POLICY_MANUAL_40K_TOKENS},
        {"type": "text", "text": FEW_SHOT_EXAMPLES,
         "cache_control": {"type": "ephemeral"}},    # breakpoint: tools+system cached
    ],
    messages=conversation + [{"role": "user", "content": user_question}],  # volatile, last
)
print(resp.usage.cache_read_input_tokens, resp.usage.cache_creation_input_tokens)
```

::: video
**Watch**

- [Claude Certified Architect Professional Ep 05: Prompt Engineering, Context Windows & Caching](https://www.youtube.com/watch?v=9JqzNnY7cxc&t=2016s) (Peace Of Code, 66 min). *Start at 33:36; caching, tracking spend, modular prompts, what breaks the cache.*
:::

## 5. Rate limits, overloads and retries

| Signal | Meaning | Response |
|---|---|---|
| **429 `rate_limit_error`** | You exceeded RPM, ITPM or OTPM (token bucket), a spend cap or a ramp limit | Honor the **`retry-after`** header. Otherwise exponential backoff **with jitter**. Spend-cap 429s won't succeed on retry. |
| **529 `overloaded_error`** | The API is temporarily overloaded (not your quota) | Backoff and retry. Consider a fallback model or degrading. |
| **500 `api_error`**, **504** | Server error or timeout | Retry with backoff, unless `x-should-retry: false` |
| **400 `invalid_request_error`** | Your request is wrong | **Don't retry.** Fix the request. |
| **401/403** | Auth or permission | Don't retry. Alert. |
| **413** | Request too large | Don't retry as-is. Shrink it. |

- The official **SDKs retry by default** (2 retries, so 3 attempts total). They honor `retry-after` and `x-should-retry`, and otherwise use exponential backoff from 0.5 to 8 seconds. Configure this with `max_retries`. **Don't stack your own retry loop on top** without thinking it through, because nested retries multiply.
- **Jitter** (randomized delay) prevents a *thundering herd*, where many clients retry in sync.
- Check the **rate-limit headers** (`anthropic-ratelimit-*-remaining/reset`) to throttle proactively. **Queue** work and smooth bursts. Move offline work to **batches**, which have separate limits.
- Request types: **RPM**, **ITPM** and **OTPM** limits are set per model class and usage tier. OTPM counts actual generated tokens, not `max_tokens`.

```python
import random, time, anthropic

def call_with_backoff(fn, max_attempts=5, base=1.0, cap=30.0):
    for attempt in range(max_attempts):
        try:
            return fn()
        except anthropic.RateLimitError as e:          # 429
            wait = float(e.response.headers.get("retry-after", 0)) or \
                   min(cap, base * 2 ** attempt) * random.uniform(0.5, 1.5)
        except anthropic.APIStatusError as e:
            if e.status_code < 500 or e.response.headers.get("x-should-retry") == "false":
                raise                                    # 400/401/403/413: never retry
            wait = min(cap, base * 2 ** attempt) * random.uniform(0.5, 1.5)  # 5xx, 529
        time.sleep(wait)
    raise RuntimeError("Retries exhausted: degrade or queue")

client = anthropic.Anthropic(max_retries=0)  # we own retries here, so turn off SDK retries
```

::: video
**Watch**

- [Rate Limits Explained: Claude, OpenAI & Gemini](https://www.youtube.com/watch?v=j-Dtp9705Bs) (Cloud Codes, 13 min). *Backoff, jitter, Retry-After.*
- [Production-Ready Agents: Automatic Tool Retries with Exponential Backoff](https://www.youtube.com/watch?v=7tjAWFE55tM) (LangChain, 5 min). *LangChainJS example; the pattern carries over.*
:::

## 6. Circuit breakers and graceful degradation

**Circuit breaker:** stop calling a dependency that keeps failing, so failures don't cascade and you don't pile retries onto a struggling service.

- **Closed:** calls flow normally; failures are counted.
- **Open:** after N failures in a window, fail fast for a cool-down period. Return a fallback immediately.
- **Half-open:** let one trial call through. If it succeeds, close the circuit; if it fails, reopen it.

**Graceful degradation options**, from best to worst user experience:

1. **Fallback model** (for example a smaller or different model when one is overloaded) for non-critical paths.
2. **Partial results** with a clear statement of what's missing ("3 of 4 sources responded; the patents database was unavailable").
3. **Cached or stale data**, clearly labeled.
4. **Queue for later** (asynchronous completion, or notify the user when it's done).
5. **Hand off to a human** with full context.

Never fail *silently*, and never fabricate to fill the gap.

::: video
**Watch**

- [Circuit Breaker Pattern Explained: Timeouts, Retries and Fallbacks](https://www.youtube.com/watch?v=rvKKj7JU92g) (System Design Lab, 36 min). *General distributed-systems treatment, including half-open and fallbacks.*
:::

## 7. Error propagation in multi-agent systems

- Subagents should return **structured status**: `success | partial | failed`, an error category, what was tried, partial results and whether a retry is worthwhile.
- The **coordinator decides**: retry (transient), reroute (try another source or tool), proceed with partial results (and disclose it), or escalate.
- **Don't let one subagent's failure crash the whole run**, and don't let it silently disappear either. Both are classic wrong answers.
- Agents are **stateful and errors compound**. Build **checkpoints** so a long run can **resume** from the last good state instead of restarting.
- Log full traces (decisions, tool calls, errors) for observability. Debugging non-deterministic agents depends on them.

::: video
**Watch**

- [Ep 19: Subagent Error Propagation & Context Management](https://www.youtube.com/watch?v=MqnElZw6NYk&t=112s) (Peace Of Code, 42 min). *Start at 1:52; silent subagent failures, partial results, escalation matrix.*
- [Why Do Multi-Agent LLM Systems Fail? (with the UC Berkeley authors)](https://www.youtube.com/watch?v=kLpYU13cnbo) (Human Feedback Foundation, 53 min). *Research paper club.*
:::

## 8. Escalation, ambiguity and human review

- **Ambiguity:** ask one targeted clarifying question, or decompose, before any irreversible action. Don't guess on high-stakes parameters such as which account, which amount or which environment.
- **Escalate** on observable triggers: policy thresholds, repeated failures, explicit requests, sensitive categories. Pass a **concise handoff summary** with the pinned facts.
- **Human-review workflows:** route **low-confidence or failed-validation** items to a review queue with the evidence attached (source excerpt, extracted value, failed check). Sample a percentage of **passing** items for audit too, to catch silent errors. Feed reviewer corrections back as new examples or rules.
- **Match the review intensity to the risk:** review 100% of high-value refunds, sample routine summaries.

::: video
**Watch**

- [Ep 18: Why AI Agents Forget (Context Engineering)](https://www.youtube.com/watch?v=7kaJdZ7veDs&t=1636s) (Peace Of Code, 43 min). *Start at 27:16; escalation triggers and the "honor explicit requests" rule.*
- [Ep 20: When AI Needs a Human](https://www.youtube.com/watch?v=tsIxzFg76Nw&t=110s) (Peace Of Code, 51 min). *Start at 1:50; the 97% trap, stratified sampling, field-level confidence.*
:::

## 9. Provenance when combining sources

- **Carry the source with every claim** through the pipeline (URL, document ID, page or section, retrieval date). Subagents return `{claim, source, quote, date}`, not bare prose.
- **Ground claims in quotes.** Ask the model to extract the supporting quote first, and verify that the quote actually exists in the source.
- **Conflicting sources:** surface the conflict explicitly, prefer the authoritative or newer source by stated rules, and don't silently average or pick one.
- **Citation verification** can be its own pass (a citation agent, or a deterministic check), separate from synthesis.
- Keep **untrusted content** labeled as data. Its instructions are not to be followed.

::: video
**Watch**

- [Ep 20: When AI Needs a Human](https://www.youtube.com/watch?v=tsIxzFg76Nw&t=1680s) (Peace Of Code, 51 min). *Start at 28:00; claim–source mappings, stale data.*
- [Ep 03: Subagent Context Passing & Session Management](https://www.youtube.com/watch?v=a2N6vKdQUfE&t=640s) (Peace Of Code, 33 min). *Start at 10:40; how attribution gets lost, conflicting sources.*
:::

# Exam traps (Domain 5)

::: trap
- **"Use a model with a bigger context window"** to fix a long session that forgets earlier facts. The root cause is unmanaged context: use pinned facts, notes or compaction with preservation rules.
- **"Load the entire codebase or document set into context"** instead of just-in-time retrieval.
- **A timestamp or per-user data at the top of the system prompt**, which then wonders why the cache hit rate is 0%.
- **Immediate retries with no backoff or jitter** on 429s, which causes a thundering herd. Also, **ignoring `retry-after`**.
- **Retrying 400 errors**, or retrying a spend-cap 429 forever.
- **Nested retry loops** (SDK retries × your loop × tool retries) that multiply load during an outage.
- **Retrying a hard-down dependency forever** instead of opening a circuit breaker and degrading.
- **Silent failure:** a subagent fails and the report omits the topic without telling anyone.
- **Synthesizing without provenance**, then being unable to verify or resolve conflicts.
- **Reviewing only failed items.** Also sample the passing ones.
:::

# Hands-on lab: A resilient, cache-aware API wrapper

::: lab
**Goal:** about 4–5 hours.

1. **Caching (1 hr).** Build a support-bot call with a 5k+ token policy doc and examples in `system`, marked with `cache_control`. Make 5 calls, log `cache_creation_input_tokens` and `cache_read_input_tokens`, and compute the cost savings. Then add a timestamp at the top of `system` and watch the cache break. Move it to the end and watch it recover.
2. **Backoff (1 hr).** Implement `call_with_backoff` with jitter and `retry-after` handling, with SDK retries disabled. Simulate 429 and 529 errors with a mock, and verify that 400s are never retried.
3. **Circuit breaker (1 hr).** Wrap a flaky fake "CRM" tool: open after 3 failures in 30 seconds, half-open after 20 seconds. When it's open, the tool returns a structured `upstream_unavailable` error, and the agent should tell the customer and offer a callback.
4. **Long-session memory (1 hr).** Run a 40-turn scripted support conversation. Keep a pinned facts JSON block that you update with each tool result, and compact older turns with an instruction to preserve IDs and amounts. Ask at turn 40 about a fact from turn 3 and confirm it's correct.
5. **Multi-agent error propagation (45 min).** Make one of three research subagents fail. Verify that the coordinator produces a partial report that **discloses** the gap.
:::

<div class="pagebreak"></div>

# Scenario practice questions

::: question
**Q1. (Customer Support)** In long support conversations (60+ turns), the agent later contradicts facts established early, for example the refund amount it agreed to. The context is not full yet. What is the best fix?

1. Upgrade to a model with a larger context window.
2. Remind the model in the system prompt to "remember everything."
3. Raise `max_tokens`.
4. Keep a structured, pinned "case facts" block (IDs, verified status, agreed amounts, decisions) that is updated as facts are established and re-injected each turn. Compact older turns with explicit preservation rules.
:::

::: question
**Q2. (Cost/latency)** A support bot sends a 30k-token policy manual in its system prompt on every request. The cache hit rate is near 0%, even though the manual never changes. Logs show the system prompt begins with `Current time: 2026-12-07T10:31:22Z`. What should you do?

1. Disable caching; it doesn't work for this workload.
2. Raise the TTL to 1 hour.
3. Move the volatile timestamp after the cached prefix (for example into the user message), keep the manual and tools stable and first, and set the breakpoint after the manual.
4. Split the manual into four parts with four breakpoints.
:::

::: question
**Q3. (Reliability)** During a traffic spike, many workers receive 429s and immediately retry, making things worse. What is the best fix?

1. Retry immediately, but up to 20 times.
2. Honor `retry-after`, use exponential backoff with jitter, throttle proactively using the rate-limit headers, and queue or smooth bursts. Move offline work to batches.
3. Switch every call to a different model.
4. Catch the 429 and return an empty response.
:::

::: question
**Q4. (Multi-Agent Research)** One of four subagents fails because its data source is down. Currently the coordinator either crashes or produces a report that silently omits that area. What is the best design?

1. Have the coordinator retry the failed subagent indefinitely.
2. Remove the failing source permanently.
3. Run all subagents sequentially.
4. Have subagents return structured status (success, partial or failed, with an error category and partial results). The coordinator retries transient failures with a cap, then produces the report with a clear disclosure of the missing coverage.
:::

::: question
**Q5. (Reliability)** A downstream inventory service has been failing for 10 minutes. Each agent request still waits for three timed-out retries (30 seconds total) before giving up, and user-facing latency explodes. Which pattern addresses this?

1. Longer timeouts.
2. Raise the retry count.
3. A circuit breaker: after repeated failures, fail fast with a fallback (cached stock levels marked as stale, or "availability unknown — we'll confirm by email") and periodically probe for recovery.
4. A bigger model.
:::

::: question
**Q6. (Developer Productivity)** An agent investigating a bug in a huge monorepo reads dozens of entire files early on, and its later reasoning gets worse. What is the best change?

1. Raise the context window.
2. Disable tools and paste code manually.
3. Start by reading all files alphabetically.
4. Use just-in-time exploration (Grep/Glob for targeted locations, read only the relevant sections) and delegate broad searches to a subagent that returns a concise summary.
:::

::: question
**Q7. (Multi-Agent Research)** A research report contains claims whose sources nobody can find, and two sources contradict each other but the report states only one view. What is the best improvement?

1. Ask the writer agent to "be accurate."
2. Require subagents to return claim, source, quote and date records. Keep provenance through synthesis, verify that the quotes exist in the sources (a separate citation-check pass), and surface conflicts explicitly.
3. Use only one source per report.
4. Remove citations to save tokens.
:::

::: question
**Q8. (Structured Extraction)** A pipeline routes failed-validation documents to human review, and the team assumes everything else is correct. An audit later finds systematic errors in "passed" items. What should they add?

1. Nothing. Passed items are correct by definition.
2. Review 100% of items manually.
3. Random sampling of passed items for human audit, plus feeding the discovered error patterns back into the validation rules and examples.
4. Stricter JSON schema enums.
:::

::: question
**Q9. (Ambiguity)** A user tells an ops agent: "Restart the payment service." There are staging and production payment services. What should the agent do?

1. Restart both to be safe.
2. Restart production, since it's most likely what was meant.
3. Ask a targeted clarifying question (which environment) before taking this irreversible, high-impact action, with production restarts also gated by policy or approval.
4. Restart staging, since it's safer.
:::

::: question
**Q10. (Multiple response: choose TWO)** Which two will invalidate an existing prompt cache entry for a request whose breakpoint sits at the end of the system prompt?

1. Changing a tool's description.
2. Changing the final user message.
3. Editing one word in the system prompt.
4. Appending a new user turn after the cached prefix.
5. Reading the usage fields of the response.
:::

<div class="pagebreak"></div>

# Answer key and explanations

::: answer
**Q1 — D.** Context rot and lossy history, not window size, are the problem. Pinned, structured facts plus compaction with preservation rules keep the critical details intact. A is the bigger-window distractor. B is prompt-only.

**Q2 — C.** The cache is prefix-based and the timestamp changes the prefix on every call. Put stable content first and volatile content last. B doesn't help when the prefix changes every time. D adds complexity without fixing the cause.

**Q3 — B.** Use the standard rate-limit discipline: honor `retry-after`, back off with jitter, throttle proactively, queue, and batch offline work. A and D make things worse or hide failures.

**Q4 — D.** Structured error propagation lets the coordinator decide what to do and disclose gaps. Silent omission and full crashes are both wrong. A risks infinite loops.

**Q5 — C.** A circuit breaker fails fast and degrades gracefully, protecting latency and the struggling dependency. A and B make things worse.

**Q6 — D.** Just-in-time retrieval and subagent isolation keep the context high-signal. Loading everything causes context rot.

**Q7 — B.** Provenance end to end, quote verification and explicit conflict handling. A is prompt-only. C and D reduce quality.

**Q8 — C.** Sampling passed items catches silent errors, and the findings feed back into validation. B doesn't scale. D can't fix semantic errors.

**Q9 — C.** Resolve ambiguity before irreversible, high-impact actions, with the control matched to the risk. A, B and D all guess.

**Q10 — A and C.** Tools come before the system prompt in the prefix, so changing either invalidates the cached prefix. Changes *after* the breakpoint (B, D) don't. Reading usage (E) obviously doesn't.
:::

<div class="pagebreak"></div>

::::: cheatsheet

# Cheat sheet — Domain 5 (15%, but primary in 4 of 6 scenarios)

## Context budget
- **Context rot:** more tokens means worse recall. Aim for the smallest high-signal set.
- Budget: stable prefix (cached), **pinned facts**, recent turns verbatim, summarized older turns, filtered tool results, output headroom.
- Techniques: **compaction** (with preservation instructions) · **structured notes or memory** · **subagents** (1–2k-token summaries) · **fresh session plus summary** · tool-result clearing.
- Claude Code: `/compact <instr>`, `/clear`, `PreCompact` hook, CLAUDE.md, auto-memory.

## Just-in-time retrieval
- Keep references (paths, IDs, URLs) and load data with tools when needed. Hybrid: a little up front (CLAUDE.md) plus on-demand exploration.
- Large codebase: Glob → Grep → Read the relevant parts, and use an Explore subagent for broad searches.

## Prompt caching
- `cache_control: {"type":"ephemeral"}` (optionally `"ttl":"1h"`). Up to 4 breakpoints. Automatic mode uses a top-level field.
- Prefix order **tools → system → messages**. Any change at or before the breakpoint is a miss.
- Write costs 1.25× (5m) or 2× (1h). Read costs about 0.1×. The TTL refreshes on each hit. Minimum length depends on the model.
- Check `cache_read_input_tokens` and `cache_creation_input_tokens`. Cache reads don't count toward ITPM.
- **Stable first, volatile last.** No timestamps at the top.

## Errors and retries
- **429:** honor `retry-after`, backoff plus **jitter**, throttle using the headers, queue, use batches. **529:** overloaded, back off or fall back.
- 500/504: retry unless `x-should-retry: false`. **400/401/403/413: don't retry.** Spend-cap 429s won't clear.
- SDK default is 2 retries. **Don't nest retry loops.** One owner.

## Circuit breaker and degradation
- Closed → (N failures) → **open** (fail fast plus fallback) → **half-open** probe → closed.
- Degrade, from best to worst: fallback model → partial results (disclosed) → stale cache (labeled) → queue → human. **Never fail silently or fabricate.**

## Multi-agent reliability
- Subagents return a structured status (`success`, `partial`, `failed`; category; partial data). The coordinator retries, reroutes, discloses or escalates.
- Checkpoint and resume. Full traces. Errors compound in stateful agents.

## Escalation and review
- Clarify ambiguity **before** irreversible actions. Use observable escalation triggers plus a handoff summary.
- Human review: failed or low-confidence items **plus a random sample of passing items**. Feed corrections back.

## Provenance
- Every claim carries a source, quote and date through the pipeline. Verify that quotes exist. Surface conflicts explicitly. Run a separate citation-check pass.

:::::
