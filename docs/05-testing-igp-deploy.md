# Testing the Phase Deployer Against IGP-Deep-Dive — Step by Step

For when you're back home with EVE-NG up. All five IGP-Deep-Dive phases now have config files
and verify checks ready (`configs/IGP-Deep-Dive/` and `verify/IGP-Deep-Dive/`) — this is the
first real end-to-end test of `deploy_phase.py` + `verify_phase.py` against a live lab.

**Before you start:** read [03-how-it-all-connects.md](03-how-it-all-connects.md) once if you
haven't — it explains *why* these two scripts work the way they do. This doc is the *how*, that
one is the *why*.

---

## Step 0 — Build the topology in EVE-NG

If you haven't already, build the diamond topology from
[Labs/IGP-Deep-Dive/README.md](../../Labs/IGP-Deep-Dive/README.md) — 4× XRv9000, links per the
addressing plan. **Don't paste any phase config yet** — the whole point of this test is to let
the scripts do that part. Just get R1–R4 booted with a management interface reachable from your
WSL machine (this is "decision #1" from `DESIGN-phase-deploy.md` — the one unknown left).

**Verify reachability first, manually**, before trusting any script:
```bash
ssh admin@<R1-mgmt-ip>
```
If that doesn't work, nothing below will either — fix reachability first (see the troubleshooting
table at the bottom).

---

## Step 1 — Activate the environment

```bash
cd ~/network-engineering/Automation/python
source ~/venvs/netauto/bin/activate      # prompt should show (netauto)
python3 -c "import netmiko; print('ok')" # sanity check
```

---

## Step 2 — Point the inventory at your real routers

```bash
cp inventory.example.yaml inventory.yaml
```
Edit `inventory.yaml` (this file is gitignored — real IPs never leave your machine) and replace
each `<RN-mgmt-ip>` placeholder with R1–R4's actual EVE-NG management IPs. You can delete the
`ISP-A`/`ISP-B` entries — they're for the BGP-Advanced lab, not this one.

**Can I explain it?** Why does `inventory.example.yaml` get committed to GitHub but
`inventory.yaml` never does? (Real IPs and creds are environment-specific and private — the
`.example` file documents the *shape* without leaking anything.)

---

## Step 3 — Deploy and verify Phase 1

```bash
cd ~/network-engineering/Automation/python
python3 deploy_phase.py --lab IGP-Deep-Dive --phase 1
python3 verify_phase.py --lab IGP-Deep-Dive --phase 1
```

**What success looks like:**
```
Deploying IGP-Deep-Dive phase 1 to 4 device(s)...
  [R1] pushed 30 lines + commit ✓
  [R2] pushed 34 lines + commit ✓
  [R3] pushed 34 lines + commit ✓
  [R4] pushed 30 lines + commit ✓

Done: 4/4 succeeded.
Now run:  python3 verify_phase.py --lab IGP-Deep-Dive --phase 1
```
followed by:
```
Verifying IGP-Deep-Dive phase 1...
  [R1] all checks passed ✓
  ...
Phase 1 VERIFIED — safe to move on.
```

**If deploy fails**, read the error message — it names the exact problem
(`AUTH FAILED`, `TIMEOUT`, etc). See the troubleshooting table below; don't move to phase 2 until
phase 1 both deploys AND verifies clean.

**If deploy succeeds but verify fails**, that's not necessarily your fault — the verify YAMLs in
this repo were written by reading the lab README, not by running against a real router yet. If
`verify_phase.py` names a check that's wrong (e.g. the exact wording IOS-XR prints differs from
what's expected), open `verify/IGP-Deep-Dive/phase1.yaml`, run the `cmd` by hand over SSH, look at
the *real* output, and fix the `expect` string to match. **This is expected the first time** —
fixing a verify check against real output is itself the exercise (see ROADMAP Stage 1).

---

## Step 4 — Repeat for phases 2 through 5

Same two commands, phase number incremented each time:

```bash
python3 deploy_phase.py --lab IGP-Deep-Dive --phase 2 && python3 verify_phase.py --lab IGP-Deep-Dive --phase 2
python3 deploy_phase.py --lab IGP-Deep-Dive --phase 3 && python3 verify_phase.py --lab IGP-Deep-Dive --phase 3
python3 deploy_phase.py --lab IGP-Deep-Dive --phase 4 && python3 verify_phase.py --lab IGP-Deep-Dive --phase 4
python3 deploy_phase.py --lab IGP-Deep-Dive --phase 5 && python3 verify_phase.py --lab IGP-Deep-Dive --phase 5
```

