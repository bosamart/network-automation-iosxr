# Base configs for `wipe_lab.py`

`wipe_lab.py` resets a device with IOS-XR's `commit replace` — whatever you push becomes the
**entire** running config, and everything else is deleted in one atomic commit. That means each
file here must be enough, *by itself*, to keep you SSH-reachable afterward. Nothing from any
phase survives a wipe.

**These files are intentionally not provided pre-built and are gitignored.** Your EVE-NG mgmt
network (interface name, IP scheme, whether you use a bridged/cloud interface, any AAA setup
baked into your XRv9000 image) is specific to your own setup — a fabricated example here could
genuinely lock you out of a router if you paste it without checking. Build these yourself, once,
from a router you can already reach.

## How to build one

Before you ever paste Phase 1 onto a fresh router, capture its current bootstrap config:

```
show running-config | include hostname|interface|ipv4 address|ssh|username|aaa
```

That output — hostname, the mgmt interface with its IP, `ssh server` lines, and whatever
username/AAA config lets you log in — **is** your base file. Save it as `R1.txt`, `R2.txt`,
`R3.txt`, `R4.txt` in this folder. Typical shape (edit interface name/IP/secret for your setup):

```
hostname R1
!
username admin
 group root-lr
 group cisco-support
 secret <your-password-or-hash>
!
interface MgmtEth0/RP0/CPU0/0
 ipv4 address <your-R1-mgmt-ip> <mask>
 no shutdown
!
ssh server v2
ssh server vrf default
```

## Test before you trust it

`wipe_lab.py` refuses to run if a base file doesn't visibly contain both `ssh` and
`ipv4 address` — that catches an obviously broken file, but it can't prove the mgmt interface
name or IP is *correct* for your topology. Prove that yourself first:

```bash
python3 wipe_lab.py --lab IGP-Deep-Dive --devices R1     # one device only
# then confirm you can still: ssh admin@<R1-mgmt-ip>
```

Only wipe the rest of the lab once R1 comes back reachable.
