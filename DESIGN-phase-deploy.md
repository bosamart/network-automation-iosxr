# Design — Phase-by-Phase Lab Deployer

A blueprint for automating the labs the same way you build them by hand: push one **phase** to every
device, `commit`, verify, then move to the next phase. First target: **IGP-Deep-Dive**. The design is
tool-swappable — the inventory, split configs, and verify files stay identical whether the runner is
Netmiko, NAPALM, or Ansible.

Status: **design only — not built yet.**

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
├── inventory/
│   └── igp.yaml              # devices, mgmt IPs, creds
├── configs/
│   └── IGP/
│       ├── R1/  phase1.txt phase2.txt phase3.txt phase4.txt phase5.txt
│       ├── R2/  …
│       ├── R3/  …
│       └── R4/  …            # R4 has no phase4 (leaking is R2/R3 only) — that's expected
├── verify/
│   └── IGP/  phase1.yaml phase2.yaml …   # per-phase show commands + expected substrings
├── deploy_phase.py          # the runner
└── verify_phase.py          # the checker (sibling of check_bgp.py)
```

---

## Per-phase config artifacts — two options

**Option A — pre-split (recommended for a learning repo).** Split each cumulative `configs/R1.txt`
into `Automation/configs/IGP/R1/phaseN.txt`. Readable, diffable, and for IGP the deltas are exactly
the README ► Configure blocks (copy-paste from work already done).

**Option B — parse at runtime.** Keep the cumulative `configs/*.txt` as the single source of truth and
slice on the `! Phase N:` markers when deploying. Less to keep in sync, but the phase blocks are only
as clean as the marker discipline in the files.

Start with A; move to B later if keeping two copies in sync becomes annoying.

---

## Inventory (`inventory/igp.yaml`)

The one environment-specific file.

```yaml
defaults:
  device_type: cisco_xr      # Netmiko driver
  username: admin
  password: admin
devices:
  R1: { host: 172.16.1.11 }  # EVE-NG mgmt IP (or console via terminal server)
  R2: { host: 172.16.1.12 }
  R3: { host: 172.16.1.13 }
  R4: { host: 172.16.1.14 }
```

---

## Deploy runner (`deploy_phase.py --lab IGP --phase 2`)

Netmiko flow:

1. Load inventory; for each device that has a `phaseN.txt`, open an SSH session.
2. `send_config_set(lines)` — with `device_type="cisco_xr"`, Netmiko enters config mode, pushes the
   block, and **issues `commit` automatically**. (The "paste ritual", done for you.)
3. On failure, `rollback configuration last 1` so a bad phase never leaves a half-state.
4. Print a per-device ✓/✗ summary.

---

## Verify step (`verify_phase.py --lab IGP --phase 2`)

Reads `verify/IGP/phase2.yaml` — the programmatic version of each phase's "What to look for":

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

Rebuilding many times is a feature, not laziness — each rebuild is a rep. Two implementations:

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
  python deploy_phase.py --lab IGP --phase $p && \
  python verify_phase.py --lab IGP --phase $p || break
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

- Confirm reachability (decision #1).
- Split IGP configs into `Automation/configs/IGP/<device>/phaseN.txt`.
- Build `deploy_phase.py` + `verify_phase.py` (Netmiko), reusing `check_bgp.py`'s connect helper.
- Prove the loop on IGP, then generalise to BGP-Advanced and the rest.
