# agent-skills

Personal Claude Code skills, mostly for reviewing, watching and landing pull requests, packaged so that cloud sessions (claude.ai/code) can load them as well as a local Claude Code.

| Skill | What it does | Needs |
|---|---|---|
| `roundtable` | Full review, for projects whose rules ask for it or when a PR's automatic review did not run: four reviewers (Mat, Poteto, Addy, and the Stranger on Fable 5.2), posted as one GitHub review | `gh`, `git` |
| `stranger` | Default local review: adversarial, by a separate Claude agent on Fable 5.2, posted as one GitHub review | `gh`, `git`, the `Agent` tool with Fable |
| `vigil` | Watches a PR until it merges and answers every review comment: fix with one commit each, or decline with evidence. `scripts/reply` adds its marker to every answer | `gh`, `jq`, `git` |
| `merge-train` | Orders, rebases, tests and merges open PRs (merge commits by default), then cleans up | `gh`, `git` |
| `pr-format` | PR body template (Summary, Evidence, Merge Danger) for repos without their own | none |
| `scan-untrusted` | Static triage of a package, repo, archive or folder before you install or open it; ships its CLI in `bin/`; `--large-media` and `--work-dir <dir>` for archives of big media; tests in `skills/scan-untrusted/tests/run.sh` | `git`, `rg`, `bsdtar`, `file`, `jq`; `bwrap` optional |
| `hillclimb-duet` | Takes any iterative work to 10/10 with a second AI model: both agree on the criteria, grade saying what is missing, and iterate until every criterion is 10; always asks which model | A Claude model through the `Agent` tool, or a CLI such as `codex`, `agy` or `opencode` |

## Install in cloud sessions

Cloud sessions never read your local `~/.claude`. Plugins from your own marketplace, enabled on your claude.ai account, did not sync into cloud sessions either (tested 2026-12-05). What works is the cloud environment's setup script, which runs before Claude starts:

1. Open claude.ai/code, then the settings of the cloud environment your sessions use.
2. Paste the contents of [cloud-setup.sh](cloud-setup.sh) into **Setup script** and save. Network access must be **Limited** or **Full** (github.com is on the default Limited list).
3. Start sessions in that environment. The skills show up under their plain names (`roundtable`, `vigil`, `merge-train`, …). `stranger` runs there when the session can start an agent on Fable; otherwise it reports that it did not run.

The environment caches the setup result for up to about 7 days. After you push a change here, edit the setup script (a comment is enough) to make the next session pick it up.

Only environments with the script get the skills: a session started in another environment, such as the default one, has none of them.

## Install locally

```bash
git clone https://github.com/walteraandrade/agent-skills ~/Github/agent-skills
~/Github/agent-skills/install.sh --link
```

`--link` symlinks each skill into `~/.claude/skills`, so `git pull` updates them. Without it the skills are copied. A skill folder already there is moved to `~/.claude/skills-backup/<time>/` first. `scan-untrusted` goes to `/usr/local/bin` when that is writable, otherwise `~/.local/bin`.

## Cloud limits these skills already handle

- **GitHub GraphQL is blocked** in cloud sessions; REST works. The skills call `gh api` REST endpoints, not `gh pr` or `gh repo view`. `gh auth status` may say the token is invalid there; `gh api user` shows that it works.
- **Review threads cannot be resolved** without GraphQL. `vigil` leaves fixed threads open in the cloud, and its marker (`<!-- vigil -->`) still tells the next batch that the thread was answered.
- **The Stranger runs on Fable 5.2** through the Agent tool, so no extra CLI is needed. If the session itself runs on Fable, the round says so.
