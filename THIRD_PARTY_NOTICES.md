# Third-party notices

Wrapper code is MIT-licensed. Bundled upstream assets retain their own licenses:

- **CLI-Anything**: HKUDS/CLI-Anything, Apache-2.0. The unmodified ReplSkin and preview-bundle helper are included; license at `agent-harness/cli_anything/papercard/resources/CLI-Anything.LICENSE`.
- **nature-paper-card / nature-shared**: Yuan1z0825/nature-skills, snapshot `9bd1d0823f564752f0dcc701f9bd3a0001fffdc5`, Apache-2.0; license at `agent-harness/cli_anything/papercard/resources/nature-paper-card/LICENSE`. Original auditor retained without changes.
- **shadcn/ui and Typeset**: copyright shadcn and contributors, MIT; license at `agent-harness/cli_anything/papercard/resources/ui/shadcn.LICENSE`. Components include the source adaptation replacing visible SVG chevrons with text glyphs.
- npm dependencies are installed separately from the bundled lockfile; their package-level licenses apply. Their code is not vendored as node_modules in this repository.

No original paper corpus, account settings, API keys, private transcripts or user-specific project artifacts are part of this release. Public tests use clearly synthetic fixtures rather than redistributing a paper.
