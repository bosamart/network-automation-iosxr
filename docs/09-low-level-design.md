# Low-Level Design — Phase-Based Lab Deployer

**Companion to [08-high-level-design.md](08-high-level-design.md)** — read that first for the
why; this is the how. Function-level detail, data schemas, sequence flows, error handling. For
reading, not a spec to re-implement from — the code in `python/` is the source of truth if this
ever drifts from it.

---

## 1. Data schemas

### 1.1 `inventory.yaml`

```yaml
defaults:
  device_type: cisco_xr      # Netmiko driver name
  username: admin
  password: admin            # overridable per-device or via NET_PASS env var
devices:
  - name: R1                 # must match folder names under configs/<LAB>/ and verify/<LAB>/
    host: <mgmt-ip>
    role: <free text, informational only>
```

`load_inventory()` (identical implementation in `deploy_phase.py`, `verify_phase.py`,
`wipe_lab.py`) merges `defaults` under each device with `{**defaults, **dev}` — device-level keys
win. Devices with no phase/base file for the current operation are silently skipped; this is not
an error, it's how ISP-A/ISP-B correctly have no IGP-Deep-Dive phases.

### 1.2 `configs/<LAB>/<DEVICE>/phase<N>.txt`

Plain IOS-XR config lines, no `commit`, no comments (banners/inline `!` annotations from the
source README are stripped at authoring time — see HLD §4). One line = one line sent to
`send_config_set()`. Blank lines are filtered out; a line whose stripped content is exactly
`commit` is filtered out (the script issues `commit` itself, not as a pasted line).

### 1.3 `configs/<LAB>/<DEVICE>/phase<N>.postexec.txt` (optional)

Plain **EXEC-mode** commands, one per line, run via `send_command()` *after* config mode is
exited and commit has succeeded. Absence of this file (the common case) means no post-commit step
runs. Introduced for BGP-Advanced Phases 4–6 (`clear bgp ... soft in/out`).

### 1.4 `verify/<LAB>/phase<N>.yaml`

```yaml
<DEVICE-NAME>:
  - cmd: <exact show command to run>
    expect: [<substring>, ...]          # every string must appear in the command's output
    expect_absent: [<substring>, ...]   # none of these strings may appear
```

Both `expect` and `expect_absent` are optional per check but at least one should be present. A
device key with no corresponding inventory entry produces a named failure (`"in verify file but
not in inventory.yaml"`) rather than being silently skipped — asymmetric with deploy's skip
behavior, deliberately: a missing verify target is always worth flagging.

### 1.5 `configs/<LAB>/base/<DEVICE>.txt` (gitignored, hand-built per environment)

Plain IOS-XR config lines representing a minimal "clean slate" — must independently contain
enough to preserve SSH reachability (hostname, mgmt interface + IP, `ssh server` lines,
username/AAA). No commit line (script issues `commit replace`).

---

## 2. Module-level breakdown

### 2.1 `deploy_phase.py`

| Function | Signature | Responsibility |
|---|---|---|
| `load_inventory` | `(path: Path) -> list[dict]` | Parse YAML, merge defaults per device |
| `deploy_one` | `(dev: dict, cfg_file: Path, postexec_file: Path \| None) -> bool` | Push one device's phase delta; commit; optional postexec; return success |
| `main` | `() -> int` | Parse args, build the device/file worklist, run `deploy_one` per device, summarize, return exit code |

**`deploy_one` internal sequence** (see §3.1 for the full trace):
1. Read `cfg_file`, filter blank lines and bare `commit` lines.
2. Open `ConnectHandler` with device params from inventory.
3. `send_config_set(lines, exit_config_mode=False)` — stays in config mode.
4. `conn.commit()` — explicit, not auto-committed by step 3.
5. If `"Failed"` appears in commit output → raise, caught below.
6. `conn.exit_config_mode()`.
7. If `postexec_file` given: read its lines, run each via `send_command()`.
8. On any exception in 2–7: print `FAILED`, best-effort `clear configuration sessions` in a
   *new* connection (the original session may be in a bad state), return `False`.
