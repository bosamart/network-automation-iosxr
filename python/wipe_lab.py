#!/usr/bin/env python3
"""
wipe_lab.py — reset a lab back to a clean base config via `commit replace`.

    python3 wipe_lab.py --lab IGP-Deep-Dive
    python3 wipe_lab.py --lab IGP-Deep-Dive --devices R1,R2
    python3 wipe_lab.py --lab IGP-Deep-Dive --yes          # skip the confirmation prompt

Rebuilding a lab from scratch, more than once, is the whole point of practicing phases —
each rebuild is a rep. This script makes that safe and fast: it pushes a minimal BASE
config (hostname + mgmt interface + ssh only) and issues `commit replace`, which makes
IOS-XR's candidate config become the ENTIRE running config — everything not in the base
file is deleted in one atomic commit. No reboot needed.

*** THIS IS DESTRUCTIVE. *** It erases every phase you've deployed. That's the point —
but it means a bad base file can lock you out of the router over SSH (no more mgmt
interface = no more way in except EVE-NG's console). So before touching the network,
this script refuses to run unless the base file visibly keeps you in: it must mention
both "ssh" and "ipv4 address" somewhere. That's a sanity check, not a guarantee — write
your own base/<device>.txt carefully (see configs/<LAB>/base/README.md), and test on
ONE device (--devices R1) before trusting it on the whole lab.

How it works (see DESIGN-phase-deploy.md "Wipe / reset"):
  - Base configs live in  Automation/configs/<LAB>/base/<DEVICE>.txt
    (you write these once per lab, from your own EVE-NG bootstrap config — they're
    environment-specific, so none are provided pre-built, and they're gitignored
    since they contain real mgmt IPs)
  - Netmiko pushes the base config, then `commit(replace=True)` — IOS-XR's
    "commit replace", which answers the "are you sure" confirmation for you
  - Replace commits are atomic: it either fully applies or fails, no half state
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


def sanity_check(lines: list[str], name: str) -> None:
    """Refuse to wipe a device whose base file doesn't obviously keep mgmt access alive."""
    text = "\n".join(lines).lower()
    missing = []
    if "ssh" not in text:
        missing.append("no 'ssh' line found")
    if "ipv4 address" not in text:
        missing.append("no 'ipv4 address' line found (no mgmt IP?)")
    if missing:
        print(f"REFUSING to wipe {name}: base file looks unsafe — {', '.join(missing)}")
        print(f"  Fix configs/<LAB>/base/{name}.txt first — see configs/<LAB>/base/README.md")
        sys.exit(1)


def wipe_one(dev: dict, base_file: Path) -> bool:
    """Push the base config and commit replace. True on success."""
    lines = [ln for ln in base_file.read_text().splitlines() if ln.strip()]
    sanity_check(lines, dev["name"])

    conn_params = {
        "device_type": dev["device_type"],
        "host": dev["host"],
        "username": dev["username"],
        "password": dev["password"],
    }
    try:
        with ConnectHandler(**conn_params) as conn:
            conn.send_config_set(lines, exit_config_mode=False)
            # replace=True sends "commit replace" and answers the XR confirmation
            # prompt ("This will replace... proceed? [no]:") automatically.
            out = conn.commit(replace=True)
            if "Failed" in out:
                raise RuntimeError(f"commit replace reported failure: {out}")
            conn.exit_config_mode()
    except Exception as exc:  # noqa: BLE001
        print(f"  [{dev['name']}] FAILED — {exc}")
        return False

    print(f"  [{dev['name']}] wiped to base config ✓")
    return True


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lab", required=True,
                    help="lab folder name exactly as under Labs/, e.g. IGP-Deep-Dive")
    ap.add_argument("--devices", help="comma-separated subset, e.g. R1,R2")
    ap.add_argument("--yes", action="store_true", help="skip the confirmation prompt")
    args = ap.parse_args()

    wanted = set(args.devices.split(",")) if args.devices else None
    devices = load_inventory(INVENTORY)

    todo = []
    for dev in devices:
        if wanted and dev["name"] not in wanted:
            continue
        base = CONFIG_ROOT / args.lab / "base" / f"{dev['name']}.txt"
        if base.exists():
            todo.append((dev, base))

    if not todo:
        print(f"No base configs found under {CONFIG_ROOT / args.lab / 'base'}/")
        print("Create one per device first — see configs/<LAB>/base/README.md")
        return 1

    names = ", ".join(dev["name"] for dev, _ in todo)
    print(f"About to WIPE {len(todo)} device(s) back to base config: {names}")
    print("Every phase you've deployed on them will be erased. This cannot be undone.")
    if not args.yes:
        reply = input("Type 'yes' to continue: ")
        if reply.strip().lower() != "yes":
            print("Aborted — nothing changed.")
            return 1

    ok = sum(wipe_one(dev, base) for dev, base in todo)
    print(f"\nDone: {ok}/{len(todo)} wiped.")
    if ok == len(todo):
        print("Ready to redeploy from Phase 1.")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
