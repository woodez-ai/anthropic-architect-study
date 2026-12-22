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

## Turning photographed notes into a PDF (`notes-to-pdf` skill)

This repo includes a [Claude Code](https://claude.com/claude-code) project skill, [`.claude/skills/notes-to-pdf/`](.claude/skills/notes-to-pdf/SKILL.md). It turns a folder of photographed or scanned note pages into one PDF that is easy to read, with:

- a cover page with author credit
- a clickable table of contents
- one chapter per question, with numbered sections, tables and Key Takeaways boxes
- each diagram redrawn as a clean vector graphic

**You need:** Claude Code, Google Chrome (in `/Applications`) and Python 3. The skill installs `pypdfium2` and `pillow` into a temporary virtual environment. It uses them to render the finished pages and check them.

**To use it:**

1. Put the images in a folder of their own, in page order. For example, `study-guides/study-guide-page-images/part3/`.
2. Start Claude Code in this repo and ask, for example:
   > make a PDF from the images in study-guides/study-guide-page-images/part3
   
   You can also type `/notes-to-pdf`.
3. Answer Claude's setup questions. The recommended answers are marked:
   - **Privacy:** private copy, never committed.
   - **Diagrams:** redrawn cleanly, or cropped photos.
   - **Text:** faithful with typos fixed, or expanded.
4. Claude then:
   - transcribes each page into `study-guides/private/<name>/pages/p<NN>.py`
   - builds the PDF and renders every page to check its layout
   - uploads the PDF to the "Anthropic Study" Google Drive folder
   - reports any parts of the original that were illegible or contained errors

**To rebuild after editing a page:**

```bash
cd study-guides/private/<name> && python3 -I build.py
```

**Privacy:** if the notes are someone else's work, keep them out of this public repo. Make sure `.git/info/exclude` lists `study-guides/private/` and `study-guides/study-guide-page-images/` (the skill checks this). Then neither the images nor the generated PDFs can be committed. The cover's title and credit text come from `book.json` in the output folder.

## Auto-uploading new PDFs to Google Drive (hook)

[`.claude/settings.json`](.claude/settings.json) registers a Claude Code `PostToolUse` hook that runs [`.claude/hooks/pdf-drive-sync.sh`](.claude/hooks/pdf-drive-sync.sh) after each command Claude runs. When a PDF under `study-guides/` has been created or rebuilt since the last check, the hook asks Claude to upload it to your Google Drive folder with the Google Drive connector:

- If a same-named file with the same size is already there, Claude skips it.
- Otherwise Claude uploads the new file and moves the old copy to the trash.

The hook does nothing until you opt in. To turn it on, connect the Google Drive connector in Claude, then put your folder's ID (the last part of its Drive URL) in your git-ignored `.claude/settings.local.json`:

```json
{ "env": { "PDF_DRIVE_FOLDER_ID": "<your-folder-id>" } }
```

**Notes:**

- The hook keeps its state in `.git/pdf-drive-sync.stamp`. On the first run it only starts tracking, so existing PDFs aren't uploaded.
- It only notices PDFs built while Claude is running commands. A build you run in your own terminal is picked up after Claude's next command.
- The connector can't overwrite a file in place, so each updated PDF gets a new Drive link.
