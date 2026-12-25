#!/usr/bin/env python3
"""Folders, blind draw, verdict checks and grade table for the hillclimb-duet skill."""
import argparse
import hashlib
import json
import os
import re
import secrets
import shutil
import sys
import tempfile
from pathlib import Path

MAX_DEFECTS = 17
DEFECT_FIELDS = ("id", "aspect", "where", "wrong", "fix", "closed_when")


def die(*lines):
    print("\n".join(f"REFUSED: {line}" for line in lines))
    sys.exit(1)


def load(path):
    try:
        return json.loads(Path(path).read_text())
    except FileNotFoundError:
        die(f"{path} does not exist")
    except json.JSONDecodeError as error:
        die(f"{path} is not valid JSON: {error}")


def save(path, data):
    Path(path).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def aspects(item):
    rubric = item.parent / "rubric.md"
    if not rubric.exists():
        die(f"{rubric} does not exist")
    found = dict(re.findall(r"^## (A\d+) (.+)$", rubric.read_text(), re.M))
    if not found:
        die(f"{rubric} has no '## A1 Name' heading")
    return found


def score_errors(scores, names, where="scores"):
    if not isinstance(scores, dict) or set(scores) != set(names):
        return [f"{where} must have exactly these aspects: {', '.join(names)}"]
    return [f"{where}.{key} = {value!r}: use 0 to 10 in steps of 0.5" for key, value in scores.items()
            if isinstance(value, bool) or not isinstance(value, (int, float))
            or not 0 <= value <= 10 or value * 2 != int(value * 2)]


def files_of(folder):
    return {str(path.relative_to(folder)) for path in folder.rglob("*") if path.is_file()}


def version_dir(item, version):
    source = item / "versions" / version
    if not source.is_dir() or not files_of(source):
        die(f"{source} is missing or empty")
    return source


def copy_version(item, version, target):
    shutil.copytree(version_dir(item, version), target, copy_function=shutil.copyfile)


def copy_shared(item, target):
    target.mkdir(parents=True)
    shutil.copyfile(item.parent / "rubric.md", target / "rubric.md")
    anchors = item.parent / "anchors"
    if not anchors.is_dir() or len(files_of(anchors)) < 2:
        die(f"{anchors} needs at least two anchors with decided grades")
    shutil.copytree(anchors, target / "anchors", copy_function=shutil.copyfile)


def same_dates(folder):
    for path in [folder, *folder.rglob("*")]:
        os.utime(path, (0, 0))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def hashes(folder):
    return {name: digest(folder / name) for name in sorted(files_of(folder))}


def seal(item, number, *folders):
    save(item / "keys" / f"r{number}.files.json", {folder.name: hashes(folder) for folder in folders})


def folder_of(item, number, name):
    """The blind folder stays outside the item until 'check' accepts the round."""
    home = item / f"r{number}" / name
    if name == "blind" and not home.is_dir():
        return Path(load(item / "keys" / f"r{number}.json")["blind"])
    return home


def seal_errors(item, number):
    errors = []
    for name, before in load(item / "keys" / f"r{number}.files.json").items():
        now = hashes(folder_of(item, number, name))
        now.pop("verdict.json", None)
        touched = sorted(key for key in set(before) | set(now) if before.get(key) != now.get(key))
        if touched:
            errors.append(f"{name}: the critic changed, added or removed {', '.join(touched)}: the round is spoiled")
    return errors


def init(args):
    chosen = {"critic": args.critic, "via": args.via,
              "blind_critic": args.blind_critic or args.critic, "blind_via": args.blind_via or args.via}
    path = args.item / "critic.json"
    if (args.item / "r1").exists() and (not path.exists() or load(path) != chosen):
        die("round 1 was already built with another critic; a new critic needs a new item folder")
    for name in ("versions", "own", "keys"):
        (args.item / name).mkdir(parents=True, exist_ok=True)
    (args.item.parent / "anchors").mkdir(exist_ok=True)
    save(path, chosen)
    print(f"ready: {args.item}, critic {chosen['critic']}, blind critic {chosen['blind_critic']}")


