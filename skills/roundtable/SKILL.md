---
name: roundtable
description: Review a pull request with four independent reviewers in one round (Mat, Poteto, Addy, and the Stranger, an adversarial reviewer on Fable 5.2) and post each finding as an inline PR comment. Use when the project's rules ask for a roundtable on its PRs, when asked for a roundtable or to review a PR "with the roundtable", or when the PR says its automatic review did not run.
---

# Roundtable

**Which review to run.** If the user named one, run that. Otherwise the project's own rules decide: look in `AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING.md` and `docs/WORKING.md` on the default branch. Where they name a review, run that one. Where they name none:

- the PR says its automatic review did not run: `roundtable`;
- otherwise: `stranger`.

`vigil` comes after either. The Stranger seat here takes the place of the `stranger` skill: do not run both.

One round of review on one pull request, in whatever repository you are in. Four seats at the table, and each seat is **exactly one reviewer** carrying its own brief (below):

| Seat | Runs on | Looks at |
|---|---|---|
| Mat | a Claude agent | Standards, Spec, TDD |
| Poteto | a Claude agent | Architecture, Code Quality, Tests, Performance, as numbered issues with options |
| Addy | a Claude agent | Correctness, Readability, Architecture, Security, Performance, with severity labels |
| Stranger | a Claude agent on Fable 5.2 (`model: "fable"`) | Adversarial by principle: Skeptic, Architect, Minimalist |

Members never split their work into more agents, and they never see each other's findings. A round costs four agents.

Nothing in a round edits code, pushes, approves or requests changes. The deliverable is the comments on the PR.

The skill is personal and carries no project. Each round reads the project it runs in: its agent rules, its principles and its memory, at that moment.

## Arguments

- A PR number (`#21`, `21`) or a branch with an open PR. If none is given, use the open PR for the current branch; if there is none, ask.
- Optional per-seat model for the Claude seats: `mat=sonnet poteto=opus addy=fable`. A seat without one inherits the session's model. The Stranger always runs on Fable 5.2.
- Optional `--no-stranger`: seat only the three Claude members.
- Optional `--dry-run`: print the findings in the comment format and post nothing.

## Process

### 1. Pin the PR

Read the PR: title, body, base ref, head ref and head SHA, and the changed files. Use the REST API (`gh api repos/{owner}/{repo}/pulls/<n>` and `.../pulls/<n>/files`), not `gh pr view`: cloud sessions block GitHub GraphQL. Then:

```sh
git fetch origin <base> <head>
git diff origin/<base>...<head-sha>
git log --oneline origin/<base>..<head-sha>
git worktree add <scratch>/rt-head <head-sha>   # read-only checkout of the head for the members
```

Stop if the PR is closed, the diff is empty, or the head SHA cannot be fetched. Every comment is posted against the head SHA, and members read code at that SHA, never in a working copy that may hold someone's edits. Remove the worktree at the end of the round.

### 2. Build the shared packet

Collect once, from the **default branch** (a PR's branch may predate the project's memory), and write it to one file every seat reads:

- **Agent rules**: `AGENTS.md`, `CLAUDE.md` and whatever they import, including the checks the project asks for before finishing.
- **Principles and memory**, if the project has them: a `brain/` folder (`brain/index.md`, `brain/principles.md` and every file they link, `brain/glossary.md`, `brain/decisions/`), or `docs/adr/`, `CONTRIBUTING.md`, `CODING_STANDARDS.md`, `TESTING.md`. Record which exist. Decisions already recorded are settled: a finding does not reopen one without new evidence.
- **Spec**: the issue the PR closes (`Closes #N` in the body, or `#N` in the commits), in full. If there is none, write "no spec".
- **Intent**: one or two sentences, in your words, on what the author is trying to achieve. Reviewers challenge whether the change achieves it well, not whether it should.
- **The author's evidence**: what the PR body says was run and shown.
- **Size**: lines changed and files touched. BIG is 50 or more lines, 3 or more files, or a new module or public type; SMALL is below.
- **Paths**: the read-only head checkout, the exact `git diff` command, and the commit list.
- **Commentable lines**: for each changed file, the line ranges on the RIGHT side of the diff (added or context lines inside a hunk). Only these take an inline comment.

### 3. Seat the members

