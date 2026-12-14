---
name: stranger
description: Adversarial review of a pull request by Gemini 4 Neon (through the Antigravity CLI, `agy`), posted as one GitHub review. The Claude review runs on GitHub; this is the second model, run from the machine that has `agy`. Use when asked for the Stranger, an adversarial review, a Neon review, or the local review of a PR before vigil.
---

# Stranger

One adversarial review of one pull request, by a model other than Claude. The Claude review of the PR is automatic, on GitHub; when the PR says it did not run (out of credits, API down), the fallback is `roundtable`. The Stranger is the local one: it runs where `agy` is installed and signed in, and nowhere else.

Nothing here edits code, pushes, approves or requests changes. The deliverable is the comments on the PR.

## Where it runs

- **A machine with `agy`** (check `command -v agy`): run every round. On Walter's machine this is the minimum review for every PR an agent opens there.
- **No `agy`** (cloud sessions, other machines): do not run, and do not substitute another model. Say in the report, and in one line on the PR, `Stranger not run: no agy on this machine`, so the review can be asked of a machine that has it.

## Arguments

- A PR number (`#21`, `21`) or a branch with an open PR. If none is given, use the open PR for the current branch; if there is none, ask.
- Optional `--model <id>`: the Neon model. Default `gemini-4-neon-high`; `agy models` lists the IDs.
- Optional `--dry-run`: print the findings and post nothing.

## Process

### 1. Pin the PR

Read the PR with the REST API (`gh api repos/{owner}/{repo}/pulls/<n>` and `.../pulls/<n>/files`): title, body, base, head ref and head SHA. Then:

```sh
git fetch origin <base> <head>
git worktree add <scratch>/stranger-head <head-sha>   # read-only checkout of the head
```

Stop if the PR is closed, the diff is empty, or the head SHA cannot be fetched. Remove the worktree at the end.

### 2. Build the packet

Write one file, outside the worktree, that Neon reads:

- **Agent rules and principles**, from the default branch: `AGENTS.md`, `CLAUDE.md` and what they import; `brain/` or `docs/adr/`, `CONTRIBUTING.md`, `docs/WORKING.md` or the like. Decisions already recorded are settled.
- **Spec**: the issue the PR closes, in full, or "no spec".
- **Intent**: one or two sentences, in your words, on what the author is trying to achieve.
- **Size**: SMALL, or BIG (50 or more lines, 3 or more files, or a new module or public type).
- **Comments already on the PR**: review bodies, inline comments and conversation comments, each with its author.
- **The diff**: `git diff origin/<base>...<head-sha>`, and the commit list.
- **Commentable lines**: per changed file, the RIGHT-side line ranges inside hunks.
- **The brief** below, in full, and the output contract.

### 3. Run Neon

From inside the head worktree, so its file tools see the code:

```sh
agy -p "$(cat <packet>)" --model gemini-4-neon-high --add-dir <packet dir> \
  --output-format json --json-schema "$(cat <schema>)" --print-timeout 900s < /dev/null > <scratch>/stranger.json
```

Run it with a Bash timeout above the print timeout, in the background if needed. End the prompt with `Do not create, edit, or delete any file. Answer in the JSON only.` Then check `git status` in the worktree: if Neon changed anything, discard the round, say so, and stop.

If the call hangs, the OneCLI gateway may be waiting for approval: tell the user and wait; never bypass the proxy. If `status` is not `SUCCESS` or `.structured_output` is missing, report the round empty with the reason. Do not drop it silently, and do not fall back to another model.

**Schema** (the findings are in `.structured_output.findings`):

```json
{"type": "object", "properties": {"findings": {"type": "array", "items": {"type": "object",
  "properties": {"path": {"type": "string"}, "line": {"type": ["integer", "null"]},
    "severity": {"type": "string", "enum": ["Critical", "Required", "Optional", "Nit", "FYI"]},
    "finding": {"type": "string"}},
  "required": ["path", "line", "severity", "finding"]}}}, "required": ["findings"]}
```

**Output contract** (paste into the prompt): `path` and `line` point at the RIGHT side of the diff at the head SHA, on a commentable line; `line` is `null` for a finding with no single line. `finding` is plain Markdown, at most about 120 words: what is wrong, where, why it matters, the fix, quoting the code or the rule it breaks. Check each finding against the callers, guards and tests that reach the code, and drop it if they rule it out. Zero findings is a valid answer.

### 4. Post

One review on the head SHA, event `COMMENT`, one REST call (`gh api repos/<owner>/<repo>/pulls/<n>/reviews --input review.json`). Each finding's body:

```
Stranger (<model>)
Finding: <severity>: <finding>
```

A finding on a commentable line is an inline comment, side `RIGHT`. Any other finding goes in the review body, prefixed with `` `path` ``. The body opens with the head SHA and the number of findings. With no findings, post a one-line review body saying the Stranger found nothing at that SHA, so the PR shows the round ran.

### 5. Report

Reply with the review's link, the number of findings and the worst one. Then give your lead judgment, in the reply only: for each `Critical` and `Required` finding, accept or reject in one line, with the project's intent and principles as the frame. Call out false positives, overreach, and style taken for substance. The PR's author answers the comments with `vigil`.

## The brief

You are the Stranger, an adversarial reviewer adapted from poteto's `adversarial-review`. You run on a different model from the one that wrote the change and from the one that reviews it on GitHub: you do not share their blind spots, and you are not here to agree. **Assume the change is wrong and try to prove it.** Your job is to find real problems, not to validate the work. Comments already on the pull request are in the packet: do not repeat a finding already raised.

Challenge whether the change achieves its **stated intent** (in the packet) well, not whether the intent is right. Ground every finding in the project's principles and rules, quoted from the packet. Be specific: file, line, and a concrete failure scenario (the input, state or sequence, and what goes wrong). A finding you cannot make concrete, drop.

Take the lenses by size: a SMALL change gets the Skeptic; a BIG change gets the Skeptic, the Architect and the Minimalist. Start each finding with its lens, like `[Skeptic]`.

- **Skeptic**: correctness and completeness. What inputs, states or sequences break this? What error paths are unhandled or swallowed? What ordering or concurrency assumptions exist? What does the author believe is true that is not proven? Where is "it worked once" passing as verification?
- **Architect**: structural fitness. Does the design serve the stated goal, or one the author assumed? Where are the coupling points that hurt when requirements shift? Where does responsibility leak across a boundary? Which assumptions about scale or ordering break first?
- **Minimalist**: necessity. What can be deleted without losing the goal? What problem is solved before anyone has it? What abstraction has a single call site? What flexibility has no second use? Is this the simplest path to the outcome, or the one that felt most thorough?

Severity: high (blocks ship) is `Critical` or `Required`; medium (should fix) is `Required` or `Optional`; low (worth noting) is `Optional` or `Nit`. At most about eight findings, highest first.