def build(args):
    item, number = args.item, args.round
    load(item / "critic.json")
    names = aspects(item)
    own = load(item / "own" / f"r{number}.json")
    errors = score_errors(own.get("scores"), names, "own scores")
    if errors:
        die(*errors)
    round_dir = item / f"r{number}"
    if round_dir.exists():
        die(f"{round_dir} already exists; a round is built once")
    if number > 1:
        frozen = {name: value for name, value in load(item / "keys" / "r1.files.json")["first"].items()
                  if not name.startswith("current" + os.sep)}
        now = {os.path.join("anchors", name): value for name, value in hashes(item.parent / "anchors").items()}
        now["rubric.md"] = digest(item.parent / "rubric.md")
        changed = sorted(name for name in set(frozen) | set(now) if frozen.get(name) != now.get(name))
        if changed:
            die(f"{', '.join(changed)} changed after round 1; the rubric and its anchors are frozen")
    # Built aside and renamed at the end, so a build that stops halfway can simply run again.
    draft = item / ".building"
    shutil.rmtree(draft, ignore_errors=True)
    if number == 1:
        copy_shared(item, draft / "first")
        copy_version(item, args.current, draft / "first" / "current")
        seal(item, number, draft / "first")
        draft.rename(round_dir)
        print(f"built {(round_dir / 'first').resolve()}")
        return
    if not args.previous:
        die("--previous is required from round 2 on")
    known = {entry["id"] for entry in load(item / "list.json")["defects"]}
    conditions = own.get("conditions", {})
    if set(conditions) != known:
        die(f"own conditions must cover exactly these items: {', '.join(sorted(known))}")
    unmet = sorted(key for key, value in conditions.items() if not value.get("met"))
    if unmet:
        print(f"WARNING: you marked these as unmet: {', '.join(unmet)}")
    before, now = (version_dir(item, name) for name in (args.previous, args.current))
    if files_of(before) != files_of(now):
        die(f"{args.previous} and {args.current} have different file names")
    last_dir = item / f"r{number - 1}"
    last = last_dir / ("first" if number == 2 else "memory") / "verdict.json"
    load(last)
    memory = draft / "memory"
    copy_shared(item, memory)
    shutil.copyfile(item / "list.json", memory / "list.json")
    shutil.copyfile(last, memory / "last-verdict.json")
    copy_version(item, args.previous, memory / "previous")
    copy_version(item, args.current, memory / "current")
    # Away from the key, the versions and the memory folder: nothing beside it gives the answer.
    blind = Path(tempfile.mkdtemp(prefix="duet-")) / "blind"
    copy_shared(item, blind)
    new_letter = secrets.choice("XY")
    # Always X first: the order of creation stays readable on disk, whatever the dates say.
    for letter in "XY":
        copy_version(item, args.current if letter == new_letter else args.previous, blind / letter)
    same_dates(blind)
    seal(item, number, memory, blind)
    save(item / "keys" / f"r{number}.json",
         {"new": new_letter, "previous": args.previous, "current": args.current, "blind": str(blind)})
    draft.rename(round_dir)
    print(f"built {(round_dir / 'memory').resolve()}\nbuilt {blind}\nThe key is hidden until 'reveal'.")


def defect_errors(defects, names):
    errors = []
    for entry in defects:
        missing = [field for field in DEFECT_FIELDS if not str(entry.get(field, "")).strip()]
        if missing:
            errors.append(f"defect {entry.get('id')} lacks {', '.join(missing)}")
        if entry.get("aspect") not in names:
            errors.append(f"defect {entry.get('id')} has unknown aspect {entry.get('aspect')!r}")
    ids = [entry.get("id") for entry in defects]
    if len(ids) != len(set(ids)):
        errors.append("defect ids repeat")
    return errors


