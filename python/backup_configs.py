#!/usr/bin/env python3
"""
backup_configs.py — pull the running-config from every device in inventory.yaml
and save it to backups/<date>/<device>.cfg

This is the FIRST automation script to run. It's read-only (zero risk to the network)
and it proves the most important thing: that you can reach and authenticate to every
device programmatically. Everything else builds on this.

Learning notes:
  - Netmiko handles the SSH session + platform quirks (paging, prompt detection).
  - We connect to each device in a loop. (Later: do this concurrently with threads.)
  - We never hardcode credentials in code — they come from inventory.yaml or env vars.

Usage:
    export NET_PASS=yourpass        # optional; overrides inventory password
    python3 backup_configs.py
"""

import os
import sys
from datetime import date
from pathlib import Path

import yaml
from netmiko import ConnectHandler
from netmiko.exceptions import NetmikoAuthenticationException, NetmikoTimeoutException

INVENTORY = Path(__file__).parent / "inventory.yaml"
BACKUP_ROOT = Path(__file__).parent / "backups"

# IOS-XR uses "show running-config"; same command works on IOS.
SHOW_RUN = "show running-config"


def load_inventory(path: Path) -> list[dict]:
    """Merge per-device settings over the defaults block."""
    data = yaml.safe_load(path.read_text())
    defaults = data.get("defaults", {})
    devices = []
    for dev in data["devices"]:
        merged = {**defaults, **dev}
        # Allow an env var to override the password for safety.
        merged["password"] = os.environ.get("NET_PASS", merged["password"])
        devices.append(merged)
    return devices


def backup_one(dev: dict, out_dir: Path) -> bool:
    """Connect, grab running-config, write to disk. Returns True on success."""
    conn_params = {
        "device_type": dev["device_type"],
        "host": dev["host"],
        "username": dev["username"],
        "password": dev["password"],
    }
    try:
        with ConnectHandler(**conn_params) as conn:
            running = conn.send_command(SHOW_RUN, read_timeout=60)
    except NetmikoAuthenticationException:
        print(f"  [{dev['name']}] AUTH FAILED — check username/password")
        return False
    except NetmikoTimeoutException:
        print(f"  [{dev['name']}] TIMEOUT — is {dev['host']} reachable?")
        return False
    except Exception as exc:  # noqa: BLE001 - top-level guard so one bad box doesn't stop the run
        print(f"  [{dev['name']}] ERROR — {exc}")
        return False

    out_file = out_dir / f"{dev['name']}.cfg"
    out_file.write_text(running)
    print(f"  [{dev['name']}] saved {len(running.splitlines())} lines -> {out_file.name}")
    return True


def main() -> int:
    devices = load_inventory(INVENTORY)
    out_dir = BACKUP_ROOT / date.today().isoformat()
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"Backing up {len(devices)} devices -> {out_dir}")
    ok = sum(backup_one(dev, out_dir) for dev in devices)
    print(f"\nDone: {ok}/{len(devices)} succeeded.")
    return 0 if ok == len(devices) else 1


if __name__ == "__main__":
    sys.exit(main())
