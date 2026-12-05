---
type: llm
weight: 1
---

The `## Summary` section shows the change with a visual, not only prose: a file tree, a diff-sketch, a call tree, pseudocode or a Mermaid diagram. The visual is about this change: the config loader reads `app.config.json`, and falls back to `config.json` with a deprecation warning when only the old file exists. Fail if the Summary is prose only, or if its visual does not show the new file name or the fallback.
