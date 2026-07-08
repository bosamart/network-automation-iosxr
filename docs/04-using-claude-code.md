# Using Claude Code — For a First-Timer

You know networking. You're new to Claude Code and to writing code day-to-day. This doc is the
missing piece: what Claude Code actually is, how it fits into *this* lab's setup, and how to work
with it well. Read once before your next session; it'll make everything else click faster.

---

## What Claude Code actually is

Not a chatbot in a browser tab. It's a program that runs **inside your terminal**, in the same
WSL2 Ubuntu shell where you'd normally type `python3` or `ssh`. The difference: you type in
plain English, and it can *actually do things* — read files, edit them, run your scripts, check
the output, and react to what it sees. When you type `claude` in a terminal, you're starting a
conversation with something that has hands on your keyboard, not just an opinion.

That's why it could run `python3 01_devices.py` for you a moment ago and show you the real
output — it's not describing what the script *would* do, it ran it.

---

## The setup you're actually working in

This project has **three copies** of the same folder, and knowing which is which stops 90% of
confusion:

```
G: drive (Google Drive)          →  the "master" copy. Desktop Claude app (Cowork) reads here.
        │  rsync (one-way, G: → WSL)
        ▼
~/network-engineering (WSL)      →  where YOU and Claude Code actually work, run scripts, test
        │  rsync (one-way, WSL → G:, Automation/ folder only)
        ▼
G: drive again                   →  Automation/ changes flow back so Google Drive backs them up
        │  git push
        ▼
GitHub (bosamart/network-automation-iosxr)  →  the public record, your portfolio
```

**Why WSL and not just Windows?** Python, Netmiko, and git run better on Linux than on Windows
directly — WSL2 gives you a real Linux environment without leaving your Windows PC. This is also
why the [Linux lab](../../Labs/Linux-for-Network-Engineers/README.md) exists as its own topic.

**You don't need to manage this by hand.** Ask Claude Code "sync Automation to GitHub" and it
runs the rsync + git commands — but it will *always* show you what changed and ask before
pushing anything public. That's not extra caution for your benefit only; it's how every serious
engineer works.

---

## How a session actually goes

1. Open a WSL terminal, `cd ~/network-engineering`, type `claude`.
2. Say what you want in plain language: "let's continue the automation lab" or "phase 3 broke,
   here's the error." No special syntax needed — you already did this today.
3. Claude reads relevant files *before* touching anything (this project's `CLAUDE.md` requires
   it — every session reads the lab's own `README.md` first).
4. For anything risky — pushing to GitHub, deleting files, changing shared config — it stops and
   asks first. You saw this today with the git push. That's deliberate, not a limitation.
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

You're already doing this well — today's session started with "help me work from phase 0" and
that was enough context because the README made the rest obvious.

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
