# Network Automation Lab — Python/Netmiko → NAPALM → Ansible (IOS-XR)

**What this is, in one sentence:** small Python and Ansible scripts that log into the same lab
routers you already configure by hand, read their state, and (later) change it — so you learn
*network automation* the same hands-on way you learned routing: build it, run it, break it, fix
it. Track 2 of the [Learning Roadmap](../LEARNING-ROADMAP.md).

> **The one rule that matters:** never automate a task you haven't done by hand first. If you've
> never typed `show bgp summary` and read the result yourself, a script that does it for you
> will teach you nothing — and you won't know when it's lying to you.

## New here? Start in this order

1. **[docs/00-automation-concepts.md](docs/00-automation-concepts.md)** — zero assumed
   background. What a script actually does when it "talks to a router" (it's just SSH), why
   *parsing* is the one idea everything else builds on, and a glossary for every term you'll hit.
2. **[docs/04-using-claude-code.md](docs/04-using-claude-code.md)** — first time using Claude
   Code itself (not just Python)? This explains what it is, how it can run your scripts for you,
   and how this project's WSL → Google Drive → GitHub setup fits together.
3. **[docs/01-production-big-picture.md](docs/01-production-big-picture.md)** — once the basics
   click, this is the "why does any of this matter" story: how a real ISP pushes a change safely,
   end to end.
4. Then come back here and start at **Phase 0** below. Everything is ordered so each phase only
   needs what the phase before it taught you — nothing is assumed you haven't already built.

---

## Phase plan

| # | Phase | Needs routers? | Status |
|---|-------|----------------|--------|
| 0 | Environment: WSL2 + venv | No | ✅ ready below |
| 1 | Python ladder, rungs 1–4 (`learn/`) | **No** | ✅ ready |
| 2 | First SSH: rung 5 + `backup_configs.py` | Yes | ✅ ready |
| 3 | Read → parse → decide: `check_bgp.py` | Yes | ✅ ready |
| 4 | Same job, declarative: Ansible backup | Yes | ✅ ready |
| 5 | Phase deployer — a script that pastes a whole lab phase for you (build [DESIGN-phase-deploy.md](DESIGN-phase-deploy.md)) — [how it works](docs/03-how-it-all-connects.md), test guides: [IGP-Deep-Dive](docs/05-testing-igp-deploy.md), [BGP-Advanced](docs/06-testing-bgp-advanced.md) | Yes | 🟡 IGP-Deep-Dive (5 phases) and BGP-Advanced (6 phases) both built, untested against real routers |
| 6 | NAPALM push — same idea, but shows you the diff *before* it commits anything (build [DESIGN-napalm-push.md](DESIGN-napalm-push.md)) | Yes | 🟡 design done |
| 7+ | Validation, monitoring tie-in, AI agents → [ROADMAP.md](ROADMAP.md) | — | 🟡 planned |

Phases 0–1 need **nothing** — no EVE-NG, no venv, no libraries. Start tonight.
Don't worry about phases 5–7 yet — they'll make much more sense once 0–4 are behind you.

---

## Phase 0 — Environment

**Goal:** a Linux shell with a project-local Python environment.

Open a **WSL2 Ubuntu** terminal (not PowerShell — automation lives on Linux; see the
[Linux lab](../Labs/Linux-for-Network-Engineers/README.md) for why):

```bash
git clone https://github.com/bosamart/network-automation-iosxr.git
cd network-automation-iosxr/python
python3 -m venv .venv                  # a private Python environment, local to this folder
source .venv/bin/activate              # do this in every new terminal — prompt shows (.venv)
pip install -r requirements.txt
```

> **Tip if you're on WSL with the project synced from a cloud drive (Google Drive, OneDrive,
> etc.):** put the venv in your Linux home directory instead of the synced folder — it's faster
> and avoids the sync client fighting with Python's file locks: `python3 -m venv ~/venvs/netauto`,
> then `source ~/venvs/netauto/bin/activate`. Code still lives in the synced folder either way.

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
│                           #        04 using Claude Code itself, 05/06 testing IGP-Deep-Dive/BGP-Advanced,
│                           #        07 how to read any code, 08/09 HLD/LLD of the deployer system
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
- **Ansible:** declarative desired-state — "make all boxes match this" — and **idempotent**
  (running it twice changes nothing the second time, because the boxes already match). Less
  code, less flexibility.

Real shops use both. Learn the Python version first so Ansible's abstractions make sense.