The `&&` means "only run verify if deploy succeeded" — so a failure stops you right where the
problem is instead of piling phase 3 config onto a broken phase 2.

**Or run the whole thing as a loop** (from `DESIGN-phase-deploy.md`), which stops automatically
at the first failure:
```bash
for p in 1 2 3 4 5; do
  python3 deploy_phase.py --lab IGP-Deep-Dive --phase $p && \
  python3 verify_phase.py --lab IGP-Deep-Dive --phase $p || break
done
```

**One thing to notice at Phase 4:** only R2 and R3 get pushed (`deploy_phase.py` skips R1/R4
silently — there's no `phase4.txt` in their folders, which is correct: only the boundary routers
change). But `verify_phase.py` checks R1 too, because that's *where the effect shows up*
(R1 gets the specific route once R2/R3 leak it). Deploy and verify don't have to touch the same
devices — that's deliberate, not a bug.

---

## Step 5 — Confirm against the README

After phase 5, cross-check against the lab README's own **Verify** blocks and "Can I explain it?"
questions for each phase — the scripts prove the config landed and basic state is correct, but
you should still be able to explain *why* (e.g. why R1 shows a default route after phase 3, why
BFD detection alone isn't the same as convergence in phase 5). The scripts test the network;
they don't replace understanding it.

---

## What's NOT automated

**Phase 6 (OSPF comparison)** is intentionally left out of this deployer. It wipes IS-IS entirely
(`no router isis CORE`) and pastes a completely different protocol from
`Labs/IGP-Deep-Dive/configs/ospf/` — that's a full replacement, not a delta on top of Phase 5, so
it doesn't fit the "cumulative phase" model `deploy_phase.py` assumes. Build Phase 6 by hand,
same as before.

## Resetting the lab to try again

`wipe_lab.py` resets a device to a clean base config in one atomic `commit replace` — no need to
destroy/recreate the EVE-NG topology. It needs a `base/<device>.txt` file per device that
**you build yourself** (mgmt IP, ssh, hostname — specific to your own EVE-NG setup, so none are
provided pre-built or committed to git). Full instructions:
[configs/IGP-Deep-Dive/base/README.md](../configs/IGP-Deep-Dive/base/README.md).

**Test it on one device before trusting it on the whole lab** — a wrong mgmt interface in the
base file can lock you out over SSH:
```bash
python3 wipe_lab.py --lab IGP-Deep-Dive --devices R1
ssh admin@<R1-mgmt-ip>          # confirm you can still get in
python3 wipe_lab.py --lab IGP-Deep-Dive       # then the rest of the lab
```

Once wiping works, the full practice loop becomes: `wipe → deploy phases 1..5 → verify each →
wipe again tomorrow and rebuild from memory`. That loop, repeated, is what actually cements IS-IS
in your head — the third rebuild is where it sticks.

---

## Troubleshooting — which layer is broken

Same table as [03-how-it-all-connects.md](03-how-it-all-connects.md#2-the-dependency-chain--what-must-exist-before-what),
repeated here because this is exactly where you'll need it:

| Symptom | Likely layer | What to check |
|---|---|---|
| `TIMEOUT — is X reachable?` | EVE-NG mgmt network / topology | Can you `ssh` there by hand? Is the mgmt interface up in EVE-NG? |
| `AUTH FAILED` | Wrong username/password | Check `inventory.yaml` matches what you configured on the router |
| `ModuleNotFoundError: netmiko` | venv not activated | `source ~/venvs/netauto/bin/activate` — check your prompt |
| `No phase1 configs found under configs/...` | Wrong `--lab` spelling | Must match the folder name exactly: `IGP-Deep-Dive` |
| Deploy ✓ but verify names a specific failed check | The lab itself, or the verify YAML's wording | Run that exact `cmd` by hand over SSH, compare to what `expect` demands, fix the YAML if it's the check that's wrong |

---

## Self-test

1. Why does `deploy_phase.py` call `conn.commit()` itself instead of letting Netmiko auto-commit?
2. Phase 4 only deploys to R2/R3. Why does its verify file still check R1?
3. Verify fails at Phase 3 with `expect_absent: ["4.4.4.4/32"]` — but the check finds it anyway.
   Is that a bug in the script, in the verify YAML, or in your deployed config? How would you
   tell which?
4. Why is Phase 6 excluded from this deployer, and what would have to change about `deploy_phase.py`
   to support a phase that *replaces* config instead of adding to it?
