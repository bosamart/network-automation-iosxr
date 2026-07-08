# How to Read Code — A General Method

Not a walkthrough of one script — a method you can point at *any* code, including code Claude
Code writes for you tomorrow. [02-reading-the-code.md](02-reading-the-code.md) is the worked
example (two specific scripts, line by line); this doc is the reusable method behind it.

**Why this is the actual skill now.** Tools like Claude Code mostly *write* the code. What you
still have to do yourself is decide whether to trust it. That's a reading skill, not a writing
skill — and it's closer to what you already do than it feels. Reading `show bgp summary` and
knowing a peer is wrong before you've even parsed every field is the same instinct as reading a
script and knowing a line is wrong before you've traced every variable. You're not starting from
zero here.

---

## The method — six questions, in order

Don't read top-to-bottom like a book. Ask these, in this order, on *any* script before you trust
or run it:

**1. Where does it start?** Find `main()` (or the `if __name__ == "__main__":` block at the
bottom — see [rung 4](../python/learn/04_parse_output.py)'s note on what that line means).
Everything else is just definitions waiting to be called from there. Read the plot before the
characters.

**2. What does it read?** Inputs: files it opens, arguments it takes (`--lab`, `--phase`),
environment variables (`NET_PASS`), what it connects to. If you can't say what feeds it, you
can't predict what it'll do.

**3. What does it *change*?** This is the one that matters most and gets skipped most. Reading a
config is safe. Does this script only read (`show` commands), or does it write — push config,
delete a file, commit something? A script that only reads can't hurt you. Find every line that
touches the network or the filesystem and ask "what happens if this is wrong?"

**4. What happens when it's wrong?** Find the `try` / `except` blocks. What does the script do on
a timeout, a bad password, a device that's down? Does it stop cleanly, skip and continue, or
silently swallow the problem? A script with no error handling at all is a red flag — it means
nobody thought about the day it fails.

**5. What's the observable result?** The `return 0` / `return 1` / `sys.exit()` at the end. This
is the script's one-word answer: did it work? Scripts that don't have a clear answer to this
(or that could print an error but still exit 0) are worse than no script — see
`docs/00-automation-concepts.md`'s "Exit codes are contracts" line.

**6. Could I have written this?** Not "would I have," — *could* I, if I had to, slower and
uglier. If the answer is genuinely no because there's a concept you don't recognize, that's the
thing to ask about. If the answer is "yes, this is just what I'd have written but faster," you've
actually understood it — you're not just trusting it.

---

## Red flags — specific to AI-written code

Ask these on anything Claude Code (or any AI tool) hands you, before running it against real
routers:

- **Does it touch more than I asked for?** A script that was supposed to read BGP state
  shouldn't also be writing config. Scope creep in generated code is a real failure mode.
- **Is there a rollback, or a point of no return?** `wipe_lab.py` in this repo is the example
  done right — it refuses to run without a sanity check, and even then you're told to test on
  one device first. A destructive script with *no* safety rail is a script you haven't finished
  reviewing yet.
- **Are credentials or IPs hardcoded, or do they come from a gitignored file / env var?** Every
  script in this repo pulls from `inventory.yaml` (gitignored) or `NET_PASS` — never a literal
  password in the `.py` file. If you ever see one, that's the line to fix before anything else.
- **Can I explain every unfamiliar line, or did I just accept it?** If a line does something you
  can't explain, that's not a reason to distrust the code — it's a reason to ask "what does this
  do and why" before running it. That's a five-second question. Skipping it is how you end up
  unable to debug the thing when it breaks at 2am.

---

## Try it now

Apply the six questions to [`wipe_lab.py`](../python/wipe_lab.py) — the highest-stakes script in
this repo (it can lock you out of a router if the base config is wrong). Specifically:

1. Where does it start? What's the very first thing `main()` does?
2. What does it read, and what does it change?
3. Find the `sanity_check()` function. What is it actually protecting against, and why isn't a
   passing sanity check the same as "this base file is definitely correct"?
4. What does the script do differently on success vs. `FAILED`?
5. Trace what happens if you run it with `--devices R1` vs. no `--devices` flag at all.

If you can answer all five without me, you've read it — not just accepted it.

---

**Next:** [02-reading-the-code.md](02-reading-the-code.md) for the worked example on
`backup_configs.py`/`check_bgp.py`, then try the six questions on `deploy_phase.py` yourself —
it's the next script up in complexity from those two.
