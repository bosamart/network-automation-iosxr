# The Big Picture — From These Scripts to Real Production Automation

Written for beginners (including future-me). [00-automation-concepts.md](00-automation-concepts.md)
explains the *ideas*; the [README](../README.md) gives the *phases*; this doc answers the two
questions everyone asks next: **where does this road actually go**, and **how does automation
really work inside a production network?**

---

## Part 1 — The full road, as one story

Every network automation journey — this repo's, and every real team's — climbs the same five
steps. Notice the order: you earn each step with the one before it.

```
STEP 1: READ          "What is the state of my network?"
   scripts that log in and LOOK: backups, BGP checks, interface reports
   Risk: zero. You can't break anything by reading.
        │
STEP 2: PARSE         "Turn what I read into data code can judge"
   text → dictionaries → pass/fail decisions, exit codes
   Still zero risk. This is where most of the skill lives.
        │
STEP 3: WRITE         "Change the network with code"
   push config — ALWAYS: generate → show me the DIFF → human approves → commit
   Risk arrives here. So do the safety rails (candidate config, rollback).
        │
STEP 4: VERIFY        "Prove the change did what I intended"
   pre-change snapshot vs post-change snapshot; tests that gate the change
   This step separates engineers from people who paste fast.
        │
STEP 5: TRUST         "Let the system act with less of me"
   scheduled jobs, drift detection, alert-driven runbooks, AI agents
   Only safe because Steps 1–4 exist underneath.
```

Map to this repo: Phases 0–2 = READ. Phase 3 = PARSE. Phases 5–6 (the design docs) = WRITE.
ROADMAP Stage 5 (pytest) = VERIFY. ROADMAP Stages 6–7 (monitoring, agents) = TRUST.

**The mistake beginners make** is jumping to Step 3 (pushing config) or Step 5 (agents/AI)
first, because they look impressive. A script that pushes config without diffs and verification
isn't automation — it's an outage with a scheduler.

---

## Part 2 — How a real production change actually works

Here is a config change at a serious carrier/ISP, end to end. Compare each step to doing it
by hand — the *stages* are identical; automation changes *who does the boring parts*.

**1. The change is designed by a human.** An engineer decides *what* should change ("add new
BGP peer, apply standard customer policy"). No tool does this part. Your routing knowledge
stays the scarce skill.

**2. The config is generated, not typed.** The intent ("customer X, 100 Mbps, AS 65010") goes
into a **template** — same idea as your 8 years of copy-paste templates, except a script fills
the blanks, so there's no typo in the fortieth line. (Jinja2 is the template language;
NetBox-style inventories are where the facts live — you'll meet both later.)

**3. Pre-checks run automatically.** Scripts snapshot current state: BGP sessions, route
counts, interface status. This is *literally your `check_bgp.py`* — same code shape, bigger
fleet. The snapshot is the "before" photo.

**4. The diff is reviewed by a human.** The tool (NAPALM / Ansible check-mode) shows exactly
what lines will change on which devices. A senior engineer reads the diff like you'd read
`show commit changes diff`. **No serious shop lets code commit unseen changes.**

**5. Push happens in a change window — by the tool.** The same tested code that pushed to 1
device pushes to 50, identically. IOS-XR's candidate/commit means each device either takes the
whole change or rolls back — no half-configured boxes.

**6. Post-checks decide success.** The "after" photo is compared to the "before" photo:
did any BGP session that was up go down? Route counts sane? If checks fail → **automatic
rollback**, then a human investigates. The change ticket closes itself with evidence attached.

**7. Everything is in git.** The template, the inventory, the check definitions, who changed
what and when. When something breaks in 6 months, `git log` answers "what changed?" — the
question that starts every incident call.

Meanwhile, running continuously in the background of every production network:

- **Nightly config backups** (your `backup_configs.py`, on a scheduler) — the thing that saves
  the 2am engineer when a device dies and must be rebuilt.
- **Drift detection** — compare every device's live config to the git "intended" copy; alert
  on differences. Catches the console cowboy who "just fixed something quickly."
- **State monitoring** — the checks feeding dashboards/alerts (see the
  [Monitoring lab](../../Labs/Monitoring-Telemetry/README.md); at carriers this is
  Grafana/Prometheus + legacy Cacti/NfSen).

---

## Part 3 — Who actually uses what (the real-world tool map)

| You'll hear about | What it is | When you need it |
|---|---|---|
| **Netmiko** | Python SSH library — you write the steps | Now (this repo, Phases 1–3) |
| **NAPALM** | Python library with diff/commit/rollback + structured getters | Phase 6 |
| **Ansible** | You declare desired state in YAML; it does the steps | Phase 4 |
| **TextFSM / ntc-templates** | Turns `show` text into data | Phase 3 (inside Netmiko) |
| **Jinja2** | Config templating ("mail-merge for configs") | With the phase deployer |
| **Git** | History + review for all of the above | Already using it |
| **pytest** | Checks written as pass/fail tests that gate changes | ROADMAP Stage 5 |
| **Nornir** | Like Ansible but pure Python (faster, more control) | Someday, optional |
| **NetBox** | Database of record: devices, IPs, circuits ("source of truth") | When inventory outgrows YAML |
| **AWX / Tower** | Web UI + scheduler + permissions around Ansible | Team-scale, not lab-scale |
| **gNMI / telemetry** | Streaming state instead of polling | Monitoring lab |

**You need the first six.** The rest are variations and scale-ups of ideas you'll already
have — listed here so job ads and blog posts stop looking like alphabet soup. Do not install
them now. Tool-collecting is the enemy of learning.

How the real division of labor looks at a carrier: the **NOC** runs the read-only checks and
dashboards all day; **operations engineers** run pre-approved playbooks in change windows;
**senior/design engineers** write the templates, checks, and playbooks everyone else runs.
Climbing that ladder is exactly this repo's phase order — which is not a coincidence.

---

## Part 4 — Honest answers to beginner doubts

**"Will automation replace network engineers?"** It replaces *typing*, not *judgment*. Every
step above had a human deciding, reviewing a diff, or investigating a failed check. What it
does kill is the career value of being a fast accurate typist — which is why this repo exists.

**"I can already do all this by hand faster."** For one router, always. For fifty, never. And
by-hand leaves no snapshot, no diff, no history, no proof. Production values the *evidence
trail* as much as the speed.

**"How long until this is useful at work?"** Step 1 is useful in week one — a read-only
check script is welcome in any NOC on day one, because it can't break anything and saves
everyone time. That's why this repo starts there.

**"What should I do right now?"** Close this file. Open
[`python/learn/01_devices.py`](../python/learn/01_devices.py). Run it. Ten lines. Everything
above is built out of what starts there.

---

*Part of the [Network-Engineering labs](https://github.com/bosamart) — built on an EVE-NG
IOS XRv9000 diamond topology, by a carrier network engineer learning in public. Corrections
and questions welcome via issues.*
