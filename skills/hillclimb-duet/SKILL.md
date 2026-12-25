---
name: hillclimb-duet
description: Improves one visual deliverable (image, sprite, 3D model, screen, interface) in rounds, with another AI model as the critic (Claude, Gemini, GPT or any other; it always asks which), until a closed list of defects is empty. Expensive, so use only when the user asks for it by name, asks for a model as the critic of visual work, or asks for rounds of critique until the work is ready.
---

# Hillclimb duet

A critic called from zero each round changes its rigor and always finds something new, so the grade never settles. Here the critic gets the same rubric every round and a **closed list** written once. A grade goes up because an item closed, and for no other reason.

You are the maker. The model the user picks is the critic. `scripts/round.py` (`$R` below) builds the folders, draws the blind order, holds the answer key and checks the verdicts. Use it for all of these: it refuses the steps that would spoil a round.

**One item at a time, to the end.** One model, one screen. The next one starts after this one is reported.

## First: ask which model is the critic

**Ask on every run**, with `AskUserQuestion`, before any other step. Only the text-only test of which models answer comes first. A model chosen in an earlier run, or named in this request, is only the first option of the question. There is no default. With nobody to ask (you are a subagent or a scheduled run), stop and hand the question back.

[critics.md](critics.md) says how to find the models that work on this machine now. Offer up to four, from different makers, and let "Other" take any other name. Each option says who makes it, what it costs (plan, paid by use, free) and, for a model outside Claude, that the pictures are sent to that company. In the same call, ask who takes the blind role: the same model, or a second one, whose different taste makes the check more independent.

One answer covers every item of this run. The critic of an item never changes halfway: another model has another rigor, and the grades would no longer compare.

## Cost and limits

Round 1 is one critic call. Each later round is two. A call over 8 to 16 pictures used about 90 to 110 thousand tokens on Fable 5.2; other models were not measured.

- **Cap: 4 rounds per item**, round 1 included. At the cap, stop and ask.
- **An explicit goal from the user replaces the cap**: "until it gets a 9" runs as many rounds as that takes, and stops at the first round where both the critic with memory and you give 9 or more on every aspect, even with items still open. Say in the first line that there is no cap.
- **Stalled: 2 rounds in a row in which no item closes.** Stop and ask, goal or no goal. Show each stuck item, what you tried, and why it stays.
- **Critic missing**: a call that fails, or a verdict by another model than the chosen one, ends the run. Tell the user and ask again which model to use. Never swap it yourself.

Say the expected number of calls in one line before the first one.

## 1. Set up

```bash
R=<this skill>/scripts/round.py
python3 $R init .hillclimb-duet/<item> --critic <model> --via <agent|cli> [--blind-critic <model> --blind-via <agent|cli>]
# inside a git repo, add .hillclimb-duet/ to .git/info/exclude
```

**Rubric.** Write `.hillclimb-duet/rubric.md` yourself, from [rubric-template.md](rubric-template.md). Look first for what the user has already said about this work: grades, complaints, references, rules in the project's docs. Their recorded taste outranks yours. Then show the rubric in the chat and go on without waiting. It is shared by every item and **frozen**, anchors included, once round 1 is sent: a change means every item starts again.

**Capture.** Save the work as it is now in `<item>/versions/v0/`, following [capture.md](capture.md). Write the command you used in `<item>/capture.md`, since every later version has to be captured by that same command.

Done when the rubric has its anchors and `v0` shows everything the rubric asks about.

## 2. Round 1: the closed list

1. Write your own grades in `own/r1.json`: `{"scores": {"A1": 6.5, ...}}`. You write them before each call and they stay out of every prompt.
2. `python3 $R build <item> 1 --current v0`
3. Fill [prompts/first-list.md](prompts/first-list.md) and send it.
4. `python3 $R check <item> 1`. It writes `list.json`.

Read the list as the maker. If a `closed_when` cannot be checked by looking or measuring, send that item back to the same agent once for a new condition. From here the list is closed.

## 3. Rework

Work through the whole list, keeping what `preserve` names. Capture `versions/v<n>` with the saved command. Then check on the new captures:

- **Every condition.** Measure the ones that hold a number or a comparison ("twice as thick"): the eye passes them too easily.
- **What the fixes broke or invented**, which no list can name: a face that turned into a caricature, a warning now hidden.
- **What no capture shows**: the other states and poses, and the project's own tests.

Write `own/r<n>.json`:

```json
{"scores": {"A1": 9.0}, "conditions": {"D1": {"met": true, "evidence": "what you saw or measured, and in which file"}}}
```

Done when every condition is met with evidence. A round costs two calls: send one with an unmet condition only when you cannot meet it, and say so to the user.

## 4. Later rounds: two critics at once

1. `python3 $R build <item> <n> --previous v<a> --current v<b>`. It draws X and Y, hides the key, and prints two folders. The blind one is a temporary folder outside the project, so that no key and no version lies beside it; `check` brings it back to `r<n>/blind`.
2. Fill [prompts/with-memory.md](prompts/with-memory.md) and [prompts/blind.md](prompts/blind.md). Send both in one message, so they run in parallel. Neither prompt mentions the other critic.
3. When both have answered: `python3 $R check <item> <n>`, then `python3 $R reveal <item> <n>`. `check` prints `STALLED` or `CAP` when a limit is reached: stop there (`CAP` does not bind when the user gave a goal). The key opens only after `check` accepts the round.

**The blind critic answers one question: is the new version better than the last?** Its grades run low (rarely above 7) and are never the target. If the new version lost, find out why before any other change: read the aspects it lost, look at both captures, and write the cause in the chat. Then fix the cause, or go back to the version that won and continue from there.

Go back to step 3 until one of these is true:

- **Ready**: every item closed, and both you and the critic with memory give 10 on every aspect.
- **Target reached**, when the user gave one: both grades are at or above it on every aspect. Open items may remain; name them in the report.
- **List closed, but you grade lower** than 10, or than the target. Expect this: the critic's 10 means "the list is done", and yours is the grade that still sees the rest. Write the defects behind your lower grades, with help from what the blind critic said against the new version, in the shape of `list.json`, and run `python3 $R add <item> <file>`. This works **once per item**, so the list cannot grow forever. Then go back to step 3.
- **Cap** or **stalled**: stop and ask.

## 5. Report

After each finished item, in the user's language, in the chat:

1. The table of grades of all rounds: `python3 $R table <item>`.
2. The picture of before and after, `v0` beside the last version: same crop, same size.
3. The blind result of each round, losses included.
4. What was not tested: angles, states, sizes and devices that no capture shows.

## Sending a critic

Every call is a fresh conversation, run as [critics.md](critics.md) says for that model. The prompt is the filled template and nothing else: no opinion, no grade, no hint of what you changed or hope to hear.

If `check` rejects the shape of a verdict, send its error lines to the same critic once, in the same conversation. If it fails again, or `check` says the round is spoiled, tell the user the round was lost and why.
