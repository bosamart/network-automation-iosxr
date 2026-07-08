# Base configs for `wipe_lab.py` — BGP-Advanced

Same idea as [IGP-Deep-Dive's base/README.md](../../IGP-Deep-Dive/base/README.md) — read that
one for the full explanation of why these files exist and why they're gitignored. Short version:
`wipe_lab.py` uses `commit replace`, so each file here must be enough, by itself, to keep you
SSH-reachable after everything else is deleted.

**This lab has six devices, not four** — build `R1.txt`, `R2.txt`, `R3.txt`, `R4.txt`,
`ISP-A.txt`, `ISP-B.txt`, one per device, the same way: capture each router's own bootstrap
config before you ever paste Phase 1:

```
show running-config | include hostname|interface|ipv4 address|ssh|username|aaa
```

Test on one device first, confirm you can still SSH in, before trusting the rest:

```bash
python3 wipe_lab.py --lab BGP-Advanced --devices R1
ssh admin@<R1-mgmt-ip>
python3 wipe_lab.py --lab BGP-Advanced       # then the rest
```
