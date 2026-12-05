---
max_turns: 5
allowed_tools: [Read, Skill]
---

Write the PR body for this change. The config loader now reads `app.config.json` instead of `config.json`. If only the old file exists, it still loads it and logs a deprecation warning. Two new tests cover both paths. Reply with the PR body only.
