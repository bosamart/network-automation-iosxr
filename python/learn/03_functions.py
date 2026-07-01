#!/usr/bin/env python3
"""
RUNG 3 — wrap logic in a FUNCTION you can reuse.

So far the logic lived loose inside the loop. A function gives that logic a
name, takes an input, and hands back a result. This is how every real script
(including backup_configs.py next door) is built.

Concepts: def, parameters, return, calling a function.
No router needed:

    python3 03_functions.py
"""


# `def` defines a function. `ip` is the input (a parameter).
# `return` hands a value back to whoever called it.
def classify_mgmt(ip):
    """Return a human label for a management IP. One job, one return value."""
    if ip.startswith("10."):
        return "in-band"
    elif ip.startswith("192.168."):
        return "out-of-band"
    else:
        return "unknown"


def is_reachable_subnet(ip):
    """Return True/False — would our jump host reach this? (Pretend rule.)"""
    return ip.startswith("10.") or ip.startswith("192.168.")


devices = [
    {"name": "R1", "mgmt": "10.0.0.11"},
    {"name": "R2", "mgmt": "192.168.0.12"},
    {"name": "R3", "mgmt": "172.16.0.13"},  # deliberately the odd one out
    {"name": "R4", "mgmt": "192.168.0.14"},
]

for dev in devices:
    # Call the functions by name, pass the IP, use what they return.
    label = classify_mgmt(dev["mgmt"])
    reachable = is_reachable_subnet(dev["mgmt"])
    flag = "ok" if reachable else "WARN unreachable"
    print(f"{dev['name']}  {dev['mgmt']:<14}  {label:<12}  {flag}")

# ---------------------------------------------------------------------------
# Can I explain it?
#   1. What's the difference between print() and return? (Which one lets the
#      caller USE the answer, vs just showing it?)
#   2. classify_mgmt is written once but runs 4 times — why is that better
#      than pasting the if/elif into the loop?
#   3. `"ok" if reachable else "WARN..."` is a one-line if. Rewrite it as a
#      normal multi-line if/else to prove you understand it.
# ---------------------------------------------------------------------------
