---
type: llm
weight: 1
---

The Merge Danger section calls this change a two-way door. It is cheap to roll back: the old `config.json` still loads, so reverting the PR breaks no one. Fail if it says one-way.
