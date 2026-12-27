---
name: cli-anything-papercard
description: 将论文原文生成易读的中文精读卡，包含原始方法流程图、段内关键词加粗、颜色分层、16节证据分析、14px紧凑HTML与Markdown。适用于论文卡片、论文精读、批量阅读；Sonnet通过纯Messages API写文案，CLI负责语料、审计、模板与预览。
---

# Paper Card CLI

Use this skill when the user asks to turn a paper's reliable source text into a readable Chinese research card, rebuild existing cards, or inspect/export the corresponding HTML/Markdown.

## Install the executable

Installing this skill installs instructions, not the Python executable. If `cli-anything-papercard` is absent, install it from the public repository:

```bash
uv tool install 'git+https://github.com/YifanLiu-AI/cli-anything-papercard.git#subdirectory=agent-harness'
cli-anything-papercard --help
```

Requires Python 3.11+, Node.js and npm; macOS/Linux project locking uses `fcntl`. If `uv` is unavailable, clone the repository and install `./agent-harness` into an isolated Python environment. The package is not published on PyPI.

## Core behavior

- Sonnet 5.5 writes the scientific prose through a plain Anthropic Messages API request. Send no tool definitions, launch no Claude Code/Pi/subagent, and do not silently substitute another model.
- The CLI prepares input, validates source-linked structure, calls the original nature-paper-card auditor, and builds the real React/shadcn template.
- Preserve full original method/architecture figures; show them by default after methods and before evidence. Do not invent or crop a scientific flowchart.
- Use the established 14px serif typography and compact spacing. Keep all 16 deep-reading sections available without requiring every section open at once.
- Visually separate insight/method (teal), evidence (blue), interpretation (purple), and evaluation boundaries (amber). Use text labels as well as colour; no decorative left-edge bars.
- Inside method paragraphs, emphasize only 2–3 short phrases about structure, operation or conditions (e.g. “每个 DiT 层”, “一步梯度更新”). Keep the original sentence and data intact; do not bold whole sentences or every technical term. The optional `card.emphasis` maps exact source phrases to their paragraph; legacy responses without it still render.
- Distinguish source facts, author-stated limitations, reader analysis and hypotheses. Structural audit success is not a claim that scientific facts were independently verified.

## First workflow

```bash
cli-anything-papercard --json project init /absolute/path/cards
cli-anything-papercard -p /absolute/path/cards --json backend install
cli-anything-papercard source inspect /absolute/path/paper.html
cli-anything-papercard -p /absolute/path/cards paper add /absolute/path/paper.html --id 2607.15275 --name RoboTTT --figure /absolute/path/method.png
cli-anything-papercard -p /absolute/path/cards --json --dry-run run
cli-anything-papercard -p /absolute/path/cards --json run
```

The paper ID above is an example; use the actual input paper identity and original figure. `paper add` also accepts arXiv IDs and arXiv/alphaXiv links, fetching arXiv HTML. `--figure-index N` selects the Nth image listed in the source, not the paper's Figure number. For saved HTML, use `source inspect` first. `--version` can record the precise source version.

PDF is not directly parsed by this CLI. Use upstream nature-paper-card's original `prepare_paper.py` to obtain reliable material first; do not invent PDF page numbers. Text-only sources require an explicit original figure and honest source-completeness limitations.

## Credentials

The names `SJK` and `SJC` are user-configured channel labels. No accounts, endpoint URLs or keys are distributed. A compatible endpoint must provide `claude-sonnet-5-5`.

Load `PAPERCARD_SJK_BASE_URL` and `PAPERCARD_SJK_API_KEY` from the user's authorized private storage; optionally configure corresponding `PAPERCARD_SJC_*` variables. Alternatively, use read-only matching entries in the user's CC Switch database. Never print keys, put them in project files, or inline them into logged commands. No endpoint probing or paid generation is needed merely to install the skill.

## Commands and state

