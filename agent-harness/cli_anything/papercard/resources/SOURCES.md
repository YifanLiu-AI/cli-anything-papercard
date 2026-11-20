# Frozen backend provenance

- Source workflow: `accepted local reference workflow`, accepted by user 2026-11-20.
- React card source, styles, density styles and Messages prompt are frozen copies. CLI adaptations remove hard-coded six-paper counts and old per-paper factual reminders from the reusable prompt. Scientific prose from existing model returns is preserved.
- UI source: official shadcn/ui components and Typeset as vendored by `original shadcn reference project`, plus that project's exact npm package lock. Original source/license records remain in `ui/`.
- nature-paper-card v1.2.0 and nature-shared terminology ledger: `Yuan1z0825/nature-skills`, snapshot `9bd1d0823f564752f0dcc701f9bd3a0001fffdc5`; Apache-2.0 LICENSE retained. Auditor code is unmodified.
- ReplSkin and preview bundle helpers: installed CLI-Anything Codex skill resources. The preview helper's hashing routines are not used; source-stat descriptors identify preview captures.
- This package contains no account credentials, private provider configuration or paper-specific model response corpus. User project data and original model response provenance live outside package resources.
