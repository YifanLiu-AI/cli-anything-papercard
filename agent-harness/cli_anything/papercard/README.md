# CLI Anything · Paper Card

Turn paper source material into readable Chinese research cards: direct Sonnet text generation, original method figures, 16-section deep reading, and a compact 14px React/shadcn interface.

## Install the CLI and optional skill

```bash
git clone https://github.com/YifanLiu-AI/cli-anything-papercard.git
cd cli-anything-papercard
uv tool install --python 3.12 -c requirements.lock ./agent-harness
cli-anything-papercard --help
```

Python 3.11+, Node.js and npm are required. macOS and Linux are supported; project locking currently uses `fcntl`.

If you use an agent, install the skill instructions separately.

```bash
npx skills add YifanLiu-AI/cli-anything-papercard --skill cli-anything-papercard
```

## Generate cards

Choose the paper and original method image first. Replace the example paths, ID and title with your own. Inspect the dry run before using the [configured model service](#model-credentials). A `call` plan sends paper text, structural evidence and the figure caption to the service and may incur charges. The image file is embedded locally at export.

```bash
cli-anything-papercard project init ./cards
cli-anything-papercard -p ./cards backend install
cli-anything-papercard source inspect /path/to/paper.html
cli-anything-papercard -p ./cards paper add /path/to/paper.html --id 2607.15275 --name RoboTTT --figure /path/to/method.png
cli-anything-papercard -p ./cards --dry-run run
cli-anything-papercard -p ./cards run
```

`paper add` also accepts an arXiv ID or arXiv/alphaXiv link and downloads arXiv HTML. Choose the original method figure explicitly with `--figure PATH_OR_URL` or `--figure-index N`; the latter is an image-list position, not the paper's Figure number. Text input also needs an explicit original figure. PDF import is not built in: prepare reliable text with the upstream nature-paper-card tools first.

Inspect `cards/sources/ID/inventory.json` for headings, captions, table rows and equations. The rows preserve text in HTML cell order. Use the original paper to interpret merged cells and check units. Both inspection and import resolve relative image paths against the first HTML `<base href>`, if present. Click the method image in the exported HTML to open the embedded full-size PNG offline.

Use a versioned arXiv or alphaXiv URL to fetch a specific revision. The display label follows `--version`, then the requested revision, the resolved download URL and finally an unambiguous version in the text. Without that evidence the card shows `版本未知` and links to the unversioned paper.

If you already have a compatible response, run `cli-anything-papercard -p ./cards response import ID response.json` before `run`. The dry run should now show `reuse`.

The result is `cards/output/论文卡片.html`, an offline, self-contained page, plus `inline.html`, Markdown and individual cards. Full original figures stay visible; the 16-section record expands on demand.

## Model credentials

The CLI calls `claude-sonnet-5-5` through the Anthropic Messages protocol as a text-only LLM. It sends no tool definitions and launches no coding agent. The default named channels are `SJK`, then `SJC`; these are configuration labels, not bundled accounts or endorsed services. A compatible endpoint must actually provide the requested model.

Load credentials from your private environment or secret manager:

- `PAPERCARD_SJK_BASE_URL` and `PAPERCARD_SJK_API_KEY`;
- optional `PAPERCARD_SJC_BASE_URL` and `PAPERCARD_SJC_API_KEY` for fallback.

Do not place real keys in project files, repository files or command history. Alternatively, the CLI can read matching channel entries from your own CC Switch database in read-only mode. No credentials are included here. An upstream model field is a reported identity, not independent model attestation.

## Commands

```text
project init / status / channels / undo / redo
source inspect / check
paper add / list / remove
response import
generate [--id ID] [--force]
audit
build
run
doctor
backend install
preview recipes / capture / latest
repl
```

Global flags precede commands: `--project/-p`, `--json`, `--dry-run`. Failures produce nonzero exit codes. Mutations save automatically under an exclusive project lock. Undo/redo changes catalog/configuration only; it never deletes generated files or refunds API calls.

`run` reuses valid responses. If an existing response no longer matches its sources/prompt, it stops rather than silently purchasing another generation; review it and explicitly use `generate --force`. Structural errors stop export. The upstream auditor's warnings remain visible. Neither schema checks nor screenshots certify scientific correctness: review claims, numbers, baselines and source locators.

## Preview

```bash
cli-anything-papercard -p ./cards --json preview capture --width 728
cli-anything-papercard -p ./cards --json preview capture --width 390 --dark
cli-anything-papercard -p ./cards --json preview latest
```

These use real, isolated headless Chromium to check navigation, original images, 14px prose and page overflow. A CLI-Anything Preview Bundle contains PNG, offline HTML and JSON checks. Use `_manifest_path` / `_bundle_dir` to inspect it; if installed, `cli-hub previews inspect BUNDLE_DIR` is also supported. No preview server or live session is started.

Set `PAPERCARD_BROWSER_EXECUTABLE` to your existing Chromium/Chrome executable, or install the Playwright-managed browser with the Python environment containing this CLI. It never attaches to your daily browser session.

## Check reading notes offline

Open the repository's `examples/Review.html` in a browser to try an editable
practice card with synthetic data. You can also check quotations and the
numbers in a result against a local text file. From the repository root:

```bash
cli-anything-papercard --json source check examples/notes.json --source examples/example.txt
cli-anything-papercard --json source check examples/notes.json --source examples/example.txt --html my-review.html
```

For a paper already in your project, use `-p ./cards` and replace `--source PATH`
with `--id ID`. The optional report contains the full source. Review each quote,
its interpretation and units yourself. This local step is independent of model
responses, the renderer and paid generation.

## Development and tests

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.lock
uv pip install --python .venv/bin/python --no-deps -e ./agent-harness
CLI_ANYTHING_FORCE_INSTALLED=1 PATH="$PWD/.venv/bin:$PATH" .venv/bin/python -m pytest agent-harness/cli_anything/papercard/tests -v -k "not actual_backend"
```

The command above uses synthetic fixtures and exercises source import, generation planning, the upstream auditor and Markdown assembly. To include the real Node UI and Chromium previews, install the locked backend and Chromium, set `PAPERCARD_TEST_NODE_ROOT` to the installed Node directory and omit the `-k` filter. The tests make no paid model requests. The original local workflow was additionally checked against six full papers and their actual saved Sonnet responses; that private corpus is not distributed here. Current live channel availability is not guaranteed by those past calls.

## Upstream and licensing

- `nature-paper-card` v1.2.0: Yuan1z0825/nature-skills, snapshot `9bd1d0823f564752f0dcc701f9bd3a0001fffdc5`; Apache-2.0. Auditor code is vendored without modification.
- Official shadcn/ui components and Typeset: MIT; license retained under package resources.
- CLI-Anything ReplSkin and Preview Bundle helper: upstream license retained under package resources.
- Wrapper code: MIT. See `LICENSE` and `THIRD_PARTY_NOTICES.md`.

This is an independent workflow wrapper, not an official Nature, Anthropic, Vercel or CLI-Anything product.

## Version 1.1.0: reading hierarchy

Insight/method uses teal, evidence blue, interpretation purple and boundaries amber, with explicit text labels. Result columns are selected by their header meaning rather than assuming the last column is positive evidence. Sparse phrase-level emphasis highlights 2–3 exact phrases per method paragraph while preserving the sentence and data. New responses may provide `card.emphasis` with three method phrase lists and up to two takeaway phrases; validation rejects text that is absent from its paragraph. Older responses remain readable, and the original six cards retain curated phrase selections. There are no left-edge colour bars or whole-paragraph bolding.
