#!/usr/bin/env python3
"""
deploy_phase.py — push one lab phase to every device that has a config for it.

    python3 deploy_phase.py --lab IGP-Deep-Dive --phase 1
    python3 deploy_phase.py --lab IGP-Deep-Dive --phase 1 --devices R1,R2   # subset

How it works (see DESIGN-phase-deploy.md):
  - Per-phase configs live in  Automation/configs/<LAB>/<DEVICE>/phase<N>.txt
    where <LAB> matches the folder name under Labs/ exactly (IGP-Deep-Dive,
    SR-MPLS, ...) — so you always know where a phase came from.
    (Files are the lab README's "► Configure" blocks, minus 'commit'.)
  - Devices come from inventory.yaml. A device with no phase file is skipped —
    that's normal (e.g. ISP nodes have no IGP phases).
  - IOS-XR candidate/commit: we push the block, then explicitly `commit`.
    On failure we `abort` so no half-applied candidate is left behind.
  - OPTIONAL: Automation/configs/<LAB>/<DEVICE>/phase<N>.postexec.txt — EXEC-mode
    commands (not config!) to run AFTER commit, e.g. `clear bgp ... soft in` so a
    changed route-policy actually re-scores routes the neighbor already sent. Only
    read if present; most phases don't need one.

Pair with:  verify_phase.py --lab IGP-Deep-Dive --phase 1   (after every deploy!)
"""

import argparse
import sys
from pathlib import Path

import yaml
from netmiko import ConnectHandler

HERE = Path(__file__).parent
INVENTORY = HERE / "inventory.yaml"
CONFIG_ROOT = HERE.parent / "configs"          # Automation/configs/


def load_inventory(path: Path) -> list[dict]:
    data = yaml.safe_load(path.read_text())
    defaults = data.get("defaults", {})
    return [{**defaults, **dev} for dev in data["devices"]]


def deploy_one(dev: dict, cfg_file: Path, postexec_file: Path | None = None) -> bool:
    """Push one device's phase delta and commit. True on success."""
    lines = [
        ln for ln in cfg_file.read_text().splitlines()
        if ln.strip() and ln.strip() != "commit"        # script does the commit itself
    ]
    conn_params = {
        "device_type": dev["device_type"],
        "host": dev["host"],
        "username": dev["username"],
        "password": dev["password"],
    }
    try:
        with ConnectHandler(**conn_params) as conn:
            # Enter config mode, push the block, stay in config mode...
            conn.send_config_set(lines, exit_config_mode=False)
            # ...then commit explicitly (IOS-XR: nothing applies until this).
            out = conn.commit()
            if "Failed" in out:
                raise RuntimeError(f"commit reported failure: {out}")
            conn.exit_config_mode()
            # Optional EXEC-mode follow-up (e.g. `clear bgp ... soft in`) — only
            # runs after a successful commit, and only if the file exists.
            if postexec_file:
                for cmd in postexec_file.read_text().splitlines():
                    if cmd.strip():
                        conn.send_command(cmd.strip())
    except Exception as exc:  # noqa: BLE001
        print(f"  [{dev['name']}] FAILED — {exc}")
        # Best effort: discard any leftover candidate so device isn't half-staged.
        try:
            with ConnectHandler(**conn_params) as conn:
                conn.send_command_timing("clear configuration sessions")
        except Exception:  # noqa: BLE001
            pass
        return False

    suffix = " + postexec" if postexec_file else ""
    print(f"  [{dev['name']}] pushed {len(lines)} lines + commit{suffix} ✓")
    return True


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lab", required=True,
                    help="lab folder name exactly as under Labs/, e.g. IGP-Deep-Dive")
    ap.add_argument("--phase", required=True, type=int)
    ap.add_argument("--devices", help="comma-separated subset, e.g. R1,R2")
    args = ap.parse_args()

    wanted = set(args.devices.split(",")) if args.devices else None
    devices = load_inventory(INVENTORY)

    todo = []
    for dev in devices:
        if wanted and dev["name"] not in wanted:
            continue
        cfg = CONFIG_ROOT / args.lab / dev["name"] / f"phase{args.phase}.txt"
        if cfg.exists():
            postexec = CONFIG_ROOT / args.lab / dev["name"] / f"phase{args.phase}.postexec.txt"
            todo.append((dev, cfg, postexec if postexec.exists() else None))

    if not todo:
        print(f"No phase{args.phase} configs found under {CONFIG_ROOT / args.lab}/")
        return 1

    print(f"Deploying {args.lab} phase {args.phase} to {len(todo)} device(s)...")
    ok = sum(deploy_one(dev, cfg, postexec) for dev, cfg, postexec in todo)
    print(f"\nDone: {ok}/{len(todo)} succeeded.")
    if ok == len(todo):
        print(f"Now run:  python3 verify_phase.py --lab {args.lab} --phase {args.phase}")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
