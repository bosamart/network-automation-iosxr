# Automation Roadmap — from scripts to AI-powered network engineer

The full path for Track 2 of the [Learning Roadmap](../LEARNING-ROADMAP.md), expanded into
concrete stages against what already exists in this folder. Endpoint matches the decided goal:
**AI-powered network engineer** — AI agents driving network tooling you built and understand.

> **The rule stays:** never automate a task you haven't done by hand. Each stage automates
> something a lab already taught you.

---

## Where you are (July 2026)

| Done | Evidence |
|------|----------|
| Python fundamentals for networking | `python/learn/01–05` (devices → parsing → SSH) |
| Read state, fleet-wide | `backup_configs.py`, `check_bgp.py` |
| First declarative version | `ansible/playbooks/backup.yml` |
| Designs written, not built | `DESIGN-phase-deploy.md`, `DESIGN-napalm-push.md` |

You're at step 2–3 of Track 2's six steps. The gap between here and the end is: **structured
parsing → safe pushes → desired state → proof → agents on top.**

---

## Stage 1 — Structured parsing (TextFSM / NTC-templates)

*You have text; you need data.*

- Rework `check_bgp.py` to parse via **ntc-templates** instead of substring matching.
- Add `check_isis.py` and `check_interfaces.py` on the same pattern — one `connect()` helper,
  one parser, one "expected vs actual" report.
- **Checkpoint:** explain what TextFSM does that a regex one-liner doesn't, and when a getter
  (NAPALM) beats both.
- **Work tie-in:** the same pattern reads real `show` output pasted from work — parsing is
  the first skill that pays off on day shifts.

## Stage 2 — Netmiko phase deployer (build DESIGN-phase-deploy.md)

*From reading state to changing it — with the training wheels visible.*

- Settle the one unknown: **mgmt SSH reachability in EVE-NG.**
- Split IGP-Deep-Dive configs per phase; build `deploy_phase.py` + `verify_phase.py`.
- Prove the loop: deploy phase → verify → stop on first failure. Then reuse it to **test the
  IGP and BGP labs** (this stage and the untested labs solve each other).
- **Checkpoint:** what does XR's candidate/commit give you that IOS-classic paste doesn't?

## Stage 3 — NAPALM push (build DESIGN-napalm-push.md)

*Diff before commit; rollback for free; empty diff = compliance.*

- Getters → merge push → replace push → pre/post snapshots (order per the design doc).
- Swap into the phase loop behind `--runner napalm`.
- **Checkpoint:** merge vs replace; why an empty replace-diff proves the device matches intent.

## Stage 4 — Ansible desired state

*Same outcomes, declarative — learn when less code wins.*

- Port the phase deploy to `cisco.iosxr` playbooks: one play per phase, inventory-driven.
- Add a **config-drift check**: nightly play that diffs live config against the repo and
  reports, changes nothing.
- **Checkpoint:** idempotency — why running the play twice must change nothing the second time.

## Stage 5 — Validation as a gate (pytest / pyATS)

*The step that separates an engineer from a paster.*

- Wrap pre/post checks in **pytest**: a change "passes" only if BGP sessions, ISIS adjacencies,
  and route counts survive it. Fail → auto-rollback (NAPALM already gives you the lever).
- Structure as `test_underlay.py`, `test_bgp.py` — runnable standalone as a network health check.
- **Checkpoint:** what did I expect, did I get it, and what happens when I didn't?

## Stage 5.5 — Fault-injection trainer (`break_it.py`)

*The roadmap only ever builds; Level 3 is root-cause troubleshooting. This stage breaks things
on purpose.*

- The Stage-2 deployer's evil twin: picks a fault from a library — wrong IS-IS metric, missing
  eBGP route-policy, MTU mismatch, filtered loopback, wrong RT — pushes it to a **random device**,
  and tells you only the *symptom* ("customers behind R4 report loss").
- You troubleshoot on the console. The tool verifies the fix (reuses Stage-5 checks), logs your
  time and diagnostic path. The fault library grows with every real incident from work.
- **Checkpoint:** for each fault class, name the *fastest* show command that discriminates it
  from its look-alikes.
- **Later payoff:** this becomes the eval harness for the Stage-7 agent — run the agent against
  the same fault library and score it against yourself.

## Stage 6 — Monitoring bridge (joins Track 3)

*Scripts that run once become metrics that run always.*

- Export what `check_*.py` collects to **Prometheus** (textfile exporter or a tiny HTTP
  exporter) → **Grafana** dashboard: peer state, interface errors, route counts.
- Directly transferable: Grafana is a common carrier/NOC monitoring stack — build the lab version
  of the dashboards you watch at work.
- This graduates into its own lab under `Labs/` (SNMP → gNMI telemetry) when ready.

## Stage 7 — AI agent layer (the destination)

*An agent is only as good as the tools it calls — and by now you built the tools.*

- Wrap the scripts as **tools an agent can call**: start by exposing `check_bgp` / snapshots /
  diff-only pushes via an **MCP server** (or plain function-calling), so Claude can investigate
  the lab: "why is R4's loopback missing on R1?" → agent runs getters, reasons, reports.
- Hard rule from the start: **agent proposes, human commits.** Read-only tools freely;
  config-touching tools produce a diff for approval, never auto-commit.
- Then: an incident-triage agent fed by the Stage 6 alerts — alert fires → agent gathers state,
  drafts the runbook response.
- **Checkpoint:** why the agent's value depends on Stages 1–5 (deterministic tools, validated
  changes) and what you'd never let it do unattended.

---

## Portfolio checkpoints (the "passport")

Publish as you go — regional/remote roles hire on visible work:

- Stage 2–3 → repo: *phase-based IOS-XR lab deployer* (Netmiko + NAPALM runners).
- Stage 5 → add the pytest suite; a lab that **tests itself** is a strong differentiator.
- Stage 5.5 → repo: *network troubleshooting trainer* (fault injector + scoring) — almost no
  network engineer has one of these public.
- Stage 6 → dashboard screenshots in the README.
- Stage 7 → *network-ops MCP server / agent demo* — the piece that matches the goal identity
  and very few network engineers can show.

## Cadence

Stages 1–3 are sequential (each needs the previous). Stage 4 can interleave. Rhythm: after every
1–2 routing-lab phases, extend one automation stage against it. Don't start Stage 7 until Stage 5
exists — an agent without validation is a faster way to break things.
