# Network Automation Concepts — Start Here (Beginner Friendly)

Read this before running any script. No programming background assumed beyond "I've seen
Python." Every tool in this folder exists to do one of three things a human does by hand:

1. **Read** device state (`show` commands, log in and look)
2. **Change** device config (paste commands, commit)
3. **Decide** if things are correct (compare what you see to what you expect)

Automation is those three, done by code — faster, identically every time, across any number
of devices.

---

## Why bother? The honest math

Logging into 4 lab routers takes 5 minutes. Into 50 production routers, an hour — and by
router 30 you're careless. A script does 50 in 2 minutes, checks all of them the same way,
and never gets tired at 2am. The point isn't typing speed. It's:

- **Consistency** — the script does exactly the same thing on device 1 and device 50.
- **Proof** — a script can *check* its own work ("did BGP stay up after my change?").
- **Memory** — a script in git is documentation that can't drift from reality.

> **The rule of this repo:** never automate a task you haven't done by hand. You can't debug
> a script's output if you don't know what correct looks like.

---

## How a script talks to a router

There is no magic: the script opens an **SSH session** — the same one you open in your
terminal — types commands, and reads the text that comes back.

**Netmiko** is the Python library that handles the annoying parts: logging in, waiting for
the prompt, disabling `--More--` paging, knowing that IOS-XR needs `commit` after config.
When you see this in our scripts:

```python
with ConnectHandler(device_type="cisco_xr", host="...", username="...", password="...") as conn:
    output = conn.send_command("show running-config")
```

that's literally: SSH in, type the command, hand me the text, log out. `output` is one big
Python string — identical to what you'd see on screen.

---

## The most important idea: raw text → structured data

`show bgp summary` output is text formatted for *human eyes*. Code can't reliably answer
"is peer 2.2.2.2 up?" from raw text without help. **Parsing** converts the text into
structured data:

```
Raw:     "2.2.2.2    0 65000  1224  1220 ... 00:19:23        14"
Parsed:  {"neighbor": "2.2.2.2", "as": "65000", "state_pfxrcd": "14"}
```

Now code can check `state_pfxrcd.isdigit()` → peer is Established. That one step — text to
dictionary — is the difference between "running commands with Python" and actual automation.
**TextFSM** is the parsing engine; **ntc-templates** is a free library of ready-made parsing
templates for hundreds of `show` commands. `check_bgp.py` uses both.

---

## The tools in this folder, one paragraph each

**Python + Netmiko** (`python/`): maximum control. You write every step: connect, run, parse,
decide. Best for learning (nothing is hidden) and for custom logic. All our first scripts are
this.

**NAPALM** (next step, see `DESIGN-napalm-push.md`): a library one level above Netmiko. Instead
of sending CLI lines, you call functions — `get_bgp_neighbors()` returns a ready-made dict (no
parsing needed!), `load_replace_candidate()` + `compare_config()` shows you a **diff before
committing**. It rides IOS-XR's native candidate/commit system.

**Ansible** (`ansible/`): a different philosophy. You don't write *steps*, you declare a
*desired state* in YAML, and Ansible figures out the steps. Key property: **idempotency** —
running the same playbook twice changes nothing the second time, because the device already
matches. Less code, less control. Real shops use Python for ad-hoc/custom work and Ansible
for repeatable desired-state.

**pytest** (later, Stage 5): a test framework. Network checks written as tests —
`test_bgp_established()` — that pass or fail. A change is "done" when the tests pass.

---

## Reading the scripts — a beginner's map

Both current scripts have the same skeleton. Learn it once:

```
load_inventory()      # read devices + credentials from inventory.yaml
      │
for each device:      # loop
    connect (SSH)     #   Netmiko ConnectHandler
    send command      #   get raw text (or parsed rows with use_textfsm=True)
    decide            #   is this OK? collect problems
      │
print summary         # human-readable result
sys.exit(0 or 1)      # exit code: 0 = all good, 1 = problems
```

That last line matters more than it looks: the **exit code** is how other tools (CI pipelines,
schedulers, the phase deployer) know whether the check passed — it's the script's yes/no answer.

`python/learn/01–05` build up to this skeleton piece by piece — do those first if the scripts
feel dense.

---

## Running things — exact beginner steps (WSL2/Linux)

```bash
cd Automation/python
python3 -m venv .venv            # 1. private Python environment for this project
source .venv/bin/activate        # 2. turn it on (do this every new terminal)
pip install -r requirements.txt  # 3. install Netmiko, NAPALM, parsers into it
cp inventory.example.yaml inventory.yaml   # 4. then edit: put YOUR mgmt IPs in
python3 backup_configs.py        # 5. first run — read-only, zero risk
```

A **venv** is just a folder holding this project's libraries so they don't clash with your
system Python. Forgot to activate it? You'll see `ModuleNotFoundError: netmiko` — that's the
signature.

---

## Safety habits (start them now, they matter at work)

- **Read-only first.** `backup_configs.py` and `check_bgp.py` cannot change anything. Get
  comfortable there before any script that pushes config.
- **Real inventories never go to git.** `inventory.yaml` is gitignored; only the `.example`
  placeholder is public. At work this is the difference between fine and fired.
- **Diff before commit.** When we get to pushing config (NAPALM), the workflow is always:
  load → *look at the diff* → then commit. Scripts that change things without showing you
  what will change are how outages happen.
- **Exit codes are contracts.** A check script that returns 0 while something is broken is
  worse than no script.

---

## Mini-glossary

| Term | Meaning |
|------|---------|
| SSH | The remote-terminal protocol — scripts use the same one you do |
| Netmiko | Python library that runs CLI commands over SSH, per-platform quirks handled |
| Parsing | Turning human-formatted text into data code can check |
| TextFSM / ntc-templates | The parsing engine / free template library |
| NAPALM | Higher-level library: structured getters + diff/commit/rollback |
| Inventory | The file listing devices, IPs, credentials — single source of truth |
| Idempotent | Safe to run repeatedly; second run changes nothing |
| Merge vs replace | Add my lines vs make device match my file *exactly* |
| Candidate config | IOS-XR's staging area — nothing applies until `commit` |
| venv | Per-project Python library folder |
| Exit code | Script's machine-readable pass/fail (0 = success) |
| CI | Automation that runs your checks automatically on every change |

---

**Next:** [README](../README.md) for the layout, then `python/learn/` if the scripts feel
dense, then the [ROADMAP](../ROADMAP.md) for where this all goes. New to Claude Code itself
(not just Python)? [04-using-claude-code.md](04-using-claude-code.md) covers that separately.
