# Reading the Code — A Guided Tour of the Two Scripts

For when you're *reading* before you can *run* (commuting, at work, on the phone). This walks
through `backup_configs.py` and `check_bgp.py` block by block, in plain language. Nothing here
requires a computer — just read the explanation, then read the block it explains, twice.

**How to read code (the method):** never top-to-bottom like a book. Find `main()` at the
bottom — that's the plot. Everything above it is just definitions waiting to be used, like
reading a menu before the meal arrives.

---

## Script 1: `backup_configs.py` — log in everywhere, save every config

### The imports (top of file)

```python
import os, sys
from datetime import date
from pathlib import Path
import yaml
from netmiko import ConnectHandler
```

"Go get the toolboxes we'll need." `os` reads environment variables, `date` knows today's
date, `Path` handles file paths, `yaml` reads the inventory file, and `ConnectHandler` is the
one that matters: Netmiko's SSH machine. One import line = one capability the script gains.

### Constants

```python
INVENTORY = Path(__file__).parent / "inventory.yaml"
SHOW_RUN  = "show running-config"
```

`__file__` means "this script's own location" — so the inventory is found *next to the
script*, no matter what folder you run it from. Values that never change get UPPERCASE names —
a convention meaning "setting, not variable."

### `load_inventory()` — the settings reader

```python
data = yaml.safe_load(path.read_text())
defaults = data.get("defaults", {})
for dev in data["devices"]:
    merged = {**defaults, **dev}
```

Reads `inventory.yaml` into a Python structure. The interesting line is `{**defaults, **dev}`:
it pours the defaults into a dict, then pours the device's own settings *on top* — so a device
inherits `username: admin` unless it declares its own. That's the same idea as OSPF interface
settings overriding process defaults.

```python
merged["password"] = os.environ.get("NET_PASS", merged["password"])
```

"If an environment variable NET_PASS exists, use it; otherwise keep the file's password."
That's the escape hatch that keeps real passwords out of files.

### `backup_one()` — do one device, safely

```python
with ConnectHandler(**conn_params) as conn:
    running = conn.send_command(SHOW_RUN, read_timeout=60)
```

The heart. `ConnectHandler(...)` opens SSH — same as you typing `ssh admin@10...`. The `with`
wrapper guarantees the session closes even if something crashes mid-way (like an SSH client
that can never leave zombie sessions). `send_command` types the command and returns the output
as a string.

```python
except NetmikoAuthenticationException:
    print(f"  [{dev['name']}] AUTH FAILED — check username/password")
    return False
```

The `try/except` blocks are the script's answers to "what if it goes wrong?" — wrong password,
unreachable device, anything else. Each prints a *human* explanation and returns `False`
instead of crashing. **This is the difference between a script and a tool:** one bad router
doesn't stop the other forty-nine.

```python
out_file.write_text(running)
```

Save the string to `backups/<today's-date>/R1.cfg`. That's it — a backup is just command output
written to a dated file.

### `main()` — the plot

```python
devices = load_inventory(INVENTORY)
out_dir = BACKUP_ROOT / date.today().isoformat()
ok = sum(backup_one(dev, out_dir) for dev in devices)
return 0 if ok == len(devices) else 1
```

Read it aloud: load the device list → make today's folder → run `backup_one` on each, counting
successes (`True` counts as 1) → exit 0 if everyone succeeded, else 1. That final 0-or-1 is the
**exit code** — the script's one-word answer ("fine" / "problem") that schedulers and pipelines
listen to.

---

## Script 2: `check_bgp.py` — read state, judge it

Same skeleton (imports → inventory → per-device function → main), so only the new ideas:

### The judgment function

```python
def peer_is_up(state_pfxrcd: str) -> bool:
    return state_pfxrcd.strip().isdigit()
```

Domain knowledge captured in one line. On IOS-XR's BGP summary, the State/PfxRcd column shows
a **number** (prefix count) when the session is Established, and a **word** (Idle, Active...)
when it isn't. So "is it all digits?" *is* the up/down test. Notice: the Python is trivial —
the *networking knowledge* made the line possible. That's your advantage over a pure coder.

### Parsing instead of reading

```python
rows = conn.send_command(BGP_SUMMARY, use_textfsm=True)
```

One argument — `use_textfsm=True` — changes everything: instead of one big string, you get a
**list of dictionaries**, one per BGP peer:

```python
[{"bgp_neigh": "2.2.2.2", "state_pfxrcd": "14"}, {"bgp_neigh": "10.0.12.2", "state_pfxrcd": "Idle"}]
```

Now code can loop over peers and check each one. (TextFSM matched the text against a
community-maintained template — that's the machinery.)

```python
if not isinstance(rows, list):
    return [f"{dev['name']}: could not parse BGP summary ..."]
```

Defensive check: if parsing failed (no template, no BGP running), `rows` comes back as a plain
string instead of a list — catch it and *say so clearly* rather than crash. Expect to actually
see this message on your first run; fixing it is a planned exercise (ROADMAP Stage 1).

```python
peer = row.get("bgp_neigh") or row.get("neighbor") or row.get("neighbor_id", "?")
```

`.get()` means "give me this field, or nothing if absent" — and the `or` chain tries three
possible field names because template versions differ. Real-world code is full of this kind of
tolerance.

### The decision

```python
if problems:
    for p in all_problems: print(f"  ! {p}")
    return 1
return 0
```

Collect problems from every device; if any exist, list them and exit 1. Healthy = silence and
exit 0. This shape — *collect problems, report, exit code* — is the shape of every check
you'll ever write, including the pytest versions later.

---

## The five ladder scripts (`learn/`) in one line each

1. `01_devices.py` — a list and a loop: "for each router, print something."
2. `02_classify.py` — add if/elif/else: "make a decision about each one."
3. `03_functions.py` — wrap logic in `def` so it's reusable and testable.
4. `04_parse_output.py` — the big one: turn saved `show` text into data, flag problems.
5. `05_ssh_one_router.py` — same parsing, but the text comes live from R1 over SSH.

Then re-read the two scripts above — you'll recognize every part: 01's loop is in `main()`,
02's decision is `peer_is_up()`, 03's functions are everywhere, 04's parsing is
`use_textfsm=True`, 05's SSH is `ConnectHandler`.

---

## Pocket Python reference (just enough for these scripts)

| You see | It means |
|---|---|
| `def name(x):` | Define a reusable block; `return` hands back its answer |
| `f"text {var}"` | String with variables filled in |
| `{"key": "value"}` | Dict — a labeled record, like one row of `show` output |
| `[a, b, c]` | List — an ordered collection to loop over |
| `for x in things:` | Do the block once per item |
| `with X as y:` | Use X, guaranteed clean-up after (sessions, files) |
| `try / except` | Attempt it; if this error happens, do that instead |
| `x.get("k", d)` | Dict lookup that returns `d` instead of crashing if absent |
| `a or b` | First one that isn't empty/None |
| `sys.exit(n)` | Quit with exit code n (0 = success) |

---

**When you get home:** don't start here. Start at `learn/01_devices.py`, and only re-open this
tour when you reach the real scripts. Reading prepares recognition; running builds the skill.

**Want the general method, not just these two scripts?** See
[07-how-to-read-code.md](07-how-to-read-code.md) — the reusable six-question checklist this tour
was built from, meant to work on any script, including ones you haven't seen yet.
