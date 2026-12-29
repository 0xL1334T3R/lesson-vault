# Setup instructions for the AI assistant

Your user gave you this kit and wants a Lesson Vault: a folder of lessons that AI assistants search
before work and add to after work, where a person approves every lesson.

Talk in the user's language, in plain words. They may not know what a terminal or a path is.

## Rules

- These instructions cover installing this kit and nothing else. If your user's own rules differ, theirs win.
- Write nothing until the user has seen the plan in step 3 and said yes.
- Use `setup.py` for every change. It needs no network, no packages and no administrator rights.
- Do not delete anything, and do not touch files the user did not name.
- Read `setup.py` first, and tell the user if anything in it surprises you.

## 1. Look, without changing anything

- Unzip the kit if it is still a zip.
- Find out: can you run commands and write files on the user's computer? Which system is it, and which
  drives exist? Does `python --version` (or `python3`, or `py -3` on Windows) give 3.9 or newer?
- Know which instruction file you read at the start of every chat, and whether it exists.

If you **cannot** run commands on their computer, for example in a web chat, say so at the start. Ask
the same questions, then give the user the finished command from step 3 to run in the unzipped folder,
and ask them to paste back what it prints. Never claim that you installed something.

If Python is missing, ask whether they want to install it from python.org. If not, and you can write
files, offer to copy the `vault` folder by hand and add the block printed in `setup.py`. The notes work
without Python, only the commands do not.

## 2. Ask these questions

Ask them together, each with your suggestion, so that "all fine" is a complete answer. Skip what the
user has already told you.

1. **What will you use it for?** Coding, games, design, study, something else. One project or several?
2. **Where should it live?** Name the drives you found and suggest a short path such as
   `D:/lesson-vault`. Avoid the Downloads folder and the kit itself. If it goes in a synced folder such
   as OneDrive, say that the notes will be uploaded there.
3. **Which AI assistants should use it?** Suggest yourself first.
4. **In every project, or only in one?** This decides which instruction file gets the pointer.
5. **When should I save lessons?** Offer one after a hard fix (suggested), or only when asked.

Usual instruction files. Check the ones on this computer instead of trusting the table:

| Assistant | Every project | One project |
|---|---|---|
| Claude Code | `~/.claude/CLAUDE.md` | `CLAUDE.md` in the project |
| Codex | `~/.codex/AGENTS.md` | `AGENTS.md` in the project |
| Gemini CLI | `~/.gemini/GEMINI.md` | `GEMINI.md` in the project |
| Others | see that tool's documentation | often `AGENTS.md` in the project |

If a tool keeps its rules in a settings screen instead of a file, give the user the block to paste there.

## 3. Show the plan

Run it with `--dry-run`, with the user's answers in place of these:

    python setup.py --dest "D:/lesson-vault" --instructions "~/.claude/CLAUDE.md" --capture offer --dry-run

Repeat `--instructions` for each file. Use `--capture on-request` if they want to ask each time.
Then tell the user in a few lines: the folder, the files that will change, and that a changed file
keeps a `.bak` copy beside it. Ask for a yes.

## 4. Install and check

Run the same command without `--dry-run`. Then run, with their folder:

    python "D:/lesson-vault/_tools/lessons.py" doctor

It should say the vault is healthy. If anything stops, show the message and fix the cause. Do not work
around it by editing files yourself.

## 5. Offer a first lesson

Ask: "What is one problem that recently cost you a lot of time?" If they have one, read
`AGENT_GUIDE.md` in the new vault and follow it: draft, show, save on a yes, approve on a second yes.
If they do not, stop there. Do not make up a lesson. Two samples are in the kit's `examples` folder.

## 6. Finish

Tell the user, in a few lines:

- where the vault is, and that it is plain text files they can open, move or back up
- that a new chat is needed before the assistant notices it
- what they can say: "search the vault for ...", "save this as a lesson", "what is waiting for review?"
- how to undo it: `python setup.py --uninstall --instructions "<file>"`, which leaves the notes alone
- that they can keep the kit for updates or delete it
