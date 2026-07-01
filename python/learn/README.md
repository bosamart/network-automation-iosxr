# learn/ — Python from zero, the network-engineer way

You know the syntax (variable, loop, if/else, array). What's been missing is
*reps on real problems*. This folder is that: five small scripts, each one rung
up, each using your own diamond-topology routers as the data.

**The rule that actually makes you learn:** type it, run it, break it, fix it.
Don't read these like a book. Run each one, then do the "Can I explain it?"
questions at the bottom of the file before moving up.

## The ladder

| Rung | File | New idea | Needs a router? |
|------|------|----------|-----------------|
| 1 | `01_devices.py` | list of devices + a loop | No |
| 2 | `02_classify.py` | if / elif / else — make a decision | No |
| 3 | `03_functions.py` | `def` / `return` — reusable logic | No |
| 4 | `04_parse_output.py` | read saved `show` output, flag down interfaces | No |
| 5 | `05_ssh_one_router.py` | SSH a live router, reuse the rung-4 parser | **Yes** |

Rungs 1–4 run on your laptop with nothing installed. Do them first, in order.

## How to run (rungs 1–4)

```bash
cd Automation/python/learn
python3 01_devices.py
python3 02_classify.py
python3 03_functions.py
python3 04_parse_output.py
```

If `python3` isn't found on Windows, try `python`.

## How to run rung 5 (needs the EVE-NG lab up)

```bash
cd Automation/python
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
# edit the host IP in learn/05_ssh_one_router.py to your R1 mgmt address
python3 learn/05_ssh_one_router.py
```

## Why this order works

Each rung adds exactly one new idea and reuses everything before it. By rung 5
the *only* new thing is "open an SSH session" — the loop, the if/else, the
function, the parsing are all things you already wrote by hand. That's why the
existing scripts next door stop looking like magic:

- `../backup_configs.py` — rung 5's shape, but loops every device and handles
  auth/timeout errors. Read it after you finish rung 5; you'll recognise every
  piece.
- `../check_bgp.py` — read state, parse it, decide if a peer is down. Pure
  rung 4 thinking on BGP output.

> This is the same job those PHP/Python "log in and collect from routers" web
> apps do — screen-scraping `show` output. You're building the engine first.
> A web front end is a separate skill you can add later if you ever want one.

## When you're stuck

A red error (traceback) is the lesson, not the failure. Read the **last** line
first — it names what went wrong. Most early errors are a typo, wrong
indentation, or a missing quote/colon. Fix one thing, rerun.
