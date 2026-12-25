# Finding and calling a critic

A critic must open pictures and write a file. A text-only model cannot do this job, and neither can one with no file tools.

## Find what works now

Lists lie: a listed model may be out of quota or closed to this account. Before the question to the user, list the models, then send each outside candidate one tiny prompt ("Reply with the word ok."). Offer only those that answered, and tell the user which ones failed and why.

| Route | List | `--via` |
|---|---|---|
| Claude, through the `Agent` tool | the `model` values the tool accepts | `agent` |
| Gemini, through `agy` | `agy models` | `cli` |
| GPT, through `codex` | `codex debug models`, and `model` in `~/.codex/config.toml` | `cli` |
| Many makers, through `opencode` | `opencode models` (`openrouter/...` is paid by use) | `cli` |

Any other CLI serves if it runs one prompt without a person, opens pictures and writes files. **The test prompt is text only.** No picture of the user's leaves this machine before the user has picked the model. If you do not know whether a model opens pictures, say so in its option; once it is picked, test it with a plain shape you draw yourself.

If the critic is the same model as you, say so in the question: it shares your taste and forgives the same things.

## Claude

`Agent` with `subagent_type: "general-purpose"`, `model: "<chosen>"`, a fresh agent (a fork would bring your opinions along). Pass that same short name to `--critic`: `check` looks for it in the `model` the verdict reports. Correct a verdict with `SendMessage` to the same agent.

## Outside CLIs

Write the filled prompt to a file outside the round folder. Run from inside the round folder (the path `build` printed), with a time limit, in the background when it may be slow. Two critics of one round run at the same time.

```bash
# codex
codex exec -m <model> -s workspace-write --skip-git-repo-check --json -C <round folder> - < prompt.txt > run.jsonl
# agy: always the print timeout, always stdin closed
agy -p "$(cat prompt.txt)" --model <model> --output-format json --print-timeout 600s < /dev/null > run.json
# opencode
opencode run -m <provider/model> "$(cat prompt.txt)" < /dev/null
```

Correct a verdict in the same conversation: `codex exec resume <thread_id>` (first line of `run.jsonl`), `agy -r <conversation_id>`, `opencode run -s <session>`.

- **The flag is the proof of the model.** These models often report a wrong or vague name in the verdict, so `check` does not compare it. Keep the run's output, and read it for a notice that another model answered.
- **They can read outside their folder.** The blind folder lies far from the key, but no lock keeps a critic from searching the disk. Read the run's output of a blind critic: if it opened anything outside its folder, the round is lost.
- **They may edit files unasked.** `build` seals each folder, and `check` calls the round spoiled if anything but `verdict.json` changed.
- **A call that hangs** may be waiting for the user's approval in a network proxy. Tell the user and wait. Never go around it.
- **Never pass a flag that skips every permission.** If a CLI cannot write `verdict.json` without one, ask for the JSON as its answer and save it yourself, unchanged.
