---
title: "Domain 3 — Prompt Engineering & Structured Output"
subtitle: "Claude Certified Architect – Foundations · Study Guide 3 · 20% of the exam (~12 questions)"
date: "Prepared December 7, 2026"
---

# What the exam tests

This domain is the primary one for **Structured Data Extraction** and **Claude Code for CI/CD**, and it also appears in **Code Generation**. Expect questions on:

1. **Production system prompts**: role, task, explicit criteria, output contract, edge-case handling.
2. **Explicit review and evaluation criteria**, as opposed to vague instructions such as "be thorough".
3. **Few-shot examples** vs. **chain-of-thought / extended thinking**: when each helps and what each costs.
4. **Structured output** with JSON schemas (`output_config.format`), strict tool use, and tool use as a structuring mechanism.
5. **Validation-and-retry loops**: syntactic vs. **semantic** validation, specific error feedback, retry caps.
6. **Batch processing** (Message Batches API) for large offline workloads.
7. **Multi-pass review** designs (generate → critique → revise; focused passes).

# Core concepts

## 1. Production system prompts are specifications

A production prompt is a **contract**, not a vibe. Anthropic's context-engineering advice is to write at the **"right altitude"**: specific enough to guide behavior, but not brittle hard-coded if/else logic. Organize the prompt into clear sections with XML tags or Markdown headers.

```text
<role>You are a claims-intake analyst for Acme Insurance.</role>

<task>Extract the fields defined in the schema from the claim email.</task>

<rules>
- Only extract values explicitly present in the document. Never infer or guess.
- If a field is missing, return null and add the field name to missing_fields.
- Dates: ISO 8601 (YYYY-MM-DD). Currency: number + ISO code.
- If the document is not an insurance claim, set doc_type="other" and stop.
</rules>

<examples> ...2-4 diverse, canonical examples... </examples>
```

**Principles that show up on the exam:**

- **Be explicit about criteria.** "Review for bugs" produces noise. "Report only: null dereferences, unhandled errors, SQL built from string concatenation, and auth checks missing on routes under /admin. Ignore style." produces signal.
- **Say what to do, not only what to avoid.** Give the *reason* behind a rule: Claude generalizes from explanations.
- **Define the escape hatch.** Say what to output when data is missing or the input is out of scope (null, `"unknown"`, a flag). This prevents fabricated values.
- **Put long documents first and the instructions or question after them** for long-context tasks. Wrap documents in tags (`<document>`) with metadata.
- **Ask for quotes or evidence first** when extracting from long documents. It grounds the answer and makes it verifiable.

::: video
**Watch**

