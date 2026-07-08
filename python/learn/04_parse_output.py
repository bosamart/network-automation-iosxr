#!/usr/bin/env python3
"""
RUNG 4 — read REAL router output from a file and reason about it.

This is the moment automation gets useful: take the text a router gave you,
find the interfaces that are DOWN, and report them. This is exactly what the
PHP/Python "collect from routers" web apps do under the hood — screen-scraping.
You do it here on a saved file first, so no lab is needed yet.

Concepts: open a file, loop over lines, split a line into columns,
skip junk lines, collect results into a list.

    python3 04_parse_output.py
"""

from pathlib import Path

# Path(__file__).parent = "the folder this script lives in". Reliable way to
# find the sample file no matter where you run python3 from.
SAMPLE = Path(__file__).parent / "sample-output" / "R1_show_ipv4_int_brief.txt"


def find_down_interfaces(raw_text):
    """Return a list of (interface, status) for every interface not Up."""
    down = []

    for line in raw_text.splitlines():
        # .split() with no argument splits on ANY run of whitespace and drops
        # the blanks — perfect for column output like 'show' commands.
        parts = line.split()

        # Skip blank lines, the timestamp, and the header row.
        # A real data row starts with an interface name and has >= 4 columns.
        if len(parts) < 4:
            continue
        if parts[0] in ("Interface", "Tue", "Mon", "Wed", "Thu", "Fri"):
            continue

        interface = parts[0]
        status = parts[2]  # the "Status" column (Up / Down / Shutdown)

        if status != "Up":
            down.append((interface, status))

    return down


def main():
    raw = SAMPLE.read_text()
    down = find_down_interfaces(raw)

    print(f"Parsed {SAMPLE.name}")
    if not down:
        print("All interfaces Up. ")
    else:
        print(f"{len(down)} interface(s) NOT up:")
        for interface, status in down:
            print(f"  {interface:<28} {status}")


if __name__ == "__main__":
    # Python sets a hidden variable, __name__, to "__main__" only when you RUN
    # this file directly (python3 04_parse_output.py) — not when another file
    # imports it. That's exactly how rung 5 reuses find_down_interfaces()
    # without also re-running this file's main(). Every real script here
    # (backup_configs.py, check_bgp.py) ends with this same line.
    main()

# ---------------------------------------------------------------------------
# Can I explain it?
#   1. Why split() instead of counting characters? What happens if a router
#      pads columns with a different number of spaces?
#   2. Why do we `continue` on short lines and the header? What would break
#      if we didn't?
#   3. Right now we read status from parts[2]. Open the sample file and count
#      the columns yourself to confirm index 2 is really "Status".
#   4. NEXT RUNG: instead of read_text() from a file, that `raw` text will
#      come straight from a live router. The parsing code won't change at all.
# ---------------------------------------------------------------------------
