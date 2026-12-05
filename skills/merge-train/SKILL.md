---
name: merge-train
description: Order, rebase, test and squash-merge open PRs, then clean up. ALWAYS use this skill whenever the user's prompt mentions merging in any form — "merge", "merges", "mergear", "mergeia", "faz o merge", "merge os PRs", "squash-merge", "merge train", landing/shipping PRs to master/main.
---
Use only `gh api` REST calls: cloud sessions block GitHub GraphQL, which `gh pr` and `gh repo view` use. `{owner}/{repo}` below is filled in by `gh api` from the git remote.

0. Detect the repo's default branch (`gh api 'repos/{owner}/{repo}' --jq .default_branch`) and package manager (lockfile: `pnpm-lock.yaml` → pnpm, `bun.lock`/`bun.lockb` → bun, `yarn.lock` → yarn, `package-lock.json` → npm). Below, `<base>` and `<pm>` refer to these.
1. List open PRs (`gh api 'repos/{owner}/{repo}/pulls?state=open&per_page=100' --jq '.[] | [.number, .head.ref, .base.ref, .title] | @tsv'`) and determine the dependency order.
2. For each PR: rebase onto the latest `origin/<base>`, run `<pm> test && <pm> typecheck` (skip scripts that don't exist in `package.json`, and say so), force-push (required), and wait for CI to be green (`gh api 'repos/{owner}/{repo}/commits/<head-sha>/check-runs' --jq '.check_runs[] | [.name, .status, .conclusion] | @tsv'`).
3. Merge with a merge commit only after all dependent fixes are pushed (`gh api -X PUT 'repos/{owner}/{repo}/pulls/<n>/merge' -f merge_method=merge`). Never leave `<base>` red.
4. Delete merged branches and the session's worktrees.
5. Summarize with a table of PR, merge SHA and CI status.
