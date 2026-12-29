"""Lesson Vault: search, draft, review and approve lessons. Standard library only, no network.

    python lessons.py search "datastore retry" [--project my-game] [--tag data] [--drafts]
    python lessons.py add --title "..." --project shared --tags data,save --rule "..." [--kind mistake]
                          [--confidence measured --evidence "commit abc123"]
    python lessons.py review
    python lessons.py approve <part of the file name> --by "Your name"
    python lessons.py doctor
"""

from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
import unicodedata
from pathlib import Path

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
INBOX = "00_INBOX"
KINDS = {
    "lesson": "01_Lessons",
    "postmortem": "02_Postmortems",
    "recipe": "03_Recipes",
    "mistake": "04_Mistakes",
    "number": "05_Numbers",
}
CONFIDENCE = ("measured", "rule-of-thumb")
REQUIRED = ("title", "status", "kind", "project", "tags", "confidence")
SECTIONS = ("Context", "What happened", "Root cause", "Fix", "Rule", "Applies when")
TODO = "(fill in)"
INBOX_WARN = 15


def fold(text: str) -> str:
    """Lower case without accents, so a search works in any language."""
    text = unicodedata.normalize("NFKD", text.lower().replace("đ", "d"))
    return "".join(c for c in text if not unicodedata.combining(c))


def slugify(text: str) -> str:
    return re.sub(r"[^\w]+", "-", fold(text)).strip("-")[:70] or "note"


def quote(text: str) -> str:
    return json.dumps(" ".join(text.split()), ensure_ascii=False)


def parse(path: Path) -> tuple[dict, str]:
    text = path.read_text(encoding="utf-8-sig")
    meta: dict = {}
    match = re.match(r"---\n(.*?)\n---\n?(.*)", text, re.S)
    if not match:
        return meta, text
    for line in match.group(1).splitlines():
        key, colon, value = line.partition(":")
        value = value.strip()
        if not colon:
            continue
        if value.startswith("[") and value.endswith("]"):
            meta[key.strip()] = [v.strip().strip("\"'") for v in value[1:-1].split(",") if v.strip()]
        else:
            try:
                meta[key.strip()] = str(json.loads(value)) if value.startswith('"') else value
            except ValueError:
                meta[key.strip()] = value.strip('"')
    return meta, match.group(2)


def write(path: Path, text: str) -> None:
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(text.encode("utf-8"))


def section(body: str, name: str) -> str:
    match = re.search(rf"^##[ \t]+{re.escape(name)}[ \t]*\n(.*?)(?=^##[ \t]|\Z)", body, re.S | re.M | re.I)
    return match.group(1).strip() if match else ""


def tags_of(meta: dict) -> list[str]:
    tags = meta.get("tags")
    return tags if isinstance(tags, list) else []


def notes(folders):
    for folder in folders:
        for path in sorted((ROOT / folder).glob("*.md")):
            if path.name.lower() != "readme.md":
                yield path, *parse(path)


def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def problems_in(meta: dict, body: str) -> list[str]:
    """What stops a note from being a finished lesson."""
    found = [f"missing '{f}'" for f in REQUIRED if not meta.get(f)]
    if meta.get("kind") not in KINDS:
        found.append(f"kind must be one of {', '.join(KINDS)}")
    if meta.get("confidence") not in CONFIDENCE:
        found.append(f"confidence must be one of {', '.join(CONFIDENCE)}")
    if meta.get("confidence") == "measured" and not meta.get("evidence"):
        found.append("'measured' needs evidence")
    found += [f"section '{s}' is empty" for s in SECTIONS if section(body, s) in ("", TODO)]
    return found


def cmd_search(args) -> int:
    terms = fold(" ".join(args.query)).split()
    wanted = {fold(t) for t in args.tag or []}
    hits = []
    for path, meta, body in notes([*KINDS.values(), *([INBOX] if args.drafts else [])]):
        if args.project and meta.get("project") not in (slugify(args.project), "shared"):
            continue
        tags = fold(" ".join(tags_of(meta)))
        if not wanted <= {fold(t) for t in tags_of(meta)}:
            continue
        title, rule, text = fold(meta.get("title", "")), fold(section(body, "Rule")), fold(body)
        value = sum(5 * (t in title) + 4 * (t in tags) + 3 * (t in rule) + (t in text) for t in terms)
        if value or not terms:
            hits.append((-value, meta.get("title", path.stem), path, meta, body))
    hits.sort(key=lambda h: h[:2])
    if not hits:
        print("No matching lessons." + ("" if args.drafts else " Drafts are hidden, use --drafts to include them."))
    for _, title, path, meta, body in hits[: args.limit]:
        print(f"- {title}  [{meta.get('status')}; {meta.get('project')}; {meta.get('confidence')}]")
        print(f"    RULE: {section(body, 'Rule') or '(missing)'}")
        print(f"    {rel(path)}")
    return 0