- [Prompting 101 (Code w/ Claude)](https://www.youtube.com/watch?v=ysPbXH0LpIE) (official Anthropic channel, 24 min). *Anthropic's Applied AI team builds a production prompt step by step.*
- [Ep 14: Prompt Engineering: Explicit Criteria & False Positives](https://www.youtube.com/watch?v=HqwULqy1egw) (Peace Of Code, 34 min). *Categorical criteria, severity levels, disabling noisy categories.*
:::

## 2. Few-shot vs. chain-of-thought

| Technique | Helps with | Costs | Use when |
|---|---|---|---|
| **Few-shot examples** (2–5, diverse, canonical) | Format, tone, edge-case handling, label boundaries | Input tokens on every call (cacheable) | The output *shape or style* is inconsistent, or ambiguous cases need a precedent |
| **Chain-of-thought / extended thinking** | Multi-step reasoning, math, analysis, judgment | Output or thinking tokens, and latency | The *reasoning* is wrong: complex decisions, multi-step logic |
| **Neither, just clearer instructions** | Most failures | None | Always try this first |

- Few-shot examples should be **diverse**, so the model doesn't over-copy one surface pattern. Mark them clearly (`<example>`). Include tricky cases, such as a missing field returning null.
- Use **canonical examples, not a laundry list of rules.** A few well-chosen examples beat 40 bullet-point edge cases.
- **Extended thinking** (a `thinking` budget or effort setting) is the API-native chain of thought. For structured extraction you can let the model reason first, then produce the schema-bound output.
- **Chain of thought does not fix format problems.** Few-shot examples and schemas do. **Few-shot does not fix reasoning errors**; thinking or decomposition does.

::: video
**Watch**

- [Ep 15: Few-Shot Prompting Explained](https://www.youtube.com/watch?v=FbIcU6YFrhw) (Peace Of Code, 27 min). *Reasoning-driven examples, the 2–4 example rule.*
- [Zero-Shot, Few-Shot & Chain of Thought Explained](https://www.youtube.com/watch?v=sZIV7em3JA8) (Prof. Ryan Ahmed, 10 min). *General primer.*
:::

## 3. Structured output: three mechanisms

| Mechanism | How | Guarantees | Notes |
|---|---|---|---|
| **JSON outputs (structured outputs)** | `output_config: {"format": {"type": "json_schema", "schema": {...}}}` | Response text **conforms to the schema** (constrained decoding) | Best for "give me data back". Python SDK: `client.messages.parse(output_format=PydanticModel)` |
| **Strict tool use** | `"strict": true` on a tool definition | Tool `input` conforms to `input_schema` | Best when the structured data is an *action's arguments* |
| **Tool use as structured output** (classic pattern) | Define a tool such as `record_extraction` whose `input_schema` is your schema, and force it with `tool_choice: {"type":"tool","name":"record_extraction"}` | Well-formed JSON (strict when combined with `strict: true`) | Widely taught. Forced `tool_choice` (`any`/`tool`) is **not compatible with extended thinking**, so check model support. |

```python
import anthropic, json
client = anthropic.Anthropic()

invoice_schema = {
  "type": "object",
  "properties": {
    "vendor_name":    {"type": "string"},
    "invoice_number": {"type": "string"},
    "invoice_date":   {"type": ["string", "null"], "description": "YYYY-MM-DD"},
    "currency":       {"type": "string", "enum": ["USD", "EUR", "GBP", "OTHER"]},
    "total":          {"type": "number"},
    "line_items": {"type": "array", "items": {
        "type": "object",
        "properties": {"description": {"type": "string"},
                       "quantity": {"type": "number"},
                       "unit_price": {"type": "number"}},
        "required": ["description", "quantity", "unit_price"],
        "additionalProperties": False}},
    "missing_fields": {"type": "array", "items": {"type": "string"}}
  },
  "required": ["vendor_name", "invoice_number", "invoice_date", "currency",
               "total", "line_items", "missing_fields"],
  "additionalProperties": False
}

resp = client.messages.create(
    model="claude-sonnet-5-5",
    max_tokens=2048,
    system=SYSTEM_PROMPT,
    messages=[{"role": "user", "content": f"<document>{invoice_text}</document>"}],
    output_config={"format": {"type": "json_schema", "schema": invoice_schema}},
)
data = json.loads(resp.content[0].text)
```

**Schema limits to know** (structured outputs):

- **Supported:** object, array, string, number, integer, boolean and null types; `enum`; `const`; `anyOf`; `allOf`; `$ref`/`$defs`; `required`; `additionalProperties: false`.
- **Not supported (400 error):** recursive schemas, `oneOf` (use `anyOf`), `not`, numeric ranges (`minimum`/`maximum`) and string length limits. SDK helpers move unsupported constraints into descriptions, so **you validate them yourself**.
- **Incompatible** with citations and with assistant-message prefill.
- **Can still fail to conform** if `stop_reason` is `refusal` or `max_tokens` (truncated). Always check `stop_reason`.

::: key
**A schema guarantees *shape*, not *truth*.** Structured outputs make every response parse, but they cannot stop the model from putting the wrong vendor name in a perfectly valid `vendor_name` string. Semantic errors need **semantic validation**: cross-checks, source-grounding checks and business rules, plus a retry with specific feedback. This distinction is one of the most commonly tested ideas in the domain.
:::

::: video
**Watch**

- [Ep 16: Structured Output & JSON Schema](https://www.youtube.com/watch?v=CaDaLn7DcQ0&t=426s) (Peace Of Code, 36 min). *Start at 7:06; tool_use for structured output, tool_choice, schema design.*
:::

## 4. Validation-and-retry loops

**Two validation layers:**

1. **Syntactic or structural.** Does it parse and match the schema? With structured outputs this is mostly guaranteed, but still check `stop_reason`.
2. **Semantic and business rules:**
   - `sum(line_items) == total` (within rounding).
   - Dates are plausible (invoice date ≤ today).
   - The `vendor_name` string **appears in the source document**.
   - IDs match a known pattern.
   - Cross-field consistency holds.
   - The value agrees with a reference DB.

**The retry recipe:**

- Send back the **original document**, the **previous output** and the **specific validation errors**. Write "`total` 1,240.00 ≠ sum of line items 1,420.00; re-read the totals section" rather than "try again".
- **Cap retries** (typically 1–2). After that, **fail gracefully**: route to a human-review queue with the errors attached, or return a partial result with `missing_fields`/`low_confidence` flags.
- Log every failure type. Recurring failures point to a prompt, schema or source-quality fix upstream.
- **Who owns retries?** Put retry logic in **one place**, normally the orchestrator or pipeline, so retries aren't stacked (tool retries × agent retries × SDK retries).

```python
def extract_with_validation(doc: str, max_retries: int = 2) -> dict:
    messages = [{"role": "user", "content": f"<document>{doc}</document>"}]
    for attempt in range(max_retries + 1):
        resp = client.messages.create(model=MODEL, max_tokens=2048, system=SYSTEM_PROMPT,
            messages=messages,
            output_config={"format": {"type": "json_schema", "schema": invoice_schema}})
        if resp.stop_reason != "end_turn":
            raise ExtractionError(f"stop_reason={resp.stop_reason}")
        data = json.loads(resp.content[0].text)
        errors = semantic_checks(data, doc)   # sums, dates, vendor appears in doc...
        if not errors:
            return data
        messages += [
            {"role": "assistant", "content": resp.content[0].text},
            {"role": "user", "content":
                "Your extraction failed these checks:\n- " + "\n- ".join(errors) +
                "\nRe-read the document and return a corrected extraction. "
                "Use null for anything not present in the document."}]
    return send_to_human_review(doc, data, errors)   # fail gracefully
```

::: video
**Watch**

- [Ep 16: Structured Output & JSON Schema](https://www.youtube.com/watch?v=CaDaLn7DcQ0&t=1186s) (Peace Of Code, 36 min). *Start at 19:46; syntax vs. semantic errors, the self-correcting retry loop, when it fails.*
- [Taming LLMs with Pydantic: Parsing, Validating, and Guarding Output (PyBay 2025)](https://www.youtube.com/watch?v=eIy2aBPIg2g) (SF Python, 11 min).
:::

## 5. Batch processing (Message Batches API)

| Property | Value |
|---|---|
| Cost | **50% discount** on input and output. Stacks with prompt-caching discounts. |
| Size | Up to **100,000 requests or 256 MB** per batch |
| Latency | Asynchronous. Most batches finish in under 1 hour; the maximum is **24 hours**, after which unfinished requests expire. |
| Matching | Each request has a **`custom_id`**. Results can come back **in any order**, so match on `custom_id`. |
| Results | Available for 29 days. Each result is `succeeded`, `errored`, `canceled` or `expired`; only succeeded results are billed. |
| Not suited for | Interactive or latency-sensitive work, or multi-turn client-tool loops (each request is processed independently) |

```python
batch = client.messages.batches.create(requests=[
    {"custom_id": f"inv-{doc.id}",
     "params": {"model": MODEL, "max_tokens": 2048, "system": SYSTEM_PROMPT,
                "messages": [{"role": "user", "content": f"<document>{doc.text}</document>"}],
                "output_config": {"format": {"type": "json_schema", "schema": invoice_schema}}}}
    for doc in documents])
# poll client.messages.batches.retrieve(batch.id).processing_status until "ended"
for result in client.messages.batches.results(batch.id):
    if result.result.type == "succeeded":
        handle(result.custom_id, result.result.message)
    else:
        requeue(result.custom_id, result.result)   # retry errored/expired
```

**Decision rule:** if nobody is waiting on the answer (nightly extraction, backfills, offline evals, bulk classification, large-scale test generation), use **batches**. Cut cost further by putting the shared system prompt and examples first and **caching** them. If a user or a CI gate is waiting, use the regular synchronous API.

::: video
**Watch**

- [Ep 17: Batch API & Multi-Pass Review](https://www.youtube.com/watch?v=BXs7QoLQxX0&t=316s) (Peace Of Code, 34 min). *Start at 5:16; batch vs. synchronous decision rule, custom_id.*
:::

## 6. Multi-pass review designs

- **Generate → critique → revise** (evaluator–optimizer). Works when there are *clear, explicit* criteria for the critic.
- **Focused passes.** Separate passes for security, correctness and performance outperform one "review everything" pass, and each pass can have its own few-shot examples.
- **Independent verification.** A second call (or a deterministic check) verifies claims against the source, and does not just re-read its own output.
- **Self-consistency / voting.** Run the same classification N times and take the majority, or flag disagreement for human review. It costs N×, so use it for high-stakes, low-volume decisions.
- **LLM-as-judge** with a rubric and a clear scale for evaluating outputs at scale. Spot-check the judge against human labels.

::: video
**Watch**

- [Ep 17: Batch API & Multi-Pass Review](https://www.youtube.com/watch?v=BXs7QoLQxX0&t=1246s) (Peace Of Code, 34 min). *Start at 20:46; the self-review trap, independent reviewers, depth-then-breadth.*
:::

# Exam traps (Domain 3)

::: trap
- **"Make the schema stricter" (enums, patterns) to fix semantic errors.** It can't make a wrong-but-valid value right. An enum of known vendors breaks on every new vendor.
- **"Raise `max_tokens`" or "use a bigger context window"** for accuracy problems that have nothing to do with truncation.
- **Retrying with "try again"** and no specific error feedback, or retrying with no cap.
- **Asking for JSON in prose ("respond only with JSON")** and regex-parsing it, when structured outputs or strict tools are available.
- **Adding chain of thought to fix inconsistent formatting** (that needs few-shot examples or a schema), or adding examples to fix a reasoning error (that needs thinking or decomposition).
- **The synchronous API for 200k overnight documents.** Batches give 50% off.
- **Batches for a user-facing chat feature.** Up to 24 hours of latency.
- **Prefill combined with structured outputs** (incompatible), or assuming `enum` casing is guaranteed (compare case-insensitively).
- **Having the model do arithmetic checks** that code can do deterministically.
:::

# Hands-on lab: Invoice extraction pipeline

::: lab
**Goal:** about 5 hours. Build a pipeline that turns 30 messy invoices (generate them, include edge cases) into validated JSON.

1. **Schema + prompt (1 hr).** Write the schema above and a sectioned system prompt with null-handling rules. Add 3 diverse few-shot examples, including one with a missing date.
2. **Two mechanisms (45 min).** Implement the extraction with `output_config.format` and again with a forced tool that has `strict: true`. Compare the outputs and the code complexity.
3. **Semantic validation (1 hr).** Implement `semantic_checks`: the line-item sum equals the total, the date is plausible, the vendor appears in the document text, and the currency is valid.
4. **Retry loop (45 min).** Add the specific-feedback retry, capped at 2 attempts, with a human-review queue. Seed 5 invoices designed to fail (a total that doesn't match, a vendor only in the logo alt-text) and measure how many retries fix them.
5. **Batch (1 hr).** Run all 30 through the Message Batches API with `custom_id`s. Cache the system prompt and examples. Compare cost and latency with the synchronous run.
6. **Report.** Record the accuracy before and after semantic validation, the retry success rate and the cost per document. These are the tradeoffs the exam asks about.
:::

<div class="pagebreak"></div>

# Scenario practice questions

::: question
**Q1. (Structured Extraction)** An invoice pipeline uses structured outputs with a strict JSON schema. 100% of outputs parse, but a spot check finds the wrong vendor name in 6% of invoices. What is the best fix?

1. Make `vendor_name` an enum of known vendors.
2. Switch to a model with a larger context window.
3. Raise `max_tokens`.
4. Add semantic validation (for example, verify that the extracted vendor appears in the source and matches the remit-to block) and retry with the specific discrepancy, routing to human review after the cap.
:::

::: question
**Q2. (Structured Extraction)** Outputs are formatted inconsistently: dates appear as "Jan 5", "05/01/2026" and "2026-01-05", and some responses wrap the JSON in prose. What is the most effective fix?

1. Ask the model to "think step by step."
2. Use structured outputs (JSON schema) and specify the ISO 8601 format in the schema description and the instructions, with an example.
3. Run each extraction three times and vote.
4. Post-process with regexes for each date format.
:::

::: question
**Q3. (CI/CD)** A pipeline must classify 250,000 historical support tickets by tomorrow morning for a reporting job. Cost matters. What should the team use?

1. Synchronous Messages API calls with 50 concurrent workers.
2. A Claude Code headless session per ticket.
3. The Message Batches API, with the shared system prompt and few-shot examples cached, and results matched by `custom_id`.
4. One giant prompt containing all the tickets.
:::

::: question
**Q4. (Prompting)** A classifier mislabels borderline "billing vs. account access" tickets. The instructions define the categories clearly. Which change most directly helps?

1. Add 3–5 diverse few-shot examples, including borderline cases with the correct labels.
2. Raise the temperature.
3. Add "be accurate" to the prompt.
4. Use JSON mode.
:::

::: question
**Q5. (Prompting)** An agent produces well-formatted risk assessments, but its conclusions are often logically wrong on multi-factor cases. What is the best change?

1. Add more format examples.
2. Shorten the system prompt.
3. Tighten the JSON schema.
4. Enable extended thinking (or ask for reasoning before the final structured answer) so it works through the factors before concluding.
:::

::: question
**Q6. (Validation-retry)** Which retry message is most likely to produce a corrected extraction?

1. "That was wrong. Try again."
2. "Please be more careful this time."
3. "Validation failed: `total` (1,240.00) does not equal the sum of `line_items` (1,420.00). Re-read the totals section of the document and correct the extraction; use null if a value is not present."
4. Resubmit the identical request at a higher temperature.
:::

::: question
**Q7. (Validation-retry)** After two specific-feedback retries, an extraction still fails semantic checks. What should happen next?

1. Retry indefinitely until it passes.
2. Accept the last output silently.
3. Fail gracefully: send the document, the last output and the validation errors to a human-review queue (or return a partial result with flags).
4. Switch to a different model and retry 10 more times.
:::

::: question
**Q8. (CI review)** A code-review prompt says "Review this PR thoroughly." It produces 40 comments per PR, mostly style nitpicks. What is the best fix?

1. "Be less verbose."
2. Use a larger model.
3. Limit it to 5 comments.
4. Define explicit criteria (which bug classes and security issues to report, what to ignore), require a severity and a confidence for each finding, and report only high-confidence issues, optionally as focused separate passes.
:::

::: question
**Q9. (Schema design)** A schema uses `oneOf` for a polymorphic `payment` field and `minimum: 0` on amounts. Requests return 400 errors with structured outputs. What should you do?

1. Use `anyOf` instead of `oneOf`, move the numeric constraint into the description, and validate `amount >= 0` in code.
2. Drop structured outputs and ask for JSON in the prompt.
3. Use `not` to exclude negatives.
4. Make the schema recursive.
:::

::: question
**Q10. (Multiple response: choose TWO)** For a nightly job that extracts fields from 80,000 contracts with an identical 6,000-token system prompt and examples, which two choices reduce cost the most without hurting quality?

1. Use the Message Batches API.
2. Put the shared system prompt and examples first and mark them for prompt caching.
3. Lower `max_tokens` to 50.
4. Remove the few-shot examples.
5. Ask the model to "be concise."
:::

<div class="pagebreak"></div>

# Answer key and explanations

::: answer
**Q1 — D.** The schema already guarantees structure, so the remaining errors are about **meaning**. Semantic validation plus a specific retry, with human review as the backstop, fixes that. A is tempting but fails on every vendor not yet in the enum. C and B don't address the failure.

**Q2 — B.** Format inconsistency is exactly what schemas and examples fix. Chain of thought (A) doesn't fix format. C costs 3× for little gain. D is brittle post-hoc patching.

**Q3 — C.** Offline, high-volume and cost-sensitive work is the textbook batch case: 50% off, with caching stacked on top. A costs twice as much and hits rate limits. D blows past the context window and degrades quality.

**Q4 — A.** Label-boundary ambiguity is best resolved with precedents: diverse examples, including borderline ones. B and C don't help. D is about format, not labels.

**Q5 — D.** A *reasoning* error calls for thinking time or reasoning before answering. A and C address format, which is already fine.

**Q6 — C.** Specific, actionable feedback naming the failed check and where to look. A and B give the model nothing to fix. D is random.

**Q7 — C.** Cap the retries, then degrade gracefully with context for a human. Infinite retries (A) waste money. Silent acceptance (B) corrupts data.

**Q8 — D.** Vague criteria produce noise. Explicit criteria, a confidence threshold and severity are the proportionate fix. C is arbitrary. B is the model-swap distractor.

**Q9 — A.** Know the supported schema subset: `anyOf` yes, `oneOf`/`not`/recursion/numeric ranges no. Enforce unsupported constraints in your own validation.

**Q10 — A and B.** Batch (50%) and caching (cache reads at a fraction of input price) stack. C truncates outputs. D hurts quality. E barely matters.
:::

<div class="pagebreak"></div>

::::: cheatsheet

# Cheat sheet — Domain 3 (20%)

## Production prompts
- Sections in XML or Markdown: role, task, rules, examples, output contract.
- Write at the "right altitude", give **explicit criteria**, and give the *why* behind rules.
- Define the escape hatch (null, `missing_fields`, "other") so the model doesn't fabricate.
- Long documents first, instructions last. Ask for quotes or evidence first.

## Few-shot vs. chain of thought
- **Few-shot** (2–5 diverse, canonical examples) fixes **format, style and label boundaries**.
- **Chain of thought / extended thinking** fixes **reasoning errors**. It costs tokens and latency.
- Try clearer instructions first. Canonical examples beat long lists of rules.

## Structured output
- `output_config.format = {type: "json_schema", schema}` makes the response text conform.
- `strict: true` on a tool makes the tool input conform. Forced `tool_choice` (`tool`/`any`) is the classic "tool as structured output" pattern; it doesn't work with extended thinking.
- Supported: `enum`, `const`, `anyOf`, `allOf`, `$ref`, `required`, `additionalProperties: false`.
- **Not** supported: `oneOf`, `not`, recursion, min/max, string length. Validate those in code.
- Incompatible with prefill and citations. Still check `stop_reason` (`refusal`, `max_tokens`).
- **A schema guarantees shape, not truth.**

## Validation and retry
- Layer 1 is schema validity. Layer 2 is **semantic**: sums, dates, the value appears in the source, cross-field checks, reference data.
- Retry with the **document, the previous output and the specific errors**. Cap at 1–2. Then go to **human review** or return flagged partial results.
- Retries live in **one owner** (the orchestrator). Log the failure types.

## Batches
- **50% off**, at most 100k requests or 256 MB, finishes within **24 hours** (usually under 1 hour), `custom_id` matching, results in any order, kept 29 days.
- Use when nobody is waiting. Stacks with caching. Not for interactive work or multi-turn client-tool loops.

## Multi-pass
- Generate → critique → revise with explicit criteria. Focused passes beat one big pass.
- Independent verification against the source. Voting for high-stakes, low-volume decisions.
- LLM-as-judge with a rubric, spot-checked against human labels.

:::::
