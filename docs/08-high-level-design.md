# High-Level Design — Phase-Based Lab Deployer

**System:** the phase deploy/verify/wipe tooling (`deploy_phase.py`, `verify_phase.py`,
`wipe_lab.py`) and the config/verify data structure that drives it.
**Scope of this document:** what the system is, why it's shaped this way, and how its pieces fit
together — for reading, not implementing. For per-function detail, see
[09-low-level-design.md](09-low-level-design.md). For a guided narrative walkthrough of the same
system, see [03-how-it-all-connects.md](03-how-it-all-connects.md) — this doc is the formal
reference version of the same information.

---

## 1. Purpose

Push a lab's phased configuration to real routers, and prove it worked — the same "paste a
phase, commit, verify" ritual a human does by hand in every lab's README, done by a script
instead. Built first against IGP-Deep-Dive (5 phases), then BGP-Advanced (6 phases), with no
lab-specific code — only lab-specific *data*.

## 2. Scope

**In scope:** deploying and verifying phase-based lab configuration over SSH (Netmiko), and
resetting a lab to a clean base state (`commit replace`).

**Out of scope (see [ROADMAP.md](../ROADMAP.md)):** diff-before-commit / rollback (NAPALM,
Stage 3 — designed, not built), declarative/Ansible equivalent (Stage 4, not built), automated
validation gates beyond substring checks (pytest, Stage 5), fault injection (Stage 5.5),
monitoring export (Stage 6), AI-agent tool-calling layer (Stage 7). Also out of scope: any phase
that *replaces* rather than *adds to* prior state (IGP-Deep-Dive's Phase 6 OSPF build) — the
system's data model assumes phases are cumulative deltas.

## 3. Design principles

These four rules, in priority order, explain almost every decision in the system:

1. **Logic lives in scripts, knowledge lives in data files.** Neither script contains a single
   router command. This is the one rule that makes the system reusable — the exact same two
   scripts run IGP-Deep-Dive, BGP-Advanced, and any future lab, because "what to push" and "what
   counts as success" are data (`configs/`, `verify/`), not code.
2. **Never automate what you haven't done by hand.** Every phase file is transcribed from a lab
   README that a human is expected to have already built manually at least once. The system
   doesn't design labs; it replays ones that already exist and are already understood.
3. **A push and a proof are different claims.** Deploying config and verifying its effect are
   always two separate steps (`deploy_phase.py` then `verify_phase.py`), never one — because
   "the paste succeeded" and "the network does what was intended" can disagree, and conflating
   them hides *which* one failed.
4. **Fail stop, fail small.** One bad device never blocks the rest of a phase (deploy/verify loop
   over devices independently); one bad phase always blocks the next one (the `&&`/`break` chain
   between phases). The blast radius of a failure is always the smallest unit it could be.

## 4. System context

```
                    Labs/<LAB>/README.md            (human-authored, source of truth)
                            │
                 (► Configure blocks transcribed,
                  banners/inline comments stripped,
                  commit lines removed, EXEC-only
                  lines split into .postexec.txt)
                            ▼
     ┌──────────────────────────────────────────────────────────┐
     │  Automation/configs/<LAB>/<DEVICE>/phase<N>.txt            │  WHAT to push
     │  Automation/configs/<LAB>/<DEVICE>/phase<N>.postexec.txt    │  (config)  (optional EXEC)
     │  Automation/verify/<LAB>/phase<N>.yaml                      │  WHAT success looks like
     │  Automation/configs/<LAB>/base/<DEVICE>.txt  (gitignored)   │  WHAT "clean slate" looks like
     │  Automation/python/inventory.yaml            (gitignored)   │  WHO the devices are
     └──────────────────────────────────────────────────────────┘
                            │
              ┌─────────────┼──────────────┐
              ▼              ▼              ▼
     deploy_phase.py   verify_phase.py   wipe_lab.py
              │              │              │
              └──────────────┴──────────────┘
                            │  Netmiko / SSH
                            ▼
                    Real IOS-XR routers
                    (EVE-NG lab, R1–R4 + ISP-A/ISP-B)
```

## 5. Components

| Component | Responsibility | Does NOT do |
|---|---|---|
| `deploy_phase.py` | Push one phase's config delta to every device that has one; commit; run optional post-commit EXEC commands | Decide if the result is correct — that's verify's job |
| `verify_phase.py` | SSH in, run each phase's `show` checks, assert expected/absent substrings | Change any config |
| `wipe_lab.py` | Reset a device to a minimal base config via `commit replace`, atomically | Decide *what* the base config should contain — that's the operator's job, per device |
| `configs/<LAB>/` | Data: what each device's phase delta is | Contain any logic |
| `verify/<LAB>/` | Data: what "this phase worked" means, per device | Contain any logic |
| `inventory.yaml` | Data: device names, mgmt IPs, credentials | Ever get committed to git |

## 6. Key design decisions and their trade-offs

| Decision | Why | Trade-off accepted |
|---|---|---|
| Netmiko (raw SSH/CLI), not NAPALM, for this iteration | Learn the underlying paste-and-commit mechanics with nothing hidden, before adding an abstraction on top | No diff-before-commit, no one-call rollback — you're trusting the config is right before you push it |
| Deploy and verify are separate scripts, not one | A push succeeding and a result being correct are different claims (Principle 3) | Two commands to run per phase instead of one — mitigated by chaining with `&&` |
| Device order follows `inventory.yaml`, not a per-phase paste order | Keeps the deployer generic — it has no concept of "this phase's devices must go in this specific order" | BGP-Advanced Phase 3 has a documented (harmless) ordering caveat — final state is unaffected, but a mid-deploy `show bgp` may look transiently odd |
| `commit replace` for wipe, requiring a hand-built `base/<device>.txt` per environment | The only way to guarantee "clean slate" — merge-based resets leave stale config behind | The tool can't ship working base configs (every EVE-NG mgmt setup differs) — the operator must build them once per environment, which is also why they're gitignored |
| `.postexec.txt` as an *optional* sibling file, not a new argument or config format | Additive — a lab that doesn't need EXEC follow-up (IGP-Deep-Dive) is completely unaffected | Two file-existence checks per device per deploy instead of one — negligible cost |

## 7. What "done" looks like

A phase is done when `deploy_phase.py --lab X --phase N` exits 0 **and** `verify_phase.py --lab X
--phase N` exits 0, in that order. A lab is done when every phase in sequence passes that gate
without a manual fix along the way — see `docs/05`/`docs/06` for the exact commands.

## 8. Known limitations (as of this design)

- Verify checks are substring assertions written by reading the lab README, not run against a
  real router yet — first live run may need wording tweaks (documented per-file where relevant).
- No automatic rollback on deploy failure beyond discarding an uncommitted candidate — a failed
  commit doesn't undo a *previous* successful phase.
- No concurrency — devices within a phase are deployed one at a time, sequentially.