9. On success: print line count + `commit` (+ `postexec` if applicable), return `True`.

### 2.2 `verify_phase.py`

| Function | Signature | Responsibility |
|---|---|---|
| `load_inventory` | `(path: Path) -> dict[str, dict]` | Same as deploy's, but keyed by device name (not a list) — verify looks devices up by name from the YAML keys |
| `run_checks` | `(dev: dict, checks: list[dict]) -> list[str]` | SSH in, run every check for one device, return failure descriptions (empty = pass) |
| `main` | `() -> int` | Load the phase's verify YAML, run `run_checks` per device, summarize, return exit code |

**`run_checks` internal sequence:**
1. Open one `ConnectHandler` session for the device (reused across all its checks, unlike
   deploy which is one connection per postexec — verify opens once, deploy's design keeps
   config-push and postexec in the same `with` block already).
2. For each check: `send_command(chk["cmd"], read_timeout=60)`.
3. For each `expect` string not found in output → append a failure string.
4. For each `expect_absent` string found in output → append a failure string.
5. On connection exception: single failure `"UNREACHABLE/ERROR — {exc}"`, short-circuits
   remaining checks for that device.

### 2.3 `wipe_lab.py`

| Function | Signature | Responsibility |
|---|---|---|
| `load_inventory` | `(path: Path) -> list[dict]` | Same as deploy's |
| `sanity_check` | `(lines: list[str], name: str) -> None` | Refuse (via `sys.exit(1)`) if base file lacks both `ssh` and `ipv4 address` substrings |
| `wipe_one` | `(dev: dict, base_file: Path) -> bool` | Push base config, `commit(replace=True)`, return success |
| `main` | `() -> int` | Build worklist, print destructive-action warning, require `yes` (unless `--yes`), run `wipe_one` per device |

**Key implementation detail:** `commit(replace=True)` is Netmiko's built-in support for XR's
`commit replace` — it sends the command *and* answers the "This commit will replace or remove
the entire running configuration... proceed?" prompt automatically (confirmed against the
installed Netmiko `CiscoXrBase.commit()` source, not assumed).

---

## 3. Sequence flows

### 3.1 `deploy_phase.py --lab X --phase N` (per device)

```
main()
  │
  ├─ load_inventory(inventory.yaml)
  ├─ build todo[] = devices with configs/X/<dev>/phaseN.txt present
  │                 (+ phaseN.postexec.txt if it exists, else None)
  │
  └─ for (dev, cfg, postexec) in todo:
       deploy_one(dev, cfg, postexec)
         │
         ├─ ConnectHandler(**conn_params)         SSH connect, auth
         ├─ send_config_set(lines, exit_config_mode=False)
         │     → candidate config only, nothing live yet
         ├─ conn.commit()                          ← this line makes it live
         │     ├─ "Failed" in output? → raise
         │     └─ else: candidate is now running-config
         ├─ conn.exit_config_mode()
         ├─ if postexec: for cmd in postexec: send_command(cmd)
         └─ return True
       (on any exception: print FAILED, best-effort cleanup, return False)
  │
  └─ print summary, exit 0 if all succeeded else 1
```

### 3.2 `verify_phase.py --lab X --phase N`

```
main()
  ├─ load verify/X/phaseN.yaml → plan (dict: device name → checks list)
  ├─ load_inventory → inventory (dict: name → dev params)
  └─ for name, checks in plan.items():
       if name not in inventory: record failure, continue
       run_checks(inventory[name], checks)
         ├─ ConnectHandler(**conn_params)
         └─ for chk in checks:
              out = send_command(chk["cmd"])
              assert every chk["expect"] string in out
              assert no chk["expect_absent"] string in out
       (failures accumulate; empty list = pass)
  └─ print summary, exit 0 if zero failures else 1
```

### 3.3 `wipe_lab.py --lab X [--devices ...] [--yes]`

