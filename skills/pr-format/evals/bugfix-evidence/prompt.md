---
max_turns: 5
allowed_tools: [Read, Skill]
---

Write the PR description for this fix. CSV export dates were one day early for users in UTC-3, because dates were formatted in local time. They are now formatted in UTC. The test `formats export date in UTC` failed before the fix and passes now. Reply with the PR description only.