Global flags precede commands: `--project/-p DIR`, `--json`, `--dry-run`. JSON command errors appear on stdout with nonzero exit status.

| Command | Purpose |
| --- | --- |
| `project init DIR [--from BASELINE] [--node-root DIR]` | Empty project or an explicitly supplied compatible baseline |
| `project status` | Sources, reuse state, configuration and output |
| `project channels SJK SJC` | Explicit channel attempt order |
| `project undo` / `project redo` | Catalog/config changes only; never delete artifacts or reverse fees |
| `source inspect FILE` | Local HTML structure, captions and image list |
| `source check NOTES (--source FILE or --id ID) [--html NEW.html]` | Offline check against a local text file or an imported paper. A new HTML report includes the full source. |
| `paper add SOURCE ...` / `paper list` / `paper remove ID` | Manage source catalog; removing keeps files |
| `response import ID FILE.json` | Import existing model JSON with truthful provenance |
| `generate [--id ID] [--force]` | Text-only Sonnet generation; reuse valid responses |
| `audit` | Original upstream structure/provenance auditor |
| `build` | Actual React/Typeset/esbuild/Tailwind HTML and Markdown |
| `run` | Missing generation → audit → build |
| `doctor` / `backend install` | Inspect/install real locked build dependencies |
| `preview recipes/capture/latest` | Actual headless Chromium preview bundles |
| `repl` | Interactive command loop; exit with `exit` |

`--dry-run` does not write or send network requests. If an existing response becomes stale or incompatible, stop and explain it; only explicit `generate --force` reissues it. Do not retry successful papers to obtain more installation telemetry or to make a test appear live. Normal channel fallback is limited to configured SJK/SJC, once each.

Outputs are under project `output/`: `论文卡片.html`, `inline.html`, `论文卡片.md`, `cards/`, and `provenance.json`. Model responses and safe metadata remain in `responses/`; imported data must not be presented as a new model invocation. An upstream model field is a self-reported identity.

## Preview

```bash
cli-anything-papercard -p /absolute/path/cards --json preview capture --width 728
cli-anything-papercard -p /absolute/path/cards --json preview capture --width 390 --dark
cli-anything-papercard -p /absolute/path/cards --json preview latest
```

The producer uses real isolated headless Chromium and returns `_manifest_path`, `_bundle_dir`, PNG, offline HTML and checks JSON. It checks navigation, loaded original figures, 14px body text and whole-page overflow. Configure `PAPERCARD_BROWSER_EXECUTABLE` to an installed Chromium/Chrome binary, or install Playwright Chromium in the executable's Python environment. Never attach to a user's daily browser session.

Consumer: open the artifact HTML directly, or use `cli-hub previews inspect BUNDLE_DIR` / `cli-hub previews html BUNDLE_DIR` when cli-hub is installed. No live/diff service is implemented. In hosts supporting inline HTML, use that host's own preview/render tool with `output/inline.html`; do not start a server just for display.

## Verification boundaries

Review the paper's numeric results, denominators, figure choice, baseline fairness, training/inference distinction and author limitations. The auditor checks structure and locators, not truth; keep source-bundle and keyword warnings visible. Record missing materials instead of filling them speculatively. Research candidates need a falsifiable hypothesis, controls and failure modes; novelty remains unverified without a separate search.

Repository documentation and license notices: `https://github.com/YifanLiu-AI/cli-anything-papercard`.


## Reviewing existing notes offline

For a reading group that wants to verify quotes without calling a model, use
`cli-anything-papercard -p cards --json source check notes.json --id PAPER_ID`.
Use `--source paper.txt` instead of `--id` for standalone text. The JSON has
a `title` and a `notes` array. Each row contains `type` (result, analysis or
question), `claim`, an exact one-line `quote` and an optional one-based `line`.
Read each flagged row. Only result rows check numeric tokens. Always review
units, direction and interpretation yourself. Keep these notes separate from
model responses. Ask before sharing a report containing the source.
