# Design — Phase-by-Phase Lab Deployer

A blueprint for automating the labs the same way you build them by hand: push one **phase** to every
device, `commit`, verify, then move to the next phase. First target: **IGP-Deep-Dive**. The design is
tool-swappable — the inventory, split configs, and verify files stay identical whether the runner is
Netmiko, NAPALM, or Ansible.

Status: **built** — `deploy_phase.py` + `verify_phase.py` exist under `python/`, with all
IGP-Deep-Dive (5 phases) and BGP-Advanced (6 phases) configs/checks in place. Not yet run against
real routers (waiting on EVE-NG mgmt reachability) — see
[docs/05-testing-igp-deploy.md](docs/05-testing-igp-deploy.md) and
[docs/06-testing-bgp-advanced.md](docs/06-testing-bgp-advanced.md) for the test plans. The layout
below reflects what was actually built, not the original sketch. `deploy_phase.py` also gained an
optional `phase<N>.postexec.txt` per device (EXEC-mode commands run right after commit, e.g.
`clear bgp ... soft in`) — BGP-Advanced Phases 4–6 need it; IGP-Deep-Dive doesn't use it.

---

## Why this works with our labs

The labs are already phase-structured data:

- `configs/*.txt` are cumulative final state, tagged with `! Phase N:` markers.
- Each README has a per-phase ► Configure block = the exact delta that phase adds.
- IOS-XR's candidate/commit model maps 1:1 to "push a phase atomically, roll back on failure."

Automation just turns that structure into something a script can push.

---

## Directory layout (under `Automation/`)

```
Automation/
├── python/
│   ├── inventory.yaml            # devices, mgmt IPs, creds (gitignored; copy from .example)
│   ├── deploy_phase.py           # the runner
│   └── verify_phase.py           # the checker (sibling of check_bgp.py)
├── configs/
│   └── IGP-Deep-Dive/            # folder name matches Labs/IGP-Deep-Dive exactly
│       ├── R1/  phase1.txt phase2.txt phase3.txt phase4.txt phase5.txt
│       ├── R2/  …
│       ├── R3/  …
│       └── R4/  …                # R4 has no phase4 (leaking is R2/R3 only) — that's expected
└── verify/
    └── IGP-Deep-Dive/  phase1.yaml phase2.yaml …   # per-phase show commands + expected substrings
```

