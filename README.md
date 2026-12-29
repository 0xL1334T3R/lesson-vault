# Lesson Vault

**Your AI writes the draft. You decide what it learns.**

Assistants forget what went wrong last week, and notes they write for themselves fill up with guesses.
Lesson Vault is a folder of plain text lessons that any AI assistant can search before it works. A
lesson gets in only when a person approves it, and it can only be called "measured" with evidence.

> Are you an AI assistant whose user gave you this kit? Read [SETUP_FOR_AI.md](SETUP_FOR_AI.md) and follow it.

## Set it up

1. Download `lesson-vault-x.y.z.zip` from **Releases**.
2. Give it to your AI assistant with this message:

   ```text
   Unzip this, read SETUP_FOR_AI.md and set it up for me. Ask me what you need to know first.
   ```

3. Answer its questions: what you use it for, which drive and folder, which assistants, when to save.

It shows you the plan before it writes anything. This works best with an assistant that can run commands
on your computer, such as Claude Code, Codex or Gemini CLI. A web chat can only guide you, and you run
one command yourself.

No AI at hand? Unzip it and run `python setup.py`. It asks the same things. You need Python 3.9 or newer
and nothing else.

## How it works

```text
hard problem fixed and checked again
        -> the AI asks five questions about it, and drops it if the answers are weak
        -> you say yes: a draft goes to 00_INBOX
        -> you read it and approve it: it becomes a lesson
        -> next time, the AI searches the vault before it starts
```

Every lesson has the same six parts: context, what happened, root cause, fix, a one-sentence rule, and
when it applies. A draft with an empty part cannot be approved. See two samples in [examples](examples).

| Command | What it does |
|---|---|
| `lessons.py search "words"` | Finds approved lessons, in any language, with or without accents |
| `lessons.py add ...` | Writes a draft |
| `lessons.py review` | Lists drafts and what they still need |
| `lessons.py approve "name" --by "You"` | Moves a draft into the vault |
| `lessons.py doctor` | Finds incomplete, duplicate or misplaced notes |

You can also open the folder in Obsidian. `Review Queue.base` lists what is waiting.

## Where it comes from

We built this workflow while making Roblox games, where the same kinds of problem kept coming back:
player data, purchases, interfaces on phones, and Studio behaving differently from a live server.
Nothing in the kit depends on Roblox, so it works for any project. It ships without our own lessons,
because yours are the ones worth keeping.

## What it does to your computer

- It creates one folder, where you choose.
- It adds a short marked block to the instruction files you name, and keeps a `.bak` copy of each.
- It uses no network, no packages and no administrator rights. It deletes none of your files.
- To update, set up a newer kit over the same folder. Your notes stay as they are.
- To undo, run `python setup.py --uninstall --instructions "<file>"`. The vault stays.

## Limits

- Approval is a rule the assistant is told to follow, not a lock. An assistant that can run commands
  could approve a draft itself. Each lesson records who approved it, so read new ones now and then.
- Search matches words, not meaning. Put the words you would search for in the title.
- What an assistant reads from the vault goes to the company that runs it. Keep secrets out.

Made by [Zero Trust Studio](https://ztlabs.tech). MIT license.
