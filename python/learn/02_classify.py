#!/usr/bin/env python3
"""
RUNG 2 — make a DECISION about each device with if / elif / else.

A loop walks the list. Now the code looks at each router and decides
something. This is the jump from "printing data" to "logic".

Concepts: if / elif / else, comparison (==), string methods, booleans.
No router needed:

    python3 02_classify.py
"""

devices = [
    {"name": "R1", "loopback": "1.1.1.1", "mgmt": "10.0.0.11"},
    {"name": "R2", "loopback": "2.2.2.2", "mgmt": "192.168.0.12"},
    {"name": "R3", "loopback": "3.3.3.3", "mgmt": "10.0.0.13"},
    {"name": "R4", "loopback": "4.4.4.4", "mgmt": "192.168.0.14"},
]

for dev in devices:
    mgmt = dev["mgmt"]

    # .startswith() asks a yes/no question -> a boolean (True / False).
    # if/elif/else picks exactly ONE branch, top to bottom, first match wins.
    if mgmt.startswith("10."):
        network = "in-band (10.0.0.0/8)"
    elif mgmt.startswith("192.168."):
        network = "out-of-band (192.168.0.0/16)"
    else:
        network = "UNKNOWN — check this device"

    print(f"{dev['name']}  mgmt={mgmt:<14}  -> {network}")

# A tiny real-world flavour: count how many are out-of-band.
# This pattern (start at 0, add 1 when a condition is true) is everywhere.
oob_count = 0
for dev in devices:
    if dev["mgmt"].startswith("192.168."):
        oob_count = oob_count + 1
print(f"\nOut-of-band devices: {oob_count}")

# ---------------------------------------------------------------------------
# Can I explain it?
#   1. Why elif and not a second if? (Hint: what if BOTH could be true?)
#   2. What does mgmt.startswith("10.") return — text, or a True/False?
#   3. Add R5 with mgmt "172.16.0.15". Which branch catches it, and what
#      would you add to handle it properly?
# ---------------------------------------------------------------------------