(The original sketch put `inventory/`, `deploy_phase.py`, `verify_phase.py` directly under
`Automation/` and called the lab "IGP" — the actual build nests the scripts under `python/`
alongside `backup_configs.py`/`check_bgp.py`, and uses `IGP-Deep-Dive` everywhere to match the
`Labs/` folder name exactly, per this repo's naming rule.)

---

## Per-phase config artifacts — two options

**Option A — pre-split (recommended for a learning repo).** Split each cumulative `configs/R1.txt`
into `Automation/configs/IGP-Deep-Dive/R1/phaseN.txt`. Readable, diffable, and for IGP-Deep-Dive the deltas are exactly
the README ► Configure blocks (copy-paste from work already done).

**Option B — parse at runtime.** Keep the cumulative `configs/*.txt` as the single source of truth and
slice on the `! Phase N:` markers when deploying. Less to keep in sync, but the phase blocks are only
as clean as the marker discipline in the files.

Start with A; move to B later if keeping two copies in sync becomes annoying.

---

## Inventory (`python/inventory.yaml`)

The one environment-specific file — shared with `backup_configs.py`/`check_bgp.py`, not a
separate file per lab. Copy from `inventory.example.yaml`, fill in real mgmt IPs.

```yaml
defaults:
  device_type: cisco_xr      # Netmiko driver
  username: admin
  password: admin
devices:
  - name: R1
    host: 172.16.1.11        # EVE-NG mgmt IP (or console via terminal server)
  - name: R2
    host: 172.16.1.12
  - name: R3
    host: 172.16.1.13
  - name: R4
    host: 172.16.1.14
```

---

## Deploy runner (`deploy_phase.py --lab IGP-Deep-Dive --phase 2`)

Netmiko flow (as built):

1. Load inventory; for each device that has a `phaseN.txt`, open an SSH session.
2. `send_config_set(lines, exit_config_mode=False)` pushes the block and stays in config mode —
   nothing applies yet, this is still the candidate.
3. The script then calls `conn.commit()` itself, explicitly — this is deliberate, not automatic,
   so the script (and you, reading it) always knows exactly when the candidate became real.
4. On failure, best-effort `clear configuration sessions` discards the leftover candidate so no
   half-staged config haunts the router (not a `rollback` of an already-committed change — the
   commit never happened).
5. Print a per-device ✓/✗ summary.

---

## Verify step (`verify_phase.py --lab IGP-Deep-Dive --phase 2`)

Reads `verify/IGP-Deep-Dive/phase2.yaml` — the programmatic version of each phase's "What to look for":

```yaml
R1:
  - cmd: show isis neighbors
    expect: ["Up"]
  - cmd: show route 4.4.4.4
    expect_absent: ["4.4.4.4/32"]   # Phase 3: R1 should have only a default, not the /32 yet
R2:
  - cmd: show isis neighbors
    expect: ["Up"]
```

SSH in, run each `show`, assert the substrings. Shares a small `connect()` helper with the existing
`check_bgp.py`.

---

## Wipe / reset (`wipe_lab.py`)

Status: **built** (Netmiko version). Rebuilding many times is a feature, not laziness — each
rebuild is a rep. Two implementations:

- **Netmiko version:** push a `base/<device>.txt` (hostname + mgmt IP + ssh only) with
  `commit replace` — XR replaces the entire running config with the candidate in one commit.
  One command, clean slate, no reboot.
- **NAPALM version (better):** `load_replace_candidate(filename=base)` + commit — same result,
  with a diff preview of everything being deleted.

Keep mgmt reachability in the base config or the wipe locks you out — the script must refuse to
run if `base/<device>.txt` lacks the mgmt interface + ssh lines.

Typical loop: `wipe → deploy phases 1..N → verify each → wipe again tomorrow and re-do from
memory`. The third rebuild is where it sticks.

## Running a whole lab

```
for p in 1 2 3 4 5; do
  python deploy_phase.py --lab IGP-Deep-Dive --phase $p && \
  python verify_phase.py --lab IGP-Deep-Dive --phase $p || break
done
```

Builds phase by phase and **stops at the first failed verify** — so you land exactly where a problem
is. That stop-on-failure behaviour is the whole pedagogical point.

---

## Decisions to make before building

1. **Reachability** — do the EVE-NG XR nodes have mgmt IPs (SSH), or will you drive them via EVE-NG
   telnet console ports? Netmiko supports both (`device_type="terminal_server"` for console); mgmt SSH
   is much cleaner. **This is the main unknown.**
2. **Split vs parse** — pre-split `phaseN.txt` files (readable) or parse `! Phase N:` markers live
   (single source).
3. **Idempotency** — Netmiko `send_config_set` does a merge + commit. If you later want "make the
   device *exactly* match this phase," that's the NAPALM `load_replace_candidate` upgrade.

---

## Tool ladder (matches the roadmap: Python/Netmiko/NAPALM → Ansible)

| Tool | What it gives | When |
|------|---------------|------|
| **Netmiko** | Plain SSH; you see every CLI line + commit | Start here — learn the why |
| **NAPALM** | XR candidate/commit/rollback abstraction; config diff + safe rollback for free | Second step |
| **Ansible** (`cisco.iosxr`) | Declarative, one play per phase, inventory-driven | When repeatability > understanding |

The inventory, split configs, and verify YAMLs are identical across all three — only the runner
changes.

---

## Next steps when ready

- **Confirm reachability (decision #1) — the one thing still open.** Everything else in this
  design is already built for IGP-Deep-Dive Phase 1.
- Run `deploy_phase.py --lab IGP-Deep-Dive --phase 1` against the real EVE-NG lab, then
  `verify_phase.py` the same phase — this is the first real end-to-end test of the whole design.
- Once IGP-Deep-Dive works, split phase configs for BGP-Advanced (and later labs) the same way —
  the scripts need zero changes, only new files under `configs/<LAB>/` and `verify/<LAB>/`.
