# Network Automation Lab — Python/Netmiko → NAPALM → Ansible (IOS-XR)

Learn network automation the same way as every other lab in this project: **in phases, with
verification and checkpoints** — using the EVE-NG diamond (R1–R4, IOS XRv9000) as the target.
Track 2 of the [Learning Roadmap](../LEARNING-ROADMAP.md).

> **Rule of this lab:** never automate a task you haven't done by hand. Automation amplifies
> understanding; it doesn't replace it.

> **Completely new to this? Read [docs/00-automation-concepts.md](docs/00-automation-concepts.md)
> first** — how scripts talk to routers (it's just SSH), why parsing is the key idea, Python vs
> NAPALM vs Ansible in plain language, and a glossary. Then
> **[docs/01-production-big-picture.md](docs/01-production-big-picture.md)** — the full road in
> one story, how a real production change works end-to-end, and the honest tool map.
>
> **First time using Claude Code itself?** Read
> **[docs/04-using-claude-code.md](docs/04-using-claude-code.md)** — what it is, how this repo's
> WSL → G: → GitHub sync actually works, and how to work with it well.

---

## Phase plan

| # | Phase | Needs routers? | Status |
|---|-------|----------------|--------|
| 0 | Environment: WSL2 + venv | No | ✅ done — venv verified, `netmiko 4.7.0` installed (2026-07-08) |
| 1 | Python ladder, rungs 1–4 (`learn/`) | **No** | 🟡 in progress — rung 1 (`01_devices.py`) run and understood; rungs 2–4 next |
| 2 | First SSH: rung 5 + `backup_configs.py` | Yes | ✅ ready |
| 3 | Read → parse → decide: `check_bgp.py` | Yes | ✅ ready |
| 4 | Same job, declarative: Ansible backup | Yes | ✅ ready |
| 5 | Phase deployer (build [DESIGN-phase-deploy.md](DESIGN-phase-deploy.md)) — [how it works](docs/03-how-it-all-connects.md) | Yes | 🟡 scripts + IGP Phase 1 built, untested |
| 6 | NAPALM push (build [DESIGN-napalm-push.md](DESIGN-napalm-push.md)) | Yes | 🟡 design done |
| 7+ | Validation, monitoring tie-in, AI agents → [ROADMAP.md](ROADMAP.md) | — | 🟡 planned |

Phases 0–1 need **nothing** — no EVE-NG, no venv, no libraries. Start tonight.

---

## Phase 0 — Environment

**Goal:** a Linux shell with a project-local Python environment.

Open a **WSL2 Ubuntu** terminal (not PowerShell — automation lives on Linux; see the
[Linux lab](../Labs/Linux-for-Network-Engineers/README.md) for why):

```bash
cd "/mnt/g/Other computers/My Computer/Claude/Projects/Network-Engineering/Automation/python"
python3 -m venv ~/venvs/netauto        # venv in Linux home (fast), code stays on G: (synced)
source ~/venvs/netauto/bin/activate    # do this in every new terminal — prompt shows (netauto)
pip install -r requirements.txt
```

**Verify:** `python3 -c "import netmiko; print(netmiko.__version__)"` prints a version.
**Can I explain it?** What is a venv and what breaks without one? Why does the prompt change?

## Phase 1 — The Python ladder (no routers needed)

**Goal:** five ideas, one per script, each reusing the last: loop → decision → function →
parsing → SSH. **Go to [`python/learn/`](python/learn/) and follow its README.** Type, run,
break, fix — don't read like a book.

**Verify:** you ran rungs 1–4 and answered each file's "Can I explain it?" questions.
**Checkpoint:** in `04_parse_output.py`, what exactly turns *text* into *data you can check*?
That one idea is the heart of everything that follows.

## Phase 2 — First contact: SSH to real routers

**Goal:** prove code can reach and read your lab. Prerequisite: EVE-NG mgmt network up, mgmt
IPs known.

```bash
cp inventory.example.yaml inventory.yaml    # then edit: YOUR mgmt IPs
python3 learn/05_ssh_one_router.py          # one router first
python3 backup_configs.py                   # then the whole lab
```

**Verify:** `backups/<today>/` holds one `.cfg` per device with real config inside.
**Can I explain it?** Read `backup_configs.py` top to bottom — you wrote every piece of its
shape in Phase 1. What does the exit code (0/1) tell the *next* tool in a pipeline?

## Phase 3 — Read state, make a decision

**Goal:** the automation pattern that matters: pull → parse → decide.

```bash
python3 check_bgp.py
```

Run it against the BGP-Advanced lab (it expects R1–R4 + ISP-A/B). Then **break something** —
shut a BGP neighbor — and run it again: exit code flips to 1 and names the peer.

**Verify:** healthy run prints all-Established; broken run identifies exactly what you broke.
**Can I explain it?** Why is `state_pfxrcd.isdigit()` a correct up/down test on IOS-XR? What
happens if the TextFSM template is missing, and how would you parse manually?

## Phase 4 — The same job, declaratively (Ansible)

**Goal:** feel the difference between *writing steps* (Python) and *declaring outcomes*.

```bash
cd ../ansible
ansible-galaxy collection install cisco.iosxr
cp inventory.example.ini inventory.ini      # then edit IPs
ansible-playbook playbooks/backup.yml
```

**Verify:** same backups as Phase 2, produced by ~30 lines of YAML instead of ~90 of Python.
**Can I explain it?** What did Ansible hide that the Python version showed? When is hiding it
good, and when is it dangerous?

## Phase 5+ — Building the real tools

From here you *build* instead of run: the *phase deployer* (wipe & rebuild any lab
automatically — [design](DESIGN-phase-deploy.md)), the *NAPALM push* with diff-before-commit
([design](DESIGN-napalm-push.md)), then validation gates, the fault-injection trainer, and the
AI-agent layer. The full route: **[ROADMAP.md](ROADMAP.md)**.

---

## Layout

```
Automation/
├── docs/                  # guides: 00 concepts, 01 big picture, 02 code tour, 03 how it connects,
│                           #        04 using Claude Code itself
├── python/
│   ├── learn/             # Phase 1: the five-rung ladder
│   ├── inventory.example.yaml   # copy → inventory.yaml (gitignored, real IPs stay local)
│   ├── backup_configs.py  # Phase 2
│   ├── check_bgp.py       # Phase 3
│   └── requirements.txt
├── ansible/               # Phase 4
├── DESIGN-phase-deploy.md # Phase 5 blueprint
├── DESIGN-napalm-push.md  # Phase 6 blueprint
└── ROADMAP.md             # the whole journey, through to AI agents
```

**Security note:** real inventories (`inventory.yaml` / `inventory.ini`) are gitignored — only
`.example` placeholders are public. Lab creds only; production credentials never live in files.

## Why both Python and Ansible?

- **Python (Netmiko/NAPALM):** maximum control, custom logic, parsing, anything ad hoc.
- **Ansible:** declarative desired-state, idempotent, "make all boxes match this." Less code,
  less flexibility.

Real shops use both. Learn the Python version first so Ansible's abstractions make sense.
