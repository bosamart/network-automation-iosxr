#!/usr/bin/env python3
"""
check_bgp.py — connect to every router and report any BGP neighbor that is NOT Established.

This is the script that turns you from "someone who runs commands" into "someone who
reasons about network state in code." The pattern is the heart of network automation:

    1. Pull raw output  ->  2. Parse into structured data  ->  3. Make a decision

We use Netmiko's built-in TextFSM parsing (use_textfsm=True) so the messy text of
'show bgp ... summary' comes back as a list of dicts. Then we just check a field.

Why this matters operationally: instead of SSHing to 50 routers and eyeballing peer
state, you run one command and get "everything is fine" or "R3's peer 2.2.2.2 is Idle."

Usage:
    python3 check_bgp.py
Exit code is non-zero if any peer is down — so this can gate a change in CI later.
"""

import os
import sys
from pathlib import Path

import yaml
from netmiko import ConnectHandler

INVENTORY = Path(__file__).parent / "inventory.yaml"

# IOS-XR command. TextFSM/ntc-templates has a parser for this.
BGP_SUMMARY = "show bgp ipv4 unicast summary"

# In IOS-XR 'show bgp summary', a numeric value in the State/PfxRcd column means the
# session is Established (it shows the prefix count). Anything non-numeric (Idle,
# Active, Connect, OpenSent...) means the session is NOT up.
def peer_is_up(state_pfxrcd: str) -> bool:
    return state_pfxrcd.strip().isdigit()


def load_inventory(path: Path) -> list[dict]:
    data = yaml.safe_load(path.read_text())
    defaults = data.get("defaults", {})
    out = []
    for dev in data["devices"]:
        merged = {**defaults, **dev}
        merged["password"] = os.environ.get("NET_PASS", merged["password"])
        out.append(merged)
    return out


def check_device(dev: dict) -> list[str]:
    """Return a list of human-readable problem strings (empty = all good)."""
    problems: list[str] = []
    conn_params = {
        "device_type": dev["device_type"],
        "host": dev["host"],
        "username": dev["username"],
        "password": dev["password"],
    }
    try:
        with ConnectHandler(**conn_params) as conn:
            # use_textfsm parses the output into a list of dicts using ntc-templates.
            rows = conn.send_command(BGP_SUMMARY, use_textfsm=True)
    except Exception as exc:  # noqa: BLE001
        return [f"{dev['name']}: UNREACHABLE/ERROR — {exc}"]

    if not isinstance(rows, list):
        # Parsing failed (template missing or no neighbors) — surface raw-ish info.
        return [f"{dev['name']}: could not parse BGP summary (no peers, or template missing)"]

    for row in rows:
        # ntc-templates field names vary slightly by version; cover the common ones.
        peer = row.get("bgp_neigh") or row.get("neighbor") or row.get("neighbor_id", "?")
        state = (
            row.get("state_pfxrcd")
            or row.get("state")
            or row.get("status")
            or ""
        )
        if not peer_is_up(str(state)):
            problems.append(f"{dev['name']}: peer {peer} is '{state}' (not Established)")
    return problems


def main() -> int:
    devices = load_inventory(INVENTORY)
    all_problems: list[str] = []
    print(f"Checking BGP on {len(devices)} devices...\n")
    for dev in devices:
        probs = check_device(dev)
        if probs:
            all_problems.extend(probs)
        else:
            print(f"  [{dev['name']}] all BGP peers Established")

    if all_problems:
        print("\n=== PROBLEMS FOUND ===")
        for p in all_problems:
            print(f"  ! {p}")
        return 1

    print("\nAll BGP sessions healthy.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
