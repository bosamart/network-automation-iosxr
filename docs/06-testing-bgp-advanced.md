# Testing the Phase Deployer Against BGP-Advanced — Step by Step

Same tool, second lab. If you haven't yet, read
[05-testing-igp-deploy.md](05-testing-igp-deploy.md) first — this doc only covers what's
*different* about BGP-Advanced, not the whole workflow again.

---

## What's different from IGP-Deep-Dive

**Six devices, not four.** R1–R4 plus **ISP-A** and **ISP-B** (separate AS, eBGP peers). Make
sure `inventory.yaml` includes all six — `inventory.example.yaml` already has them.

**A new deploy_phase.py feature: `.postexec.txt`.** Phases 4, 5, and 6 change a route-policy
that's already applied to a live session — IOS-XR won't re-score routes the neighbor already
sent until you tell it to. The README's manual instructions include a `clear bgp ... soft in/out`
command after `commit` for exactly this reason. `deploy_phase.py` now supports an optional
`phase<N>.postexec.txt` file per device — **EXEC-mode** commands (not config!) that run
automatically right after a successful commit. You'll see this in the terminal output as
`pushed N lines + commit + postexec ✓`. This is new — IGP-Deep-Dive never needed it, so nothing
about that lab changed.

**A deploy-order caveat in Phase 3.** The README's paste ritual says promote R2/R3 to route
reflectors *first*, then drop the R1↔R4 mesh session — in that order, so a human watching it
happen never sees a redundancy gap. `deploy_phase.py` pushes devices in whatever order
`inventory.yaml` lists them (usually R1, R2, R3, R4), not that specific sequence. **This doesn't
break the end result** — each device's config is independent, so the final state is identical
either way — but don't be alarmed if you `show bgp` mid-deploy and see something transiently odd.
By the time `verify_phase.py` runs (after deploy finishes), everything should be settled.

**Phase 6's real proof is a manual exercise.** The allow-list and max-prefix config deploys and
verifies normally, but the *payoff* — shutting R1's link to ISP-A and watching 8.8.8.0/24 fail
over to ISP-B — is something you do by hand with the lab up, the same way the README describes.
No script automates that; it's meant to be watched.

---

## Running it

Same two commands per phase, six phases this time:

```bash
cd ~/network-engineering/Automation/python   # or wherever you cloned it
source .venv/bin/activate                    # or ~/venvs/netauto, whichever you set up

for p in 1 2 3 4 5 6; do
  python3 deploy_phase.py --lab BGP-Advanced --phase $p && \
  python3 verify_phase.py --lab BGP-Advanced --phase $p || break
done
```

**Phase 2 is the big one** — all six devices change at once (R1–R4 plus both ISPs), since that's
where eBGP and the iBGP full mesh both come up together. Don't be surprised it takes longer than
the other phases.

---

## Self-test

1. Why can't `deploy_phase.py` just add `clear bgp ... soft in` as a normal line in
   `phase4.txt` the way earlier phases added config lines? (It's an EXEC command, not config —
   sending it inside `send_config_set()` before `commit` would hit XR's config-mode parser and
   fail, or silently do nothing useful.)
2. Phase 3's real paste order is R2, R3, then R1, R4. If `deploy_phase.py` pushes R1 first
   instead, what (if anything) breaks by the time `verify_phase.py` runs? Why?
3. Why does ISP-A's inventory entry never get a `phase3.txt`, `phase4.txt`, `phase5.txt`, or
   `phase6.txt`? (Only R1 and R4 touch policy past Phase 2 — the ISPs are outside AS 65000 and
   don't change once their eBGP session is up.)
4. `verify_phase.py phase5.yaml` checks ISP-B for `"65000 65000 65000"` in the AS-path. What
   would make that check fail even though the config deployed successfully? (The `clear ... soft
   out` postexec didn't run, or hasn't converged yet — the prepended path is only visible once
   ISP-B re-receives the readvertisement.)
