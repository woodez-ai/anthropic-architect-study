---
title: "Claude Certified Architect – Foundations (CCAR-F)"
subtitle: "Study Guide 0 — Exam Overview, Scenario Map & Study Plan"
date: "Prepared December 7, 2026"
---

# How to use these guides

This set has six PDFs:

| # | Guide | Exam weight |
|---|---|---|
| 0 | **Overview, scenario map & study plan** (this guide) | — |
| 1 | Agentic Architecture & Orchestration | **27%** |
| 2 | Claude Code Configuration & Workflows | **20%** |
| 3 | Prompt Engineering & Structured Output | **20%** |
| 4 | Tool Design & MCP Integration | **18%** |
| 5 | Context Management & Reliability | **15%** |

Each domain guide follows the same layout:

1. **What the exam tests**: the domain's task areas in plain language.
2. **Core concepts**: explanations, decision rules and "why" reasoning.
3. **Code and config examples**: runnable Python, JSON and Markdown.
4. **Exam traps**: distractor patterns that catch people.
5. **Hands-on lab**: one build project that matches the official preparation exercises.
6. **Scenario practice questions**: exam-style questions, with the answer key on a separate page.
7. **One-page cheat sheet**: for last-minute review.

::: exam
**Note on sources.** The official exam guide (v1.0, July 2026) is on the Anthropic Partner Academy (Skilljar) and requires a partner login, so these guides could not quote it directly. They are built from the public prep write-ups (Educative, Udacity, ogkranthi), Anthropic's own documentation, and Anthropic's engineering posts, all read on 2026-12-07. **Download the official guide as soon as you can.** Compare its task statements with the "What the exam tests" list in each domain guide, and add anything missing.
:::

# The exam at a glance

| Item | Detail |
|---|---|
| Code | CCAR-F (often written CCA-F) |
| Questions | 60 scenario-based items. Most are multiple choice, and some are multiple response; each item says how many answers to pick. |
| Time | 120 minutes, about 2 minutes per question including reading the scenario. Allow about 135 minutes of seat time with check-in. |
| Passing score | 720 on a scaled range of 100–1,000 |
| Scenarios | 4 drawn at random from a pool of 6, with several questions anchored to each |
| Delivery | Pearson, online proctored (webcam and screen sharing) or at a test center. English or Japanese. |
| Price | $125 USD before any partner-tier discount. Each retake costs the full fee. |
| Retake waits | 14 days after the 1st fail, 30 after the 2nd, 90 after the 3rd. At most 4 attempts in a rolling 12 months. |
| Validity | 12 months. Renewing on time is a free assessment without a proctor. If it lapses, you retake the full exam at full price. |
| Eligibility | Staff of Claude Partner Network firms only, registered with a company email. Must be 18+ with a government ID whose name matches the registration exactly. |
| Practice material | The official practice exam was retired on June 30, 2026, so the sample questions in the exam guide are the only official practice. |
| Score report | Shows percentages for each domain. Use it to target a retake. |

# The six scenarios and the domains they draw on

Every question sits inside one of these scenarios. You will see four of the six, so prepare for all six.

| # | Scenario | What it involves | Primary domains |
|---|---|---|---|
| 1 | **Multi-Agent Research System** | A coordinator delegates to subagents that search, analyze, synthesize and write cited reports | D1 Agentic, D5 Context |
| 2 | **Customer Support Resolution Agent** | An Agent SDK agent handles returns, billing disputes and account issues through custom MCP tools, and decides when to escalate to a human | D1 Agentic, D4 Tools/MCP, D5 Context |
| 3 | **Developer Productivity with Claude** | An agent helps engineers explore unfamiliar codebases using built-in tools (Read, Grep, Glob, Bash) and MCP servers | D4 Tools/MCP, D2 Claude Code, D5 Context |
| 4 | **Code Generation with Claude Code** | Generating, refactoring, debugging and documenting code with CLAUDE.md, custom commands and skills, and plan mode | D2 Claude Code, D3 Prompting |
| 5 | **Claude Code for CI/CD** | Automated code review, test generation and PR comments, run non-interactively in pipelines | D2 Claude Code, D3 Prompting, D5 Context |
| 6 | **Structured Data Extraction** | Pulling fields from unstructured documents and validating them against JSON schemas, often at volume with batches | D3 Prompting, D5 Context |

