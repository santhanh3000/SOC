"""Canonical MITRE ATT&CK technique names so OwlSOC always NAMES a technique, not just codes it
(DEOWL_REVIEW §3 — "ATT&CK techniques named, not just coded").

This is a static, deterministic lookup of the PUBLIC canonical technique names (attack.mitre.org).
It adds no facts and changes no verdict — it only labels an already-mapped technique id with its
name, so a non-expert reads "T1110 — Brute Force" instead of a bare "T1110". An unknown id returns
just the id (honest — never a fabricated name). Sub-technique ids (e.g. T1110.001) fall back to the
parent technique's name when the sub-technique isn't listed.
"""

from __future__ import annotations

# Covers the techniques used across OwlSOC's eval/fixtures plus common enterprise techniques. Extend
# as new techniques appear in real data; an absent id degrades gracefully to the bare code.
TECHNIQUE_NAMES: dict[str, str] = {
    "T1003": "OS Credential Dumping",
    "T1003.001": "OS Credential Dumping: LSASS Memory",
    "T1021": "Remote Services",
    "T1021.002": "Remote Services: SMB/Windows Admin Shares",
    "T1041": "Exfiltration Over C2 Channel",
    "T1046": "Network Service Discovery",
    "T1053": "Scheduled Task/Job",
    "T1053.005": "Scheduled Task/Job: Scheduled Task",
    "T1059": "Command and Scripting Interpreter",
    "T1059.001": "Command and Scripting Interpreter: PowerShell",
    "T1078": "Valid Accounts",
    "T1078.001": "Valid Accounts: Default Accounts",
    "T1078.004": "Valid Accounts: Cloud Accounts",
    "T1098": "Account Manipulation",
    "T1098.003": "Account Manipulation: Additional Cloud Roles",
    "T1105": "Ingress Tool Transfer",
    "T1110": "Brute Force",
    "T1110.001": "Brute Force: Password Guessing",
    "T1110.003": "Brute Force: Password Spraying",
    "T1136": "Create Account",
    "T1190": "Exploit Public-Facing Application",
    "T1486": "Data Encrypted for Impact",
    "T1490": "Inhibit System Recovery",
    "T1528": "Steal Application Access Token",
    "T1530": "Data from Cloud Storage",
    "T1543": "Create or Modify System Process",
    "T1548": "Abuse Elevation Control Mechanism",
    "T1556": "Modify Authentication Process",
    "T1566": "Phishing",
    "T1567": "Exfiltration Over Web Service",
    "T1621": "Multi-Factor Authentication Request Generation",
}


def technique_name(technique_id: str) -> str | None:
    """Canonical name for a technique id (or its parent), or None if unknown — never fabricated."""
    if not technique_id:
        return None
    if technique_id in TECHNIQUE_NAMES:
        return TECHNIQUE_NAMES[technique_id]
    parent = technique_id.split(".", 1)[0]
    return TECHNIQUE_NAMES.get(parent)


def technique_label(technique_id: str, name: str | None = None) -> str:
    """Return e.g. "T1110 — Brute Force": the supplied name, else the lookup, else just the id."""
    resolved = (name or "").strip() or technique_name(technique_id)
    return f"{technique_id} — {resolved}" if resolved else technique_id
