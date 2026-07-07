#!/usr/bin/env python3
"""
verify_phase.py — prove a deployed phase actually works.

    python3 verify_phase.py --lab IGP-Deep-Dive --phase 1

<LAB> matches the folder name under Labs/ exactly (IGP-Deep-Dive, SR-MPLS, ...).

Checks live in  Automation/verify/<LAB>/phase<N>.yaml — the programmatic version
of each phase's "What to look for". Format per device:

    R1:
      - cmd: show isis neighbors
        expect: ["Up"]                # every string must appear in the output
      - cmd: show route 4.4.4.4
        expect_absent: ["not found"]  # these strings must NOT appear

Exit code 0 = every check passed. 1 = something failed (and it's named).
This is the stop-on-failure gate in the wipe → deploy → verify loop.
"""

import argparse
import sys
from pathlib import Path

import yaml
from netmiko import ConnectHandler

HERE = Path(__file__).parent
INVENTORY = HERE / "inventory.yaml"
VERIFY_ROOT = HERE.parent / "verify"           # Automation/verify/


def load_inventory(path: Path) -> dict[str, dict]:
    data = yaml.safe_load(path.read_text())
    defaults = data.get("defaults", {})
    return {dev["name"]: {**defaults, **dev} for dev in data["devices"]}


def run_checks(dev: dict, checks: list[dict]) -> list[str]:
    """Run this device's checks; return failure descriptions (empty = pass)."""
    failures: list[str] = []
    conn_params = {
        "device_type": dev["device_type"],
        "host": dev["host"],
        "username": dev["username"],
        "password": dev["password"],
    }
    try:
        with ConnectHandler(**conn_params) as conn:
            for chk in checks:
                out = conn.send_command(chk["cmd"], read_timeout=60)
                for s in chk.get("expect", []):
                    if s not in out:
                        failures.append(f"{dev['name']}: `{chk['cmd']}` missing '{s}'")
                for s in chk.get("expect_absent", []):
                    if s in out:
                        failures.append(f"{dev['name']}: `{chk['cmd']}` must NOT contain '{s}'")
    except Exception as exc:  # noqa: BLE001
        return [f"{dev['name']}: UNREACHABLE/ERROR — {exc}"]
    return failures


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lab", required=True)
    ap.add_argument("--phase", required=True, type=int)
    args = ap.parse_args()

    yaml_file = VERIFY_ROOT / args.lab / f"phase{args.phase}.yaml"
    if not yaml_file.exists():
        print(f"No verify file: {yaml_file}")
        return 1

    plan = yaml.safe_load(yaml_file.read_text())
    inventory = load_inventory(INVENTORY)

    all_failures: list[str] = []
    print(f"Verifying {args.lab} phase {args.phase}...\n")
    for name, checks in plan.items():
        if name not in inventory:
            all_failures.append(f"{name}: in verify file but not in inventory.yaml")
            continue
        fails = run_checks(inventory[name], checks)
        if fails:
            all_failures.extend(fails)
            print(f"  [{name}] ✗ {len(fails)} failure(s)")
        else:
            print(f"  [{name}] all checks passed ✓")

    if all_failures:
        print("\n=== FAILURES ===")
        for f in all_failures:
            print(f"  ! {f}")
        return 1
    print(f"\nPhase {args.phase} VERIFIED — safe to move on.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