::: key
Context Management carries the smallest weight (15%), but it is a primary domain in **four of six** scenarios. Prompt Engineering is 20% but is the primary domain in only two, though those two are question-dense. Do not skip D5 because of its low weight.
:::

# Six principles the exam rewards

The public write-ups agree that questions are rarely "which option works?" They ask **"which option is the most reliable, proportionate design for this scenario?"** Several answers will work in some situations. The principles below separate the best answer from the merely plausible ones.

## 1. Guarantees belong in code, not in prompts

If a rule must **always** hold, such as "verify identity before any refund", "never write to prod" or "always run the linter after editing", enforce it in code. Use a hook (PreToolUse/PostToolUse), a permission rule, a prerequisite check inside the tool, or a tool that simply isn't granted. A prompt instruction has a non-zero failure rate. A prompt is the right place for *preferences and judgment*. Code is the right place for *invariants*.

## 2. Machine signals beat parsing prose

Drive control flow from structured signals:

- `stop_reason == "tool_use"` means keep looping; `"end_turn"` means stop.
- `is_error: true` on a tool result.
- Schema validation results.
- HTTP status codes and the `retry-after` header.

Wrong answers do things like regex-match "I'm done!" in the model's text, treat "the assistant produced text" as completion, or use an arbitrary iteration cap as the *primary* termination mechanism. Caps are still useful as a safety backstop.

## 3. The proportionate first fix

Choose the change that addresses the **root cause** with the least machinery. If the agent picks the wrong tool, rewrite the tool descriptions before you build a routing classifier or add a second model. If extraction values are semantically wrong while the JSON is valid, add semantic validation and a retry with specific feedback; don't switch models. Over-engineered options are usually distractors.

## 4. Match the control to the business risk

Heavy controls such as human approval, hard blocks or dual control belong on high-risk, irreversible actions: refunds, account changes, deploys, deletes. Light controls suit low-risk reads and summaries. Both directions are wrong answers: a human-approval gate on "summarize this doc", or a prompt-only rule on "issue refund".

## 5. Context is a budget

Every token in context competes for attention, which is why "context rot" happens. Use subagents to read long material and return short summaries. Load data just in time with tools instead of stuffing everything up front. Keep CLAUDE.md lean. Put stable content first so it can be cached. Pass subagents **explicit, complete** context, because they don't see the parent's conversation.

## 6. Deterministic work goes to deterministic code

Don't ask the model to do arithmetic on invoices, sort 10,000 rows, check a date format or count lines. Generate or call code for that, and use the model for judgment, language and ambiguity.

# Six-week study plan

This plan assumes you already use Claude and Claude Code regularly, at roughly 6–8 hours a week. If you are newer to them, stretch each week to two weeks. It front-loads the heaviest domain and finishes with timed practice.

| Week | Focus | Do |
|---|---|---|
| 1 | **Foundations + D1 (part 1)** | Read the official exam guide end to end. Take Anthropic Academy courses: *Building with the Claude API* and *Introduction to Subagents*. Build the raw `stop_reason` agent loop from Guide 1, §3. |
| 2 | **D1 (part 2)** | Complete the Guide 1 lab: a coordinator with subagents, a PreToolUse guardrail and escalation. Read Anthropic's posts "Building effective agents" and "How we built our multi-agent research system". |
| 3 | **D4 Tools & MCP** | Take *Introduction to Model Context Protocol*. Complete the Guide 4 lab (an MCP server with scoped, well-described tools and structured errors). Read "Writing effective tools for agents". |
| 4 | **D2 Claude Code** | Take *Claude Code in Action* and *Introduction to Agent Skills*. Complete the Guide 2 lab: a CLAUDE.md hierarchy, path rules, a skill, hooks, permissions and a headless CI run. |
| 5 | **D3 Prompting + D5 Reliability** | Complete the Guide 3 lab (an extraction pipeline with validation and retry, plus batches) and the Guide 5 lab (a resilient API wrapper with caching). Read "Effective context engineering for AI agents". |
| 6 | **Timed practice + gap audit** | Do all the practice questions in Guides 1–5 at 2 minutes each. Then do the official sample questions. Re-read the cheat sheets. Spend the leftover time on your weakest domain. Commonly cited weak spots are team Claude Code repositories, CI/CD and large-scale testing. |

