# Automation Workspace

Network automation against the EVE-NG lab devices. This is **Track 2** of the
[Learning Roadmap](../LEARNING-ROADMAP.md) — every script here automates something you first
did by hand in a lab.

> **Rule of thumb:** don't automate a task until you've done it manually and understand the
> output. Automation amplifies understanding; it doesn't replace it.

> **New to automation? Start with [docs/00-automation-concepts.md](docs/00-automation-concepts.md)**
> — how scripts talk to routers, why parsing is the key idea, Python vs NAPALM vs Ansible in
> plain language, exact beginner run steps, and a glossary. Then come back here.

---

## Layout

```
Automation/
├── python/
│   ├── inventory.yaml         # Single source of truth: devices, IPs, creds (lab only!)
│   ├── backup_configs.py      # Netmiko: pull running-config from every device
│   ├── check_bgp.py           # Netmiko + parse: report any BGP session not Established
│   └── requirements.txt
├── ansible/
│   ├── inventory.ini          # Ansible inventory for the lab
│   ├── ansible.cfg
│   └── playbooks/
│       └── backup.yml         # Declarative version of backup_configs.py
└── README.md
```

---

## Setup

```bash
cd Automation/python
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

EVE-NG management reachability: make sure your devices have a mgmt interface in a subnet your
host can reach (the lab uses Loopback0 for control-plane, but you'll SSH to a mgmt IP — set
that per your EVE-NG bridge). Update IPs and credentials in `python/inventory.yaml`.

> **Security note:** `inventory.yaml` holds lab credentials only. Never put production
> credentials in a file — use environment variables or a vault. This folder is for learning.

---

## Learning order (matches the roadmap)

1. **`backup_configs.py`** — read-only, lowest risk. Confirms you can reach + authenticate to
   every device. Run it first.
2. **`check_bgp.py`** — read state, parse it, make a decision (peer up/down). This is the
   leap from "running commands" to "reasoning about state in code."
3. **`ansible/playbooks/backup.yml`** — the same backup, but declarative. Compare the two
   approaches; understand when each fits.
4. **Next:** config push with NAPALM (generate → diff → commit), then pre/post validation.

---

## Why both Python and Ansible?

- **Python (Netmiko/NAPALM):** maximum control, custom logic, parsing, anything ad hoc.
- **Ansible:** declarative desired-state, idempotent, great for "make all these boxes match
  this config." Less code, less flexibility.

Real shops use both. Learn the Python version first so Ansible's abstractions make sense.
