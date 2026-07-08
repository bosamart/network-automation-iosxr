# Using Claude Code — For a First-Timer

You know networking. You're new to Claude Code and to writing code day-to-day. This doc is the
missing piece: what Claude Code actually is, how it fits into *this* lab's setup, and how to work
with it well. Read once before your next session; it'll make everything else click faster.

---

## What Claude Code actually is

Not a chatbot in a browser tab. It's a program that runs **inside your terminal**, in the same
shell where you'd normally type `python3` or `ssh`. The difference: you type in plain English,
and it can *actually do things* — read files, edit them, run your scripts, check the output, and
react to what it sees. When you type `claude` in a terminal, you're starting a conversation with
something that has hands on your keyboard, not just an opinion.

So when you ask it to run `python3 01_devices.py`, it shows you the *real* output — it's not
describing what the script *would* do, it actually ran it.

---

## Where your code actually lives

Keep this simple mental model, whatever your exact setup ends up being:

```
Your local clone (WSL/Linux, or macOS/Linux directly)
        │   this is where YOU and Claude Code actually work: edit, run, test
        │   git add / git commit / git push
        ▼
GitHub  →  the public record — your portfolio, and how others (or future-you) see the work
```

If you're on Windows, doing the actual work inside **WSL2** (Windows Subsystem for Linux) rather
than native Windows is worth setting up — Python, Netmiko, and git all run more smoothly on
Linux. See the [Linux lab](../../Labs/Linux-for-Network-Engineers/README.md) for why and how.
Some setups add a cloud-synced folder (Google Drive, OneDrive, etc.) as a backup layer between
your local clone and GitHub — if you do that, keep the sync **one-directional** for any folder
you're actively editing, or you'll end up fighting yourself over which copy is current.

**You don't need to manage git by hand if you don't want to.** Ask Claude Code "commit this and
show me what changed" and it runs the commands — but it will *always* show you the diff and ask
before pushing anything public. That's not extra caution for your benefit only; it's how every
serious engineer works, human or AI.

---

## How a session actually goes

1. Open a terminal, `cd` into your clone of this repo, type `claude`.
2. Say what you want in plain language: "let's continue the automation lab" or "phase 3 broke,
   here's the error." No special syntax needed.
3. Claude reads relevant files *before* touching anything (this project's `CLAUDE.md` requires
   it — every session reads the lab's own `README.md` first).
4. For anything risky — pushing to GitHub, deleting files, changing shared config — it stops and
   asks first. That's deliberate, not a limitation.
5. When you're done, just close the terminal. Nothing is lost — the files on disk are the only
   thing that matters, and those are saved as you go.

---

## How to ask for things well

You don't need precise technical wording — that's the point of a language interface. But a
little context goes a long way:

| Vague | Better |
|---|---|
| "fix it" | "check_bgp.py printed a traceback, here's the last few lines: ..." |
| "make it better" | "the docs feel too dense for a first-timer, simplify section 2" |
| "do the thing" | "run rung 3 and explain what `return` did differently from rung 2's `print`" |

Even something as short as "help me work from phase 0" is enough context when the README makes
the rest obvious — you don't need to over-explain, just point at where you are.

**When something goes wrong**, paste the actual error text rather than describing it from memory.
The last line of a Python traceback almost always names the real problem (`ModuleNotFoundError`,
`NameError`, etc.) — this project's own docs say the same thing about reading router errors.

---

## Where Claude Code's help fits the "never automate what you haven't done by hand" rule

This project's core rule — don't automate something you don't understand — applies to *how you
learn Claude Code too*. Good use looks like:

- Run the script yourself, read the real output, *then* ask "why did this line do that?"
- Ask it to explain code before asking it to change code.
- Push back / ask "why" when an explanation uses a term you don't know — that's what the
  glossary in [00-automation-concepts.md](00-automation-concepts.md) is for, and Claude will
  expand on any of it live.

Bad use looks like accepting changes you can't explain afterward. The "Can I explain it?"
questions at the bottom of every script exist for exactly this — they're the same checkpoint
whether the code came from you or from a session with Claude.

---

## What Claude Code can't do for you

- It can't sit the EVE-NG lab up at your home server — that's your PC, your hands.
- It can't give you the *judgment* call on what a real fix should be — it can gather evidence
  (run checks, read logs) fast, but the "why" behind a design choice is still your job to
  understand, not just accept.
- It won't push to GitHub, delete a branch, or run a destructive command without asking —
  by design, so don't expect (or want) it to move faster than you can review.

---

**Next:** if you haven't yet, go back to [00-automation-concepts.md](00-automation-concepts.md)
for the networking-automation ideas themselves, and `python/learn/` to keep climbing the ladder.
