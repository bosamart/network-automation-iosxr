# How It All Connects — The System Behind the Phase Deployer

The other docs explain concepts (00), production (01), and code (02). This one explains the
**system**: every file's job, what depends on what, and exactly what happens behind the scenes
when you run a deploy. Read it once slowly; afterwards nothing in this repo is mysterious.

---

## 1. The map — every piece and its one job

```
Labs/IGP-Deep-Dive/README.md          ← SOURCE OF TRUTH: the lab, written for humans
        │
        │  (phase blocks copied out, 'commit' removed)
        ▼
Automation/configs/IGP-Deep-Dive/     ← WHAT to configure
        R1/phase1.txt  R2/phase1.txt ...       one file = one router's delta for one phase
        │
Automation/verify/IGP-Deep-Dive/      ← what SUCCESS looks like
        phase1.yaml                            the README's "what to look for", as rules
        │
Automation/python/inventory.yaml      ← WHO the routers are (mgmt IP, username, password)
        │
        ▼
deploy_phase.py ──► pushes WHAT to WHO          (uses Netmiko → SSH)
verify_phase.py ──► checks WHO against SUCCESS  (uses Netmiko → SSH)
```

Key design rule: **knowledge lives in data files, logic lives in scripts.** The scripts never
contain a single router command; the config/verify files never contain code. That's why the
same two scripts will run SR-MPLS, BGP-Advanced, any future lab — you only add folders, never
edit code.

Naming rule: the folder under `configs/` and `verify/` matches the lab's folder name under
`Labs/` **exactly** (`IGP-Deep-Dive`, `SR-MPLS`...). See a lab name, you know where everything
about it lives.

---

## 2. The dependency chain — what must exist before what

Each layer stands on the one below. When something fails, find the *lowest* broken layer:

```
5. verify passes            ← needs: deploy succeeded AND the lab design is correct
4. deploy runs              ← needs: phase files + inventory with real IPs
3. Python + libraries       ← needs: venv activated, pip install done (WSL2)
2. SSH reachability         ← needs: EVE-NG mgmt network up, routers have mgmt IPs + ssh
1. EVE-NG lab running       ← needs: your PC, the topology built
```

Most beginner frustration is debugging layer 5 when layer 2 is the problem. The symptoms per
layer are distinctive — learn them once:

| Layer broken | What you see |
|---|---|
| 1–2 (reachability) | `TIMEOUT — is 192.x.x.x reachable?` |
| 2 (wrong credentials) | `AUTH FAILED` |
| 3 (venv forgotten) | `ModuleNotFoundError: netmiko` |
| 4 (wrong --lab name / missing file) | `No phase1 configs found under configs/...` |
| 5 (network doesn't do what phase intended) | verify names the exact check: `R3: show isis neighbors missing 'R4'` |

---

## 3. Behind the scenes of one deploy — the full trace

You type: `python3 deploy_phase.py --lab IGP-Deep-Dive --phase 1`. What actually happens:

1. **Python starts, imports load.** Netmiko, yaml — capabilities the script will use.
2. **Inventory is parsed.** YAML text becomes a list of dicts; defaults merge under each
   device (like interface config inheriting process defaults).
3. **The work list is built from the filesystem.** For each device: does
   `configs/IGP-Deep-Dive/<name>/phase1.txt` exist? Yes → in. No → skipped silently.
   *The folder structure is the deployment plan.*
4. **TCP + SSH to R1's mgmt IP, port 22.** Netmiko authenticates, opens a shell channel, and
   — this is its real job — **reads the prompt** (`RP/0/RP0/CPU0:R1#`) so it always knows when
   the router finished responding. It also disables paging so no `--More--` ever blocks a read.
5. **`configure terminal`.** From here every line lands in the **candidate config** — a
   staging area. The running network is untouched. (This is the IOS-XR feature the whole
   design leans on; IOS-classic has no such safety.)
6. **The phase file is typed, line by line.** Netmiko waits for the prompt after each line —
   exactly your paste, at machine speed, with the `commit` line stripped out because…
7. **…the script commits explicitly.** `commit` applies the entire candidate **atomically**:
   all of Phase 1 becomes real in one transaction, or none of it. The script reads the
   response; the word `Failed` anywhere → treated as failure.
8. **On failure: clean up.** The script clears the config session so no half-staged candidate
   haunts the router, prints `FAILED` with the reason, and moves to the next device — one bad
   router never stops the fleet.
9. **Repeat for R2, R3, R4. Summarize. Exit.** `0` if all succeeded, `1` otherwise. That exit
   code is the script's machine-readable answer — which is what makes step 10 possible.

## 4. Behind the scenes of verify — and why it exists

10. `verify_phase.py` reads `phase1.yaml`, SSHes to each listed router, runs each `show`
    command, and does dumb, honest string checks: is `"Up"` in the output? Is
    `"4.4.4.4/32"` there? Any miss becomes a named failure. Exit 0/1 again.

Deploy proves *"I sent the config."* Verify proves *"the network does what the phase
intended."* Different claims — at work, many failed changes had a perfectly successful paste.
The chain uses the exit codes:

```bash
python3 deploy_phase.py --lab IGP-Deep-Dive --phase 1 && \
python3 verify_phase.py  --lab IGP-Deep-Dive --phase 1
```

`&&` = "run the second only if the first exited 0". A future loop over phases 1→5 stops at
the first failed verify — landing you exactly at the broken phase, which is the whole
pedagogical point.

---

## 5. Where this system is going (so the parts make sense)

- **wipe_lab.py** (designed, not built): `commit replace` with a minimal base config = clean
  slate in one commit. Enables the study loop: *wipe → deploy 1..N → verify each → wipe
  again tomorrow, rebuild from memory.*
- **NAPALM runner** (designed): same folders, but pushes show a **diff before commit** and
  gain one-call rollback. The data files don't change — only the engine.
- **pytest** (planned): verify YAMLs grow into real test suites that gate changes.
- **This is production's shape in miniature:** inventory (NetBox at scale), config-per-target
  (templates at scale), push with atomic commit (Ansible/NAPALM at scale), verify with named
  failures (pyATS at scale). Learn it here at 4 routers; recognize it everywhere at 4,000.

---

## 6. Self-test (the "Can I explain it?" for this doc)

1. Why do the scripts contain zero router commands, and why does that matter for adding SR-MPLS later?
2. A deploy prints `TIMEOUT`. Which dependency layer do you check first, and what's the fastest test?
3. What is the candidate config, and what exactly does `commit` guarantee about a phase?
4. Why is `verify_phase.py` a separate script instead of extra code inside deploy?
5. What does `&&` do, and what property of the scripts makes it work?

If you can answer all five out loud, you understand this system better than most people who
use automation tools daily.

**Want the formal version of this same system?** See
[08-high-level-design.md](08-high-level-design.md) and
[09-low-level-design.md](09-low-level-design.md) — the HLD/LLD-style reference documents, same
content, structured the way a real design doc would be.
