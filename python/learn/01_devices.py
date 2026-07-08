#!/usr/bin/env python3
# ^ Not Python code — a note to Linux telling it which program runs this file.
#   You'll still type `python3 01_devices.py`, so you can ignore this line.
"""
RUNG 1 — a list of devices, and a loop over it.

(This triple-quoted block is a "docstring" — a comment that spans multiple
lines. Python ignores it when running; it's there for the human reading.)

Goal of this rung: stop thinking of "variable / list / loop" as separate
textbook topics. Here they do ONE real job: hold your routers and walk them.

Concepts: list, dict, for loop, f-string.
No router needed — run this on your laptop right now:

    python3 01_devices.py
"""

# A "dict" (dictionary) is just a labelled record: key -> value.
# One dict = one router. This is exactly your diamond topology.
devices = [
    {"name": "R1", "loopback": "1.1.1.1", "role": "edge"},
    {"name": "R2", "loopback": "2.2.2.2", "role": "core"},
    {"name": "R3", "loopback": "3.3.3.3", "role": "core"},
    {"name": "R4", "loopback": "4.4.4.4", "role": "edge"},
]

# A "for loop" = "do this once for each item in the list".
# `dev` is just a name we give to "the current router" on each pass.
for dev in devices:
    # An f-string lets you drop values straight into text with {curly braces}.
    print(f"{dev['name']}  loopback={dev['loopback']}  role={dev['role']}")

# len() = how many items. Useful constantly.
print(f"\nTotal devices: {len(devices)}")

# ---------------------------------------------------------------------------
# Can I explain it?
#   1. What is `devices` — one router, or many? What type is each item inside?
#   2. On the 3rd pass of the loop, what is `dev`?
#   3. Change a loopback to your real lab IP, rerun. Did you need to touch
#      the loop at all? (No — that separation is the whole point.)
# ---------------------------------------------------------------------------