def cmd_add(args) -> int:
    if args.confidence == "measured" and not args.evidence:
        print("A 'measured' lesson needs --evidence: a commit, file and line, number or capture.")
        return 2
    slug = slugify(args.title)
    for path, meta, _ in notes([*KINDS.values(), INBOX]):
        if slugify(meta.get("title", "")) == slug:
            print(f"Already in the vault: {rel(path)}. Improve that note instead.")
            return 1
    today = datetime.date.today().isoformat()
    tags = [t for t in (re.sub(r"[\[\],\"']", "", t).strip().lower() for t in args.tags.split(",")) if t]
    given = {
        "Context": args.context, "What happened": args.happened, "Root cause": args.cause,
        "Fix": args.fix, "Rule": args.rule, "Applies when": args.applies or ", ".join(tags),
    }
    head = [
        f"title: {quote(args.title)}", "status: draft", f"kind: {args.kind}", f"project: {slugify(args.project)}",
        f"tags: [{', '.join(tags)}]", f"confidence: {args.confidence}", f"evidence: {quote(args.evidence)}", f"created: {today}",
    ]
    body = "\n".join(f"## {name}\n{given[name] or TODO}\n" for name in SECTIONS)
    path = ROOT / INBOX / f"{today}-{slug}.md"
    write(path, "---\n" + "\n".join(head) + f"\n---\n# {' '.join(args.title.split())}\n\n{body}")
    print(f"Draft saved: {rel(path)}")
    empty = [s for s in SECTIONS if not given[s]]
    if empty:
        print("Still to fill in: " + ", ".join(empty))
    waiting = len(list(notes([INBOX])))
    if waiting > INBOX_WARN:
        print(f"WARNING: {waiting} drafts are waiting. Review them before adding more.")
    return 0


def cmd_review(_args) -> int:
    rows = list(notes([INBOX]))
    print(f"{len(rows)} draft(s) waiting." if rows else "The inbox is empty.")
    for path, meta, body in rows:
        print(f"- {path.name}  [{meta.get('project')}; {meta.get('kind')}; {meta.get('confidence')}]")
        print(f"    RULE: {section(body, 'Rule') or '(missing)'}")
        for problem in problems_in(meta, body):
            print(f"    TO FIX: {problem}")
    return 0


def cmd_approve(args) -> int:
    key = args.name.lower()
    found = [n for n in notes([INBOX]) if key in n[0].name.lower()]
    if len(found) != 1:
        print(f"Need exactly 1 draft matching '{args.name}', found {len(found)}.")
        return 1
    path, meta, body = found[0]
    problems = problems_in(meta, body)
    if problems:
        print("Not approved. Fix the draft first:\n" + "\n".join(f"- {p}" for p in problems))
        return 1
    target = ROOT / KINDS[meta["kind"]] / path.name
    if target.exists():
        print(f"Not approved: {rel(target)} already exists.")
        return 1
    stamp = f"status: approved\napproved: {datetime.date.today().isoformat()}\napproved_by: {quote(args.by)}"
    text = re.sub(r"^status:.*$", lambda _: stamp, path.read_text(encoding="utf-8-sig"), count=1, flags=re.M)
    write(target, text)
    path.unlink()
    print(f"Approved: {rel(target)}")
    return 0


def cmd_doctor(_args) -> int:
    count = 0
    seen: dict[str, str] = {}

    def report(where: str, what: str) -> None:
        nonlocal count
        count += 1
        print(f"{where}: {what}")

    for path, meta, body in notes([*KINDS.values(), INBOX]):
        where, draft = rel(path), path.parent.name == INBOX
        if not draft:
            for problem in problems_in(meta, body):
                report(where, problem)
            if KINDS.get(meta.get("kind", "")) != path.parent.name:
                report(where, f"kind '{meta.get('kind')}' does not match its folder")
        if meta.get("status") != ("draft" if draft else "approved"):
            report(where, f"status '{meta.get('status')}' does not match its folder")
        slug = slugify(meta.get("title", path.stem))
        if slug in seen:
            report(where, f"same title as {seen[slug]}")
        seen.setdefault(slug, where)
    waiting = len(list(notes([INBOX])))
    if waiting > INBOX_WARN:
        report(INBOX, f"{waiting} drafts are waiting for review")
    print(f"{count} problem(s) found." if count else f"Vault is healthy: {len(seen) - waiting} lesson(s), {waiting} draft(s).")
    return 1 if count else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("search", help="find approved lessons")
    p.add_argument("query", nargs="*")
    p.add_argument("--project", help="this project plus everything marked 'shared'")
    p.add_argument("--tag", action="append")
    p.add_argument("--drafts", action="store_true", help="also search drafts nobody has approved")
    p.add_argument("--limit", type=int, default=8)
    p.set_defaults(run=cmd_search)

    p = sub.add_parser("add", help="write a draft to the inbox")
    p.add_argument("--title", required=True)
    p.add_argument("--rule", required=True, help="one sentence someone can act on")
    p.add_argument("--tags", required=True, help="comma separated")
    p.add_argument("--project", default="shared")
    p.add_argument("--kind", choices=KINDS, default="lesson")
    p.add_argument("--confidence", choices=CONFIDENCE, default="rule-of-thumb")
    for name in ("evidence", "context", "happened", "cause", "fix", "applies"):
        p.add_argument(f"--{name}", default="")
    p.set_defaults(run=cmd_add)

    sub.add_parser("review", help="list drafts and what they still need").set_defaults(run=cmd_review)

    p = sub.add_parser("approve", help="move one draft into the vault, after a person said yes")
    p.add_argument("name", help="part of the draft's file name")
    p.add_argument("--by", required=True, help="the person who approved it")
    p.set_defaults(run=cmd_approve)

    sub.add_parser("doctor", help="check every note").set_defaults(run=cmd_doctor)
    args = parser.parse_args()
    return args.run(args)


if __name__ == "__main__":
    sys.exit(main())