```
main()
  ├─ build todo[] = devices with configs/X/base/<dev>.txt present
  ├─ print destructive-action warning + device list
  ├─ if not --yes: input("Type 'yes' to continue: ") — abort on anything else
  └─ for (dev, base) in todo:
       wipe_one(dev, base)
         ├─ sanity_check(lines, dev.name)     — exits whole process on failure, not just this device
         ├─ ConnectHandler
         ├─ send_config_set(lines, exit_config_mode=False)
         ├─ conn.commit(replace=True)         — answers XR's confirmation prompt automatically
         └─ conn.exit_config_mode()
  └─ print summary; suggest redeploying from Phase 1 if all succeeded
```

---

## 4. Error handling matrix

| Failure point | Symptom printed | Script behavior | Recovery |
|---|---|---|---|
| SSH unreachable | `TIMEOUT — is X reachable?` (deploy/verify share this via Netmiko exception text) | That device marked failed; other devices continue | Check EVE-NG mgmt network, interface state |
| Bad credentials | `AUTH FAILED` | Same as above | Fix `inventory.yaml` |
| venv not activated | `ModuleNotFoundError: netmiko` | Script doesn't start | `source .venv/bin/activate` |
| No phase file for `--lab`/`--phase` | `No phase{N} configs found under {path}` | `main()` returns 1 immediately, no devices touched | Check `--lab` spelling matches `Labs/` exactly |
| Commit reports `Failed` | `FAILED — commit reported failure: {output}` | Best-effort `clear configuration sessions`, device marked failed, others continue | Read the XR error, fix the phase file |
| `wipe_lab.py` base file missing `ssh`/`ipv4 address` | `REFUSING to wipe {name}: ... ` | `sys.exit(1)` — **whole process stops**, not just that device | Fix the base file per its own `base/README.md` |
| Verify check fails | `{dev}: '{cmd}' missing '{string}'` or `must NOT contain '{string}'` | That device's failures accumulate, all devices still checked | Either the network is genuinely wrong, or the verify YAML's wording needs adjusting against real output |

Note the one asymmetry: `wipe_lab.py`'s sanity check aborts the *entire run* on the first bad
base file, while every other per-device failure in this system only stops that one device. This
is deliberate — a sanity-check failure means the *tool itself* isn't safe to proceed with, not
that one device happened to have a problem.

---

## 5. Extension guide — adding a new lab

No code changes required. To automate lab `NewLab`:

1. `mkdir -p configs/NewLab/<each-device> verify/NewLab configs/NewLab/base`
2. Per phase, per device that changes: write `configs/NewLab/<device>/phase<N>.txt` — the
   README's `► Configure` block for that device, comments stripped, `commit` line removed. If the
   README shows an EXEC command after `commit` (rare — only needed when a live session must
   re-evaluate already-received state), split it into a sibling `phase<N>.postexec.txt`.
3. Per phase: write `verify/NewLab/phase<N>.yaml` from the README's "Verify" section.
4. Add the lab's devices to `inventory.yaml` if not already present.
5. `python3 deploy_phase.py --lab NewLab --phase 1 && python3 verify_phase.py --lab NewLab --phase 1`

If a lab phase *replaces* prior state instead of adding to it (like IGP-Deep-Dive's OSPF
comparison phase), it doesn't fit this model — see HLD §2 "out of scope."

---

## 6. Traceability to HLD principles

| HLD principle | Where it shows up in code |
|---|---|
| Logic in scripts, data in files | Zero router commands appear as string literals anywhere in the three `.py` files |
| Never automate what you haven't done by hand | Every `phase<N>.txt` traces to a specific README `► Configure` block, verified byte-for-byte at authoring time |
| Push and proof are different claims | `deploy_phase.py` and `verify_phase.py` share no functions; `deploy_one`'s success only means "commit didn't fail," never "this is correct" |
| Fail stop, fail small | Per-device `try/except` in `deploy_one`/`run_checks`; per-phase `&&`/`break` chaining left to the caller (shell loop), not baked into the scripts |
