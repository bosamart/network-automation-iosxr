# Design — NAPALM Config Push (generate → diff → commit → validate)

Sequel to [DESIGN-phase-deploy.md](DESIGN-phase-deploy.md). That design pushes phases with Netmiko
(you see every CLI line). This one upgrades the runner to **NAPALM**, which adds the three things
Netmiko can't give you: a **diff before you commit**, a **guaranteed rollback**, and **structured
state** for pre/post validation. Same inventory, same split configs, same verify YAMLs — only the
runner changes.

Status: **design only — not built yet.** Prerequisite: the Netmiko deployer works against at least
one lab (proves reachability + inventory).

---

## Why NAPALM after Netmiko (the "why")

Netmiko `send_config_set` is *merge and hope*: it pastes lines and commits. You never see what
actually changed, and "undo" is your problem. NAPALM's IOS-XR driver rides the platform's native
candidate/commit model:

| Netmiko | NAPALM |
|---------|--------|
| paste lines → auto-commit | `load_merge_candidate` / `load_replace_candidate` |
| no preview | `compare_config()` — the diff, before anything is applied |
| manual `rollback configuration last 1` | `discard_config()` / `rollback()` built in |
| parse raw `show` text yourself | getters return dicts: `get_bgp_neighbors()`, `get_interfaces()`, `get_isis_neighbors` (via CLI fallback) |

**Merge vs replace** is the key concept: merge adds your lines to what's there (like pasting);
replace makes the device match your file *exactly* — anything not in the file is removed. Replace
is what "configs are cumulative final state" was designed for: `configs/R1.txt` *is* the desired
state.

---

## Additions to the layout

```
Automation/
├── python/
│   ├── napalm_push.py         # NEW: load → diff → confirm → commit
│   ├── validate.py            # NEW: pre/post state snapshot + compare
│   └── snapshots/             # NEW: JSON state captures (gitignored)
└── (inventory, configs/, verify/ — unchanged from DESIGN-phase-deploy.md)
```

`inventory.yaml` gains one field per device: `optional_args: {port: 22}` and driver name `iosxr`
(NAPALM name, vs Netmiko's `cisco_xr`).

---

## The push flow (`napalm_push.py --device R1 --config configs/IGP/R1/phase2.txt`)

1. `open()` the device (NAPALM `iosxr` driver, XML agent over SSH — needs `xml agent tty` on XR).
2. `load_merge_candidate(filename=...)` — or `--replace` for `load_replace_candidate`.
3. `compare_config()` → **print the diff and stop for confirmation** (`--yes` to skip).
   An empty diff = device already compliant → exit 0 without committing (idempotency for free).
4. `commit_config()` on confirm; `discard_config()` on abort.
5. On any exception after commit: `rollback()`.

The diff-then-confirm gate is the whole point — it's the automation equivalent of reading
`show commit changes diff` before you walk away.

---

## Pre/post validation (`validate.py`)

Two modes, both reusing the verify YAMLs where possible:

- **Snapshot mode** — `validate.py snapshot R1 --tag pre` dumps getters
  (`get_interfaces`, `get_bgp_neighbors`, `get_route_to` for the four loopbacks) to
  `snapshots/R1-pre.json`. Run again with `--tag post`, then `validate.py diff R1` shows what the
  change actually did: sessions that flapped, routes that moved. This is the habit that matters
  at any production NOC — snapshot before every change window.
- **Assert mode** — reads the same `verify/<lab>/phaseN.yaml` as `verify_phase.py`, but checks
  structured getter output instead of grepping raw text where a getter exists (e.g. BGP state ==
  "Established" from a dict, not a substring).

---

## Build phases

1. **Getters only (read-only).** `open()` each device, print `get_facts()`. Proves the XML agent
   and driver work before any config is touched.
2. **Merge push with diff.** Push one harmless line (an interface description), see the diff,
   commit, rollback. Small blast radius.
3. **Replace push.** Full `configs/R1.txt` with `--replace` against a device that already matches
   → expect an **empty diff**. That empty diff is the proof you understand replace.
4. **Pre/post snapshots** around a real phase push.
5. **Wire into the phase loop** — swap the Netmiko runner in `deploy_phase.py` for NAPALM behind a
   `--runner napalm` flag (the tool-swappable promise from the first design).

Each phase ends with a "Can I explain it?" checkpoint: merge vs replace; why an empty diff on
replace proves compliance; what `rollback()` actually does on XR (`rollback configuration last 1`).

---

## Decisions / gotchas before building

- **XR prerequisite:** the NAPALM iosxr driver needs `xml agent tty iteration off` configured on
  every router — add it to phase-0 base configs.
- **Same unknown as before:** mgmt SSH reachability (design #1 in DESIGN-phase-deploy.md). NAPALM
  has no console/telnet fallback — SSH is required, so settle that first.
- **Driver choice:** `iosxr` (XML) vs `iosxr_netconf`. Start with `iosxr` — better documented for
  24.x; revisit NETCONF later (it's also the on-ramp to model-driven telemetry).
- **Replace safety:** never `--replace` with a partial file — you'd delete the rest of the config.
  The script should refuse `--replace` on files that don't contain `hostname`.

---

## Next steps when ready

- Finish the Netmiko deployer first (this design assumes its inventory + split configs exist).
- `pip install napalm` into the venv; add `xml agent tty iteration off` to lab base configs.
- Build phase 1 (getters) and stop — verify before writing the push logic.