def ten_errors(scores, open_aspects):
    errors = [f"{key} is 10 but still has something open" for key in sorted(open_aspects) if scores[key] == 10]
    return errors + [f"{key} is {scores[key]} but nothing in it is open: it is 10, or an item says why not"
                     for key in scores if key not in open_aspects and scores[key] != 10]


def model_errors(verdict, name, critic, via):
    # Outside CLIs fix the model with a flag, and their models often do not know their own name.
    if via == "agent" and critic.lower() not in str(verdict.get("model", "")).lower():
        return [f"{name}: model is {verdict.get('model')!r}, not {critic}: stop the run"]
    return []


def closed_in(item, number):
    if number == 1:
        return set()
    verdict = load(item / f"r{number}" / "memory" / "verdict.json")
    return {entry["id"] for entry in verdict["items"] if entry["status"] == "closed"}


def print_limits(item, number):
    closed = [closed_in(item, past) for past in range(max(1, number - 2), number + 1)]
    if len(closed) == 3 and not closed[1] - closed[0] and not closed[2] - closed[1]:
        print("STALLED: no item closed in the last 2 rounds. Stop and ask the user.")
    if number >= 4:
        print("CAP: 4 rounds used. Stop and ask, unless the work is ready or the user gave an explicit goal.")


def check(args):
    item, number = args.item, args.round
    names = aspects(item)
    round_dir = item / f"r{number}"
    chosen = load(item / "critic.json")
    if number == 1:
        verdict = load(round_dir / "first" / "verdict.json")
        defects = verdict.get("defects", [])
        errors = seal_errors(item, number) + model_errors(verdict, "first", chosen["critic"], chosen["via"])
        shape = score_errors(verdict.get("scores"), names) + defect_errors(defects, names)
        errors += shape or ten_errors(verdict["scores"], {entry["aspect"] for entry in defects})
        if len(defects) > MAX_DEFECTS:
            errors.append(f"{len(defects)} defects; the limit is {MAX_DEFECTS}")
        if not verdict.get("preserve"):
            errors.append("preserve is empty")
        if errors:
            die(*errors)
        save(item / "list.json", {"defects": defects, "preserve": verdict["preserve"]})
        print(f"OK: list closed with {len(defects)} defects")
        return
    blind_dir = folder_of(item, number, "blind")
    verdict, blind = (load(folder / "verdict.json") for folder in (round_dir / "memory", blind_dir))
    # The copy the critic saw, so that running check twice does not count new defects twice.
    seen = load(round_dir / "memory" / "list.json")
    aspect_of = {entry["id"]: entry["aspect"] for entry in seen["defects"]}
    errors = (seal_errors(item, number) + model_errors(verdict, "memory", chosen["critic"], chosen["via"])
              + model_errors(blind, "blind", chosen["blind_critic"], chosen["blind_via"]))
    status = {entry.get("id"): entry.get("status") for entry in verdict.get("items", [])}
    new = verdict.get("new_defects", [])
    shape = score_errors(verdict.get("scores"), names, "memory scores") + defect_errors(new, names)
    if set(status) != set(aspect_of):
        shape.append(f"memory: items must cover exactly {', '.join(aspect_of)}")
    if not set(status.values()) <= {"closed", "partial", "open"}:
        shape.append("memory: status is closed, partial or open")
    if {entry.get("id") for entry in new} & set(aspect_of):
        shape.append("memory: a new defect reuses an id of the list")
    if not shape:
        still = {aspect_of[key] for key, value in status.items() if value != "closed"}
        shape = [f"memory: {line}" for line in
                 ten_errors(verdict["scores"], still | {entry["aspect"] for entry in new})]
    errors += shape
    for letter in "XY":
        errors += score_errors(blind.get("scores", {}).get(letter), names, f"blind scores.{letter}")
    if blind.get("better") not in ("X", "Y", "tie"):
        errors.append("blind: better is X, Y or tie")
    if errors:
        die(*errors)
    if len(load(item / "list.json")["defects"]) > len(seen["defects"] + new):
        die("this round was already checked and the maker added defects after it")
    save(item / "list.json", {**seen, "defects": seen["defects"] + new})
    if blind_dir != round_dir / "blind":
        shutil.move(blind_dir, round_dir / "blind")
        blind_dir.parent.rmdir()
    counts = {name: list(status.values()).count(name) for name in ("closed", "partial", "open")}
    print("OK: " + ", ".join(f"{value} {name}" for name, value in counts.items())
          + f", {len(new)} new, {len(verdict.get('regressions', []))} regressions")
    print_limits(item, number)


