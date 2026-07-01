#!/usr/bin/env python3
"""
RUNG 5 — the real thing: SSH into ONE router and reuse your rung-4 parser.

The punchline of the whole ladder: the parsing code DOESN'T CHANGE. In rung 4
the text came from a file; here it comes from a live router. Same text, same
parser. That swap is the entire idea behind every "collect from routers" tool.

This rung needs the lab + netmiko installed:

    cd Automation/python
    python3 -m venv .venv && source .venv/bin/activate   # Windows: .venv\\Scripts\\activate
    pip install -r requirements.txt
    python3 learn/05_ssh_one_router.py

If you don't have the lab up yet, run rungs 01–04 — they need nothing.
"""

import os

from netmiko import ConnectHandler

# Reuse the function you already wrote in rung 4. Nothing about it changes.
from importlib import import_module
find_down_interfaces = import_module("04_parse_output").find_down_interfaces  # noqa: E402

# ---- one device, on purpose. Start small, get it working, THEN loop. -------
DEVICE = {
    "device_type": "cisco_xr",            # IOS-XR (your XRv9000 lab)
    "host": "10.0.0.11",                  # R1 management IP — set to yours
    "username": "admin",
    "password": os.environ.get("NET_PASS", "admin"),  # export NET_PASS=... for safety
}

SHOW_CMD = "show ipv4 interface brief"


def main():
    print(f"Connecting to {DEVICE['host']} ...")
    # `with` opens the SSH session and guarantees it closes, even on error.
    with ConnectHandler(**DEVICE) as conn:
        raw = conn.send_command(SHOW_CMD)   # <-- the only new line vs rung 4

    down = find_down_interfaces(raw)        # <-- identical to rung 4
    if not down:
        print("All interfaces Up.")
    else:
        print(f"{len(down)} interface(s) NOT up:")
        for interface, status in down:
            print(f"  {interface:<28} {status}")


if __name__ == "__main__":
    main()

# ---------------------------------------------------------------------------
# Can I explain it?
#   1. Compare this file to 04_parse_output.py. What is literally the only new
#      idea here? (The SSH connect + send_command. Everything else you knew.)
#   2. Why start with ONE device instead of looping the inventory immediately?
#   3. WHERE TO GO NEXT: open ../backup_configs.py. It's this same shape but
#      loops every device in inventory.yaml and handles auth/timeout errors.
#      You can now read it line by line — you wrote every piece by hand here.
# ---------------------------------------------------------------------------