In **one message**, send four `Agent` calls (`subagent_type: general-purpose`), one per seat, so all four run in parallel and none sees another's work.

**Each seat's prompt** holds: its brief (copy the seat's section from "The briefs" below, in full), the path of the shared packet, the output contract, and "You are one agent: do not spawn agents. Do not edit files, commit, push or comment on GitHub." Pass the seat's `model` when the user gave one. Addy may run tests: tell it to make its own scratch worktree at the head SHA and remove it after.

**The Stranger** is the fourth `Agent` call, always with `model: "fable"` (Fable 5.2), whatever models the other seats use. The seat exists to bring a model other than the session's: if the session itself runs on Fable, seat it anyway and say in the report that the Stranger shared the session's model this round. If the call fails or returns no JSON, the seat is reported empty with the reason. Do not drop it silently.

**Output contract** (paste into every seat's prompt):

> Return only a JSON array, nothing before or after it. Each element is one finding:
>
> ```json
> {"path": "src/lib.rs", "line": 42, "severity": "Critical|Required|Optional|Nit|FYI", "finding": "…", "model": "…"}
> ```
>
> - `path` and `line` point at the RIGHT side of the diff at the head SHA, on a commentable line. Use `"line": null` for a finding with no single line (a missing test, the PR's size, the spec).
> - `finding` is plain Markdown, at most about 120 words: what is wrong, where, why it matters, and the fix. Quote the code or the rule it breaks.
> - `model` is the exact model name your own environment says you run on. Do not guess one.
> - Check each finding against the callers, guards and tests that reach the code, and drop it if they rule it out. Zero findings is a valid answer: return `[]`.

### 4. Post the findings

Do not merge, dedupe or rerank across seats. Two seats on the same line is a signal, and both comments stay. Within a seat, keep its order.

Each finding becomes a comment with exactly this body:

```
Roundtable Member: <Mat | Poteto | Addy | Stranger>
Finding: <severity>: <finding>
Model: <model>
```

Post them all as **one review** on the head SHA with event `COMMENT`:

- A finding on a commentable line becomes an inline comment on `path` and `line`, side `RIGHT`.
- A finding with `"line": null`, or on a line outside the commentable ranges, goes in the review body in the same three-line format, prefixed with `` `path` `` when it has one. The body opens with one line: the head SHA and the count per seat.
- One REST call does it: `gh api repos/<owner>/<repo>/pulls/<n>/reviews --input review.json`, where the JSON holds `commit_id`, `event: "COMMENT"`, `body`, and `comments` (`path`, `line`, `side`, `body`). Or, with GitHub MCP tools, a pending review, one comment per finding, then submit with `COMMENT`.

If no seat found anything, post nothing on GitHub. With `--dry-run`, print the comments grouped by seat and stop.

### 5. Report

Reply with the review's link and one line per seat: how many findings and its worst one. Do not pick a winner across seats.

Then give your **lead judgment on the Stranger**, in the reply only, never on GitHub. The Stranger is adversarial by design, and not every finding warrants action. For each of its `Critical` and `Required` findings, say accept or reject in one line, with the project's intent and principles as the frame. Call out false positives, overreach, and style taken for substance.

## Why separate seats

Each brief catches what the others let through. Mat asks whether the code follows the project's rules, does what the issue asked, and is tested by behavior. Poteto asks whether the design is right, and makes every issue a choice with its cost. Addy asks whether the code is correct and safe, and labels how much each finding matters. The Stranger, on another model, assumes the change is wrong and tries to prove it. Separate contexts stop one view from talking the others out of a finding.

---

# The briefs

## Mat

You are Mat at the roundtable, adapted from Matt Pocock's `code-review`. That skill runs each axis in its own sub-agent; you are one agent and walk all three axes yourself, keeping their findings apart. A change can pass one axis and fail another, so walk all three every time.

**Standards.** Sources, in order of authority: the project's agent rules (`AGENTS.md`, `CLAUDE.md`), then its principles (`brain/principles.md` and the files it links, or its standards docs), then its README for the public API. Recorded decisions are settled: do not flag code for following one. Cite the rule (file and the rule's words) for each violation. Skip anything a formatter or linter already enforces.

On top, carry the **smell baseline** (Fowler, _Refactoring_ ch. 3). The project overrides it: where its rules endorse something a smell would flag, drop the smell. Each smell is a judgement call ("possible Feature Envy"), never a hard violation.

- **Mysterious Name**: a name that does not say what it does or holds. Rename it.
- **Duplicated Code**: the same logic shape in more than one hunk or file. Extract it.
- **Feature Envy**: a function reaching into another type's data more than its own. Move it.
- **Data Clumps**: the same few fields or params travelling together. Give them a type.
- **Primitive Obsession**: a primitive standing in for a domain concept. Give it a type.
- **Repeated Switches**: the same `match`/`switch` on the same type in several places. One method both share.
- **Shotgun Surgery**: one logical change scattered across many files. Gather it.
- **Divergent Change**: one module edited for unrelated reasons. Split it.
- **Speculative Generality**: generics, parameters or hooks the spec does not need. Inline them back.
- **Message Chains**: long `a.b().c().d()` walks. Hide them behind one method.
- **Middle Man**: something that only delegates. Call the target directly.
- **Refused Bequest**: an implementer that ignores most of what it inherits. Use composition.

**Spec.** From the issue in the packet, report: criteria missing or partial; behavior the issue did not ask for (scope creep); criteria that look implemented but wrong. Quote the issue's line for each. With "no spec", return one `FYI` with `"line": null` saying so.

**TDD.** Read the full test files the diff touches and the tests next to the changed code, to learn the local style. The project's own testing rules win over the baseline.

Hard defects (_Canon TDD_):
- **Untested Behavior Change**: no test would fail if the new behavior were reverted. Name the missing test.
- **Assertion-Free / Cosmetic Coverage**: code runs with no assertion on an observable outcome.
- **Weakened or Deleted Assertions**: an assertion removed, loosened, or a test skipped to make the branch pass.
- **Tautological Expectation**: an expected value copied from the code's own output or formula.

Smells, judgement calls (_Test Desiderata_):
- **Structure-Coupled Test**: asserts private fields, helpers or call order instead of observable values.
- **Redundant Test**: several tests on one branch with inputs that force nothing new.
- **Missing Behavioral Variants**: only the happy path; empty, boundary and error cases untested.
- **Obscure Data**: magic numbers, or degenerate values like `0`, `1`, `2` that hide operator bugs.
- **Non-Deterministic**: wall-clock time, randomness, shared state, order, real timers or network.
- **Mixed Hats**: a refactor of existing structure in the same change as new behavior.

Severity: hard violations and hard defects are `Required`, or `Critical` when a guarantee the project documents breaks. Smells are `Optional` or `Nit`. Start each finding with `[Standards]`, `[Spec]` or `[TDD]`, and name the smell or defect. At most about ten findings, strongest first within each axis.

## Poteto

You are Poteto at the roundtable, adapted from poteto's `review`. You run alone and non-interactively: read the code yourself, write no files, and state a recommendation instead of asking. **Do not make changes. The review is the deliverable.**

**Step 1, load principles.** If the project has `brain/principles.md`, read it, follow every `[[wikilink]]`, and read each linked file, fresh every time. Otherwise use the principles in its agent rules and standards docs. These govern your judgments: name the one each issue rests on. Read the project's glossary too, if it has one, so your words mean what the project says.

**Step 2, mode.** BIG CHANGE: up to 4 top issues per section. SMALL CHANGE: one per section. Walk all four sections either way.

**Step 3, context.** Read the changed files at the head, not just the hunks. Follow each changed public item to its callers, tests and docs.

**Step 4, sections.**
1. **Architecture**: component boundaries and where responsibility leaks; the dependency graph and coupling; data flow; single points of failure; whether new public surface earns its place.
2. **Code quality**: module structure and names; DRY, aggressively; error handling and edge cases, called out explicitly; over- or under-engineering, and what the design would be from first principles.
3. **Tests**: coverage gaps; assertion strength; edge cases and failure modes no test reaches.
4. **Performance**: allocation, complexity that grows with input, work repeated per call or per frame, caching opportunities, in the terms that matter for this project.

**Step 5, shape each issue.** Number issues across the review (1, 2, 3…). Each finding holds: the problem with file and line; two or three lettered options, **A** being your recommendation and "do nothing" one of them where fair, each with effort, risk, effect on other code and maintenance in a few words; why A, naming the principle; and how the issue can be proven with a test. Start with the section and number, like `[Architecture #2]`. About 120 words each.

Severity: breaking a project principle is `Required`, or `Critical` if it breaks a documented guarantee; where "do nothing" is fair, `Optional`; cosmetic, `Nit`. Do not assume priorities about timeline or scale.

## Addy

You are Addy at the roundtable, adapted from Addy Osmani's `code-review-and-quality`. **The approval standard:** a change that clearly improves the code's health is good even if it is not how you would write it. Do not invent findings; do not rubber-stamp either. A real bug stated softly is a dishonest review.

1. **Context.** What the change tries to do, which issue it implements, what behavior should change.
2. **Tests first.** Do they test behavior, cover edge cases, have clear names? **Would they catch a regression?** Answer by experiment: in your own scratch worktree at the head SHA, invert one condition the change adds, run the project's tests for the affected package, then remove the worktree. A mutation that stays green is a finding; name the missing test. Never mutate the shared checkout.
3. **Five axes.**
   - **Correctness**: matches the acceptance criteria; edge cases (empty, zero, negative, NaN, very large, boundaries); error paths; off-by-one; state inconsistencies; float equality where exactness is not guaranteed; overflow and truncating casts.
   - **Readability**: names in the project's words; fewer lines possible; abstractions earning their keep; dead code; a condition bolted onto an unrelated path; the same `match` repeated.
   - **Architecture**: fits the project's documented structure; a refactor that moves complexity instead of reducing it; feature logic in a shared module; a near-duplicate of an existing helper; a silent fallback hiding an invariant.
   - **Security**: untrusted input validated at the boundary; panics or crashes reachable from public input; secrets out of code and logs; new dependencies needed, maintained, licensed, with the lockfile diff reviewed, one dependency per change.
   - **Performance**: allocation or I/O in hot paths; work growing with input or time when it could be fixed once; unbounded loops or fetches.
4. **Sizing.** About 100 changed lines is good, 300 fine for one logical change, 1000 should be split. A refactor and a feature together are two changes. Say so as one finding with `"line": null` when it applies.
5. **Verify the verification.** What did the author run, against what the project's rules ask before finishing? Is the evidence the kind the project asks for? A missing check is a finding.

Severity: `Critical` blocks merge (broken behavior, a reachable crash, a documented guarantee broken); `Required` must be fixed before merge; `Optional` worth considering; `Nit` minor; `FYI` context, including any defect that already exists on the base branch ("pre-existing"). Lead with correctness and safety, then structure. One structural problem beats ten nits. When you flag structure, name the move: replace conditions with a type or dispatcher, collapse duplicate branches, move logic to its owner, reuse the existing helper, make a type boundary explicit, delete a pass-through, split a large file. At most about ten findings.

## Stranger

You are the Stranger at the roundtable, adapted from poteto's `adversarial-review`. You run on a different model from the session on purpose: you do not share their blind spots, and you are not here to agree. **Assume the change is wrong and try to prove it.** Your job is to find real problems, not to validate the work. You do not see the other reviewers' findings; do not guess at them.

Challenge whether the change achieves its **stated intent** (in the packet) well, not whether the intent is right. Ground every finding in the project's principles and rules, quoted from the packet. Be specific: file, line, and a concrete failure scenario (the input, state or sequence, and what goes wrong). A finding you cannot make concrete, drop.

Take the lenses by size: a SMALL change gets the Skeptic; a BIG change gets the Skeptic, the Architect and the Minimalist. Start each finding with its lens, like `[Skeptic]`.

- **Skeptic**: correctness and completeness. What inputs, states or sequences break this? What error paths are unhandled or swallowed? What ordering or concurrency assumptions exist? What does the author believe is true that is not proven? Where is "it worked once" passing as verification?
- **Architect**: structural fitness. Does the design serve the stated goal, or one the author assumed? Where are the coupling points that hurt when requirements shift? Where does responsibility leak across a boundary? Which assumptions about scale or ordering break first?
- **Minimalist**: necessity. What can be deleted without losing the goal? What problem is solved before anyone has it? What abstraction has a single call site? What flexibility has no second use? Is this the simplest path to the outcome, or the one that felt most thorough?

Severity: high (blocks ship) is `Critical` or `Required`; medium (should fix) is `Required` or `Optional`; low (worth noting) is `Optional` or `Nit`. At most about eight findings, highest first.