def add(args):
    path = args.item / "list.json"
    current, extra = load(path), load(args.file)
    extra = extra.get("defects", []) if isinstance(extra, dict) else extra
    if current.get("maker_added"):
        die("the maker already added defects to this item; that happens once")
    errors = defect_errors(current["defects"] + extra, aspects(args.item))
    if errors or not extra:
        die(*(errors or ["the file holds no defects"]))
    save(path, {**current, "defects": current["defects"] + extra, "maker_added": True})
    print(f"OK: {len(extra)} defects added; the list has {len(current['defects'] + extra)}")


def reveal(args):
    blind = args.item / f"r{args.round}" / "blind" / "verdict.json"
    if not blind.exists():
        die("the blind verdict does not exist yet, or 'check' has not accepted the round")
    verdict, key = load(blind), load(args.item / "keys" / f"r{args.round}.json")
    result = {"tie": "tie", key["new"]: "the new version won"}.get(verdict["better"], "THE NEW VERSION LOST")
    print(f"new = {key['new']} ({key['current']}), previous = {key['previous']}: {result} (sure: {verdict.get('sure')})")


def table(args):
    item = args.item
    names = aspects(item)
    chosen = load(item / "critic.json")
    columns, notes = [], []
    number = 1
    while (item / f"r{number}").is_dir():
        folder = item / f"r{number}"
        path = folder / ("first" if number == 1 else "memory") / "verdict.json"
        if not path.exists():
            break
        verdict = load(path)
        columns.append((f"R{number} own", load(item / "own" / f"r{number}.json")["scores"]))
        columns.append((f"R{number} {chosen['critic']}", verdict["scores"]))
        closed = {entry["id"] for entry in verdict.get("items", []) if entry["status"] == "closed"}
        if number > 1:
            total = len(verdict["items"]) + len(verdict.get("new_defects", []))
            notes.append(f"R{number}: {len(closed)} of {total} closed")
            if (folder / "blind" / "verdict.json").exists():
                blind = load(folder / "blind" / "verdict.json")
                key = load(item / "keys" / f"r{number}.json")
                new, old = key["new"], "Y" if key["new"] == "X" else "X"
                columns.append((f"R{number} blind old/new ({chosen['blind_critic']})",
                                {name: f"{blind['scores'][old][name]}/{blind['scores'][new][name]}" for name in names}))
        number += 1
    print("| Aspect | " + " | ".join(title for title, _ in columns) + " |")
    print("|---" * (len(columns) + 1) + "|")
    for key, name in names.items():
        print(f"| {name} | " + " | ".join(str(scores[key]) for _, scores in columns) + " |")
    print("\n" + "\n".join(notes))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True)
    for function in (init, build, check, add, reveal, table):
        command = commands.add_parser(function.__name__)
        command.add_argument("item", type=Path)
        command.set_defaults(run=function)
        if function in (build, check, reveal):
            command.add_argument("round", type=int)
        if function is add:
            command.add_argument("file", type=Path, help="defects in the shape of list.json, or a bare JSON array of them")
        if function is init:
            command.add_argument("--critic", required=True, help="the model the user chose")
            command.add_argument("--via", required=True, choices=("agent", "cli"))
            command.add_argument("--blind-critic", help="another model for the blind role; default: same as --critic")
            command.add_argument("--blind-via", choices=("agent", "cli"))
        if function is build:
            command.add_argument("--previous")
            command.add_argument("--current", required=True)
    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
