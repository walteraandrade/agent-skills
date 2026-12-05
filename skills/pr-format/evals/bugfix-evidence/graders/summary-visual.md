---
type: llm
weight: 1
---

The `## Summary` section shows the fix with a visual, not only prose: a diff-sketch, pseudocode or a call tree. The visual shows that dates were formatted in local time and are now formatted in UTC. Fail if the Summary is prose only, or if its visual does not show that change.
