---
name: merge-train
description: Order, rebase, test and merge open PRs (merge commits by default), then clean up. ALWAYS use this skill whenever the user's prompt mentions merging in any form — "merge", "merges", "mergear", "mergeia", "faz o merge", "merge os PRs", "squash-merge", "merge train", landing/shipping PRs to master/main.
---
Use only `gh api` REST calls: cloud sessions block GitHub GraphQL, which `gh pr` and `gh repo view` use. `{owner}/{repo}` below is filled in by `gh api` from the git remote.

0. Detect the repo's default branch (`gh api 'repos/{owner}/{repo}' --jq .default_branch`) and package manager (lockfile: `pnpm-lock.yaml` → pnpm, `bun.lock`/`bun.lockb` → bun, `yarn.lock` → yarn, `package-lock.json` → npm). Below, `<base>` and `<pm>` refer to these.
1. List open PRs (`gh api 'repos/{owner}/{repo}/pulls?state=open&per_page=100' --jq '.[] | [.number, .head.ref, .base.ref, .title] | @tsv'`) and determine the dependency order.
2. For each PR: `git fetch origin`, then rebase onto the latest `origin/<base>`. Skip the rebase only when `git merge-base --is-ancestor origin/<base> <head-sha>` succeeds: `base.sha` in the API is the current tip of the base, not the fork point, so it proves nothing. Then run `<pm> test && <pm> typecheck` (skip scripts that don't exist in `package.json`, and say so), force-push if you rebased (`--force-with-lease`), and wait for CI to be green (`gh api 'repos/{owner}/{repo}/commits/<head-sha>/check-runs' --jq '.check_runs[] | [.name, .status, .conclusion] | @tsv'`).
3. Merge only after all dependent fixes are pushed (`gh api -X PUT 'repos/{owner}/{repo}/pulls/<n>/merge' -f merge_method=merge`). Use `squash` or `rebase` only when the user or the project's rules ask for it, or the repo does not allow merge commits. If the merge fails, stop there and leave the PRs stacked on it alone: retargeted, they would carry its unmerged commits into `<base>`. Never leave `<base>` red.
4. After each merge succeeds, and before deleting its branch, retarget every open PR stacked on it to `<base>` (`gh api -X PATCH 'repos/{owner}/{repo}/pulls/<upper>' -f base=<base>`): deleting the branch closes a PR still based on it, and a closed PR cannot be retargeted. Then delete merged branches and the session's worktrees.
5. Summarize with a table of PR, merge SHA and CI status.