::: tip
**Your head start.** You already work with CLAUDE.md files, hooks, MCP connectors, skills and scheduled agents, which covers much of D2 and D4. Your likely gaps are **multi-agent orchestration** (D1) and **reliability patterns** (D5: retries, circuit breakers, batches, caching economics). Weight your hours there.
:::

# Exam-day technique

- **Read the last line of the question first.** It tells you whether the item asks for the *first* step, the *most reliable* design, the *root cause* or the *least effort* fix, and each of those leads to a different answer.
- **Name the failure in the scenario before you read the options**, for example: "this is a semantic error, not a format error" or "this is a context-isolation problem".
- **Eliminate on principle.** Strike options that rely on a prompt where the rule must always hold. Strike options that parse prose, that over-engineer the fix, or that change the model when the design is the issue.
- **Watch multiple-response items.** The item states how many answers to pick. Pick exactly that number.
- **Pace yourself.** Be at question 30 by about minute 60. Flag questions you're unsure of and come back to them, since you can review before you submit.
- **Beware of "better model" and "bigger context window" answers.** They are almost never the root-cause fix.

# Free resources

- **Anthropic Academy** (academy.claude.com / anthropic.skilljar.com). Courses: Claude 101, Building with the Claude API, Introduction to Subagents, Claude Code in Action, Introduction to Model Context Protocol, Introduction to Agent Skills.
- **Claude Code docs** (code.claude.com/docs): memory (CLAUDE.md), settings, permissions, permission modes, hooks, sub-agents, skills, headless, GitHub Actions, MCP, and the Agent SDK.
- **Claude API docs** (platform.claude.com/docs): tool use, handling stop reasons, structured outputs, prompt caching, batch processing, errors, rate limits.
- **Anthropic engineering posts**: "Building effective agents", "How we built our multi-agent research system", "Writing effective tools for agents", "Effective context engineering for AI agents".
- **Video courses** (YouTube). Each core-concept section in guides 1–5 ends with a **Watch** box linking videos for that topic, with start times for the relevant chapter. The full series those boxes draw on most:
    - [Claude Certified Architect – Full Course](https://www.youtube.com/playlist?list=PLviC8AFqAj5A9MHkRIn2fU5Ac2lEdJxNf) (Peace Of Code, 20 episodes plus practice-question sets). Its episodes follow the exam's task statements closely.
    - [Exam Questions Solved: Exam Traps](https://www.youtube.com/watch?v=-NymqBcFy6E) (Peace Of Code, 60 min), and three [practice-question sets](https://www.youtube.com/watch?v=wSBrOlFyWQ0) (Nov 2026).
    - [Claude Architect Foundations Prep Guide](https://www.youtube.com/watch?v=TTtRsrWxDds) (ExamPro, 21 min).
    - Official talks: [Prompting 101](https://www.youtube.com/watch?v=ysPbXH0LpIE), [Claude Code best practices](https://www.youtube.com/watch?v=gv0WHhKelSE) and [MCP 201](https://www.youtube.com/watch?v=HNzH5Us1Rvg) from Code w/ Claude, and [How We Build Effective Agents](https://www.youtube.com/watch?v=D7_ipDqhtwk).

  Community videos are not Anthropic material. Where a video and the docs disagree, trust the docs.

# Sources used for this guide set

- Educative, *Claude Certified Architect Certification: Complete Guide* (Nov 2026).
- Udacity, *The Claude Certified Architect exam explained by someone who passed it* (Jul 2026).
- K. Manchikanti, *Claude Certified Architect domains* (ogkranthi.github.io).
- Anthropic, *Four role-based Claude certifications* (Jul 2026).
- Anthropic documentation and engineering posts listed above, read 2026-12-07.

Product details change quickly: hook event lists, permission modes, model IDs and API parameters all move. Where the docs and an older prep source disagree, trust the docs, and also trust the official exam guide's framing.
