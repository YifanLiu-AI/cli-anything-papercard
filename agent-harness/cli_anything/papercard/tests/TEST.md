# Public test plan

Synthetic fixtures are explicitly labeled and do not represent a real paper or model generation. The original release tests cover arXiv identifiers, no-write/no-network dry-run, JSON error exit codes, channel history and locks, incomplete/empty SSE, HTML figure inventories, and an installed-command end-to-end workflow with a real upstream auditor, real Node renderer, and actual Chromium previews at 728px light / 390px dark.

No paid LLM request is made. E2E requires the actual build dependencies and Chromium and fails if they are absent. Set PAPERCARD_TEST_NODE_ROOT to an existing compatible locked Node environment, or install the backend into the default user cache. A paper corpus or credentials are not needed.

Local reference development also ran 23 checks over real saved paper sources and real saved Sonnet responses; that private corpus is not shipped or required here. Public synthetic tests do not claim to reproduce scientific results.

## Current offline coverage

Run `python -m pytest -v agent-harness/cli_anything/papercard/tests -k "not actual_backend"` from a checkout with the locked Python dependencies installed. The source tests exercise saved HTML fragments, caption and table extraction, revision selection, explicit image choice, text-only request preparation, saved-response reuse, stale input detection, the bundled audit script and Markdown assembly. Review tests cover reading notes and repeated references to the same image.

## Historical release results

7 tests passed on macOS / Python 3.12.12. The installed CLI, original audit, esbuild/Tailwind build and both Chromium viewport modes were exercised.

```text
agent-harness/cli_anything/papercard/tests/test_core.py::test_id_validation PASSED [ 14%]
agent-harness/cli_anything/papercard/tests/test_core.py::test_dry_run PASSED [ 28%]
agent-harness/cli_anything/papercard/tests/test_core.py::test_json_failure PASSED [ 42%]
agent-harness/cli_anything/papercard/tests/test_core.py::test_channels_undo_and_lock PASSED [ 57%]
agent-harness/cli_anything/papercard/tests/test_core.py::test_stream_rejects_incomplete_and_empty PASSED [ 71%]
agent-harness/cli_anything/papercard/tests/test_core.py::test_html_inventory PASSED [ 85%]
agent-harness/cli_anything/papercard/tests/test_core.py::test_actual_backend_with_synthetic_input PASSED [100%]
============================== 7 passed in 6.69s ===============================
```

## v1.1.0 visual hierarchy

7 public tests passed. New assertions verify exact phrase validation rejects invented emphasis and actual Chromium renders three inline strong phrases without changing paragraph text. Original 728px light / 390px dark checks remain enabled. No model requests were sent.
