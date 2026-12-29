"""Install or update a Lesson Vault. Standard library only, no network, nothing is deleted.

    python setup.py                      asks the questions here in the terminal
    python setup.py --dest D:/lesson-vault --instructions ~/.claude/CLAUDE.md --dry-run
    python setup.py --uninstall --instructions ~/.claude/CLAUDE.md

--dest          folder for the vault: new, empty, or a vault to update (your notes are kept)
--instructions  the file your AI assistant reads at the start of every chat; repeat for more than one
--capture       offer: the AI proposes a lesson after a hard fix; on-request: only when you ask
--dry-run       show what would change and write nothing
--uninstall     remove the block from the instruction files; the vault and its notes stay
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import sys
from pathlib import Path

VERSION = "0.1.0"
KIT = Path(__file__).resolve().parent
SOURCE = KIT / "vault"
MANAGED = ("AGENT_GUIDE.md", "_tools/lessons.py", "_templates/lesson.md")  # replaced on update, old copy kept
START, END = "<!-- lesson-vault:start -->", "<!-- lesson-vault:end -->"
CAPTURE = {
    "offer": "After a hard problem is fixed and checked again, propose one lesson as the guide says.",
    "on-request": "Propose or save a lesson only when the user asks for it.",
}

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8", errors="replace")


class Stop(Exception):
    """A reason to stop before anything is written."""


def full(text: str) -> Path:
    return Path(os.path.expandvars(text.strip().strip("\"'"))).expanduser().resolve()


def block(dest: Path, capture: str) -> str:
    python = "python" if os.name == "nt" else "python3"
    root = dest.as_posix()
    return "\n".join([
        START,
        "## Lesson Vault",
        f"Lessons from past work are in `{root}`. Before non-trivial work, or on an error you do not recognise, search it:",
        f'`{python} "{root}/_tools/lessons.py" search "<words>"`',
        f"Read `{root}/AGENT_GUIDE.md` before you write there. {CAPTURE[capture]}",
        "Only the user approves a lesson.",
        END,
    ])


def read(path: Path) -> str:
    if not path.exists():
        return ""
    try:
        return path.read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        raise Stop(f"{path} is not UTF-8 text, so it was left alone.")


def with_block(text: str, new: str, path: Path) -> str:
    """Put the block in, replace the one that is there, or take it out when new is empty."""
    eol = "\r\n" if "\r\n" in text else "\n"
    if text.count(START) != text.count(END) or text.count(START) > 1:
        raise Stop(f"{path} has a damaged lesson-vault block. Fix it by hand first.")
    new = new.replace("\n", eol)
    if START in text:
        tail = "" if new else r"(?:\r?\n)*"
        return re.sub(re.escape(START) + ".*?" + re.escape(END) + tail, lambda _: new, text, flags=re.S)
    if not new:
        return text
    return (text.rstrip() + eol * 2 if text.strip() else text) + new + eol


def plan_vault(dest: Path) -> list[tuple[str, Path, Path]]:
    if dest == KIT or KIT in dest.parents:
        raise Stop("Choose a folder outside the downloaded kit, so you can delete the kit later.")
    if dest.parent == dest:
        raise Stop(f"{dest} is a whole drive. Choose a folder on it, such as {dest / 'lesson-vault'}.")
    if dest.exists() and not dest.is_dir():
        raise Stop(f"{dest} is a file.")
    if not Path(dest.anchor).exists():
        raise Stop(f"The drive {dest.anchor} does not exist.")
    if dest.exists() and any(dest.iterdir()) and not (dest / "_tools/lessons.py").exists():
        raise Stop(f"{dest} already has other files in it. Choose a new or empty folder.")
    steps = []
    for source in sorted(p for p in SOURCE.rglob("*") if p.is_file() and "__pycache__" not in p.parts):
        name = source.relative_to(SOURCE).as_posix()
        target = dest / name
        if not target.exists():
            steps.append(("create", source, target))
        elif name in MANAGED and target.read_bytes() != source.read_bytes():
            steps.append(("update", source, target))
    return steps


def keep_copy(path: Path) -> None:
    """Never overwrite an earlier copy."""
    copy, number = path.with_name(path.name + ".bak"), 1
    while copy.exists():
        number += 1
        copy = path.with_name(f"{path.name}.bak{number}")
    shutil.copy2(path, copy)
    print(f"  kept the old one as {copy.name}")


def ask(question: str, default: str) -> str:
    return input(f"{question}\n  [{default}] > ").strip() or default


def ask_everything(args) -> None:
    print("Lesson Vault setup. Press Enter to take the answer in brackets. Ctrl+C stops, nothing is written yet.\n")
    args.dest = ask("Which folder should hold the vault? Any drive is fine.", str(Path.home() / "lesson-vault"))
    print("\nWhich instruction files should point to it? Separate them with ; or type none.")
    print("  Claude Code: ~/.claude/CLAUDE.md   Codex: ~/.codex/AGENTS.md   Gemini CLI: ~/.gemini/GEMINI.md")
    files = ask("  One project only: the AGENTS.md or CLAUDE.md in that project.", "none")
    args.instructions = [] if files.lower() == "none" else [f for f in files.split(";") if f.strip()]
    args.capture = "offer" if ask("\nShould the AI offer to save a lesson after a hard fix? yes or no", "yes").lower().startswith("y") else "on-request"
    print()


def run(args) -> int:
    asked = not args.dest and not args.uninstall
    if asked:
        if not sys.stdin.isatty():
            raise Stop("Say where the vault goes with --dest. See SETUP_FOR_AI.md.")
        ask_everything(args)

    # Work everything out first, so a problem in one place leaves every file as it was.
    files = list(dict.fromkeys(full(f) for f in args.instructions))
    if args.uninstall and not files:
        raise Stop("Name the files to clean with --instructions.")
    dest = None if args.uninstall else full(args.dest)
    steps = [] if dest is None else plan_vault(dest)
    text = "" if dest is None else block(dest, args.capture)
    edits = []
    for path in files:
        if path.is_dir():
            raise Stop(f"{path} is a folder. Name the file.")
        if not path.parent.is_dir():
            raise Stop(f"{path.parent} does not exist. Is that assistant installed, and is the path right?")
        old = read(path)
        new = with_block(old, text, path)
        if new != old:
            edits.append((path, new))

    if dest:
        print(f"Vault: {dest}")
    for action, _, target in steps:
        print(f"  {action} {target.relative_to(dest).as_posix()}")
    for path, _ in edits:
        print(f"{'Remove the block from' if args.uninstall else 'Add the block to'} {path}")
    if text and edits:
        print("\n" + text + "\n")
    if not steps and not edits:
        print("Nothing to change.")
        return 0
    if args.dry_run:
        print("Dry run: nothing was written.")
        return 0
    if asked and not ask("Go ahead? yes or no", "yes").lower().startswith("y"):
        print("Stopped. Nothing was written.")
        return 1

    for action, source, target in steps:
        if action == "update":
            keep_copy(target)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    for path, new in edits:
        if path.exists():
            keep_copy(path)
        path.write_bytes(new.encode("utf-8"))
    print("Done." + ("" if args.uninstall else " Start a new chat so your AI reads its instructions again."))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dest")
    parser.add_argument("--instructions", action="append", default=[], metavar="FILE")
    parser.add_argument("--capture", choices=CAPTURE, default="offer")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--uninstall", action="store_true")
    parser.add_argument("--version", action="version", version=VERSION)
    args = parser.parse_args()
    try:
        return run(args)
    except Stop as reason:
        print(f"Stopped, nothing was written: {reason}")
        return 2
    except (KeyboardInterrupt, EOFError):
        print("\nStopped, nothing was written.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
