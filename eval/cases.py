"""The labelled evaluation set — 30 canonical synthetic cases (CLAUDE.md §6 / EVALUATE.md).

Three buckets:
  * **TP** (15) — confirmed true positives spanning the major attack categories.
  * **FP** (10) — obviously-benign activity that a bad triage engine gets wrong.
  * **uncertain** (5) — genuinely ambiguous cases where the right answer is "needs review,"
    not a forced guess.

Synthetic-but-realistic shapes only — no real client telemetry. Per-case fields:

  id                  short slug
  category            "TP" | "FP" | "uncertain"
  description         one-line analyst summary
  alerts              list of dicts → Alert constructor kwargs
  baseline            optional dict → EntityProfile constructor kwargs (skipped if None)
  expected_label      "true_positive" | "false_positive" | "uncertain"
  expected_priority   set of acceptable Priority values for a passing verdict
  expected_techniques set of MITRE ATT&CK technique ids that SHOULD appear on the case
  analyst_notes       why this case is what it is — included verbatim in EVAL_REPORT.md
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

TENANT = "tenant-eval"


# Helpers -----------------------------------------------------------------------------------------


def _ts(hours_ago: float) -> str:
    """ISO timestamp for an event N hours before now."""
    return (datetime.now(UTC) - timedelta(hours=hours_ago)).isoformat()


def _alert(
    *,
    source_alert_id: str,
    title: str,
    severity: str,
    source: str = "azure_sentinel",
    description: str | None = None,
    entities: list[dict] | None = None,
    indicators: list[dict] | None = None,
    techniques: list[dict] | None = None,
    hours_ago: float = 1.0,
) -> dict:
    return {
        "source": source,
        "source_alert_id": source_alert_id,
        "title": title,
        "description": description,
        "severity": severity,
        "created_at": _ts(hours_ago),
        "entities": entities or [],
        "indicators": indicators or [],
        "attack_techniques": techniques or [],
    }


def _account(value: str, name: str | None = None) -> dict:
    return {"type": "account", "value": value, "name": name}


def _identity(value: str, name: str | None = None) -> dict:
    return {"type": "identity", "value": value, "name": name}


def _host(value: str, critical: bool = False) -> dict:
    return {
        "type": "host",
        "value": value,
        "attributes": {"critical": critical} if critical else {},
    }


def _ipv4(value: str) -> dict:
    return {"type": "ipv4", "value": value}


def _hash(kind: str, value: str) -> dict:
    return {"type": kind, "value": value}


def _t(tid: str, name: str | None = None) -> dict:
    return {"technique_id": tid, "technique_name": name}


def _baseline(entity_type: str, entity: str, **maps) -> dict:
    """Pre-populated profile for the case's primary entity (so the case is not cold-start)."""
    return {"entity_type": entity_type, "entity": entity, "event_count": 30.0, **maps}


# ============= TRUE POSITIVES (15) ============================================================

TP_CASES: list[dict] = [
    # 1. Credential stuffing → successful sign-in from a new ASN/country.
    {
        "id": "tp-01-credential-stuffing-success",
        "category": "TP",
        "description": "Many failed sign-ins for jdoe then a successful sign-in from a new ASN.",
        "alerts": [
            _alert(
                source_alert_id="SA-TP01",
                title="Successful sign-in after many failures",
                severity="high",
                entities=[_account("jdoe@contoso.com")],
                indicators=[_ipv4("203.0.113.5")],
                techniques=[_t("T1110", "Brute Force"), _t("T1078", "Valid Accounts")],
            ),
        ],
        "baseline": _baseline(
            "account", "jdoe@contoso.com", countries={"US": 25.0}, asns={"AS15169": 25.0}
        ),
        "expected_label": "true_positive",
        "expected_priority": {"P1", "P2"},
        "expected_techniques": {"T1110", "T1078"},
        "analyst_notes": "High-severity Sentinel alert + external IP — should escalate.",
    },
    # 2. Impossible travel by a privileged account.
    {
        "id": "tp-02-impossible-travel-admin",
        "category": "TP",
        "description": "Domain admin signed in from US then Russia within 30 minutes.",
        "alerts": [
            _alert(
                source_alert_id="SA-TP02",
                title="Impossible travel detected",
                severity="high",
                entities=[_account("admin-jdoe@contoso.com", "Domain Admin")],
                indicators=[_ipv4("198.51.100.10"), _ipv4("203.0.113.99")],
                techniques=[_t("T1078.004", "Valid Accounts: Cloud Accounts")],
            ),
        ],
        "expected_label": "true_positive",
        "expected_priority": {"P1"},
        "expected_techniques": {"T1078"},
        "analyst_notes": "Privileged identity + impossible travel — must be P1.",
    },
    # 3. Privileged account compromise (multi-alert correlation).
    {
        "id": "tp-03-privileged-account-compromise",
        "category": "TP",
        "description": "Multiple anomaly alerts on a domain admin within an hour.",
        "alerts": [
            _alert(
                source_alert_id="SA-TP03a",
                title="Unfamiliar sign-in for admin",
                severity="high",
                entities=[_account("administrator@contoso.com")],
                indicators=[_ipv4("198.51.100.42")],
                techniques=[_t("T1078")],
                hours_ago=2,
            ),
            _alert(
                source_alert_id="SA-TP03b",
                title="Atypical privileged role assumption",
                severity="medium",
                entities=[_account("administrator@contoso.com")],
                techniques=[_t("T1548", "Abuse Elevation Control Mechanism")],
                hours_ago=1.5,
            ),
        ],
        "expected_label": "true_positive",
        "expected_priority": {"P1", "P2"},
        "expected_techniques": {"T1078"},
        "analyst_notes": "Correlated privileged-account anomalies — escalation expected.",
    },
    # 4. Malware download + execution on a business-critical host.
    {
        "id": "tp-04-malware-download-and-exec",
        "category": "TP",
        "description": "Suspicious download + child-process exec on a critical fileserver.",
        "alerts": [
            _alert(
                source_alert_id="SA-TP04a",
                title="Suspicious binary downloaded",
                severity="high",
                entities=[_host("fs-payroll-01", critical=True)],
                indicators=[_hash("sha256", "a" * 64)],
                techniques=[_t("T1105", "Ingress Tool Transfer")],
                hours_ago=0.5,
            ),
            _alert(
                source_alert_id="SA-TP04b",
                title="Process executed downloaded binary",
                severity="high",
                entities=[_host("fs-payroll-01", critical=True)],
                techniques=[_t("T1059", "Command and Scripting Interpreter")],
                hours_ago=0.3,
            ),
        ],
        "expected_label": "true_positive",
        "expected_priority": {"P1"},
        "expected_techniques": {"T1059"},
        "analyst_notes": "Critical asset + malware sequence — must be P1.",
    },
    # 5. Suspicious OAuth consent grant to a third-party app.
    {
        "id": "tp-05-suspicious-oauth-consent",
        "category": "TP",
        "description": "User granted high-risk OAuth scopes to an unverified third-party app.",
        "alerts": [
            _alert(
                source_alert_id="SA-TP05",
                title="High-risk OAuth consent granted",
                severity="high",
                entities=[_identity("sales-rep@contoso.com")],
                techniques=[_t("T1528", "Steal Application Access Token")],
            ),
        ],
        "expected_label": "true_positive",
        "expected_priority": {"P1", "P2"},
        "expected_techniques": {"T1528"},
        "analyst_notes": "High severity from Sentinel — single alert, expect P2.",
    },
    # 6. Lateral movement: account touches a new critical host.
    {
        "id": "tp-06-lateral-movement-new-host",
        "category": "TP",
        "description": "User logged into three new hosts including a critical fileserver.",
        "alerts": [
            _alert(
                source_alert_id="SA-TP06a",
                title="New host logon (1)",
                severity="medium",
                entities=[_account("bob@contoso.com"), _host("ws-01")],
                techniques=[_t("T1021", "Remote Services")],
                hours_ago=1.2,
            ),
            _alert(
                source_alert_id="SA-TP06b",
                title="New host logon (2)",
                severity="medium",
                entities=[_account("bob@contoso.com"), _host("ws-02")],
                techniques=[_t("T1021")],
                hours_ago=1.0,
            ),
            _alert(
                source_alert_id="SA-TP06c",
                title="Logon to critical fileserver",
                severity="medium",
                entities=[_account("bob@contoso.com"), _host("fs-finance", critical=True)],
                techniques=[_t("T1021.002", "SMB/Windows Admin Shares")],
                hours_ago=0.8,
            ),
        ],
        "expected_label": "true_positive",
        "expected_priority": {"P1", "P2"},
        "expected_techniques": {"T1021"},
        "analyst_notes": "Multi-alert (≥3) + critical asset → blast-radius escalation.",
    },
    # 7. Exfil: anomalous outbound volume.
    {
        "id": "tp-07-exfil-anomalous-egress",
        "category": "TP",
        "description": "5 GB of outbound traffic from a sales account in 10 minutes to a new ASN.",
        "alerts": [
            _alert(
                source_alert_id="SA-TP07",
                title="Anomalous data egress detected",
                severity="high",
                entities=[_account("sales-lead@contoso.com")],
                indicators=[_ipv4("203.0.113.200")],
                techniques=[_t("T1041", "Exfiltration Over C2 Channel")],
            ),
        ],
        "expected_label": "true_positive",
        "expected_priority": {"P1", "P2"},
        "expected_techniques": {"T1041"},
        "analyst_notes": "High severity + external IP — escalation expected.",
    },
    # 8. Persistence via scheduled task on a critical host.
    {
        "id": "tp-08-persistence-scheduled-task",
        "category": "TP",
        "description": "Scheduled task creation followed by service install on critical host.",
        "alerts": [
            _alert(
                source_alert_id="SA-TP08a",
                title="Scheduled task created",
                severity="high",
                entities=[_host("dc-east-01", critical=True)],
                techniques=[_t("T1053.005", "Scheduled Task/Job: Scheduled Task")],
                hours_ago=1.0,
            ),
            _alert(
                source_alert_id="SA-TP08b",
                title="Service install detected",
                severity="medium",
                entities=[_host("dc-east-01", critical=True)],
                techniques=[_t("T1543", "Create or Modify System Process")],
                hours_ago=0.8,
            ),
        ],
        "expected_label": "true_positive",
        "expected_priority": {"P1"},
        "expected_techniques": {"T1053"},
        "analyst_notes": "Critical asset + persistence pattern — must be P1.",
    },
    # 9. AWS: IAM key created for an admin principal.
    {
        "id": "tp-09-persistence-iam-key-admin",
        "category": "TP",
        "description": "New IAM access key minted for the root-equivalent admin user.",
        "alerts": [
            _alert(
                source_alert_id="SA-TP09",
                title="CreateAccessKey for privileged user",
                severity="high",
                source="aws_securityhub",
                entities=[_identity("administrator", "AWS root admin")],
                techniques=[_t("T1098", "Account Manipulation")],
            ),
        ],
        "expected_label": "true_positive",
        "expected_priority": {"P1"},
        "expected_techniques": {"T1098"},
        "analyst_notes": "Privileged identity + persistence — must be P1.",
    },
    # 10. Privilege escalation.
    {
        "id": "tp-10-privilege-escalation",
        "category": "TP",
        "description": "User suddenly granted GlobalAdmin role outside normal admin workflow.",
        "alerts": [
            _alert(
                source_alert_id="SA-TP10a",
                title="GlobalAdmin role assigned",
                severity="high",
                entities=[_account("admin-jane@contoso.com")],
                techniques=[_t("T1098.003", "Additional Cloud Roles")],
                hours_ago=0.4,
            ),
            _alert(
                source_alert_id="SA-TP10b",
                title="Conditional access policy modified",
                severity="medium",
                entities=[_account("admin-jane@contoso.com")],
                techniques=[_t("T1556", "Modify Authentication Process")],
                hours_ago=0.3,
            ),
        ],
        "expected_label": "true_positive",
        "expected_priority": {"P1"},
        "expected_techniques": {"T1098"},
        "analyst_notes": "Admin marker + escalation pattern — must be P1.",
    },
    # 11. Suspicious encoded PowerShell.
    {
        "id": "tp-11-suspicious-powershell",
        "category": "TP",
        "description": "Encoded PowerShell execution from a child of Office process.",
        "alerts": [
            _alert(
                source_alert_id="SA-TP11",
                title="Encoded PowerShell from Office child process",
                severity="high",
                entities=[_host("ws-finance-12")],
                techniques=[_t("T1059.001", "PowerShell")],
            ),
        ],
        "expected_label": "true_positive",
        "expected_priority": {"P1", "P2"},
        "expected_techniques": {"T1059"},
        "analyst_notes": "High severity, single host — expect P2.",
    },
    # 12. Ransomware precursor: bulk rename + crypto library load.
    {
        "id": "tp-12-ransomware-precursor",
        "category": "TP",
        "description": "Rapid bulk file rename plus crypto library load on critical fileserver.",
        "alerts": [
            _alert(
                source_alert_id="SA-TP12a",
                title="Bulk file rename detected",
                severity="high",
                entities=[_host("fs-shared-01", critical=True)],
                techniques=[_t("T1486", "Data Encrypted for Impact")],
                hours_ago=0.4,
            ),
            _alert(
                source_alert_id="SA-TP12b",
                title="Crypto library load by unexpected process",
                severity="high",
                entities=[_host("fs-shared-01", critical=True)],
                techniques=[_t("T1486")],
                hours_ago=0.3,
            ),
            _alert(
                source_alert_id="SA-TP12c",
                title="Shadow copy deletion attempted",
                severity="high",
                entities=[_host("fs-shared-01", critical=True)],
                techniques=[_t("T1490", "Inhibit System Recovery")],
                hours_ago=0.2,
            ),
        ],
        "expected_label": "true_positive",
        "expected_priority": {"P1"},
        "expected_techniques": {"T1486"},
        "analyst_notes": "Three high-severity alerts + critical asset — definitely P1 critical.",
    },
    # 13. Brute force ending in successful sign-in (multi-alert).
    {
        "id": "tp-13-brute-force-then-success",
        "category": "TP",
        "description": "100+ failed sign-ins for an account, then one success from the same IP.",
        "alerts": [
            _alert(
                source_alert_id=f"SA-TP13-{i}",
                title="Failed sign-in",
                severity="medium",
                entities=[_account("operations@contoso.com")],
                indicators=[_ipv4("198.51.100.77")],
                techniques=[_t("T1110.001", "Password Guessing")],
                hours_ago=1.0 - 0.05 * i,
            )
            for i in range(5)
        ]
        + [
            _alert(
                source_alert_id="SA-TP13-success",
                title="Successful sign-in after burst of failures",
                severity="high",
                entities=[_account("operations@contoso.com")],
                indicators=[_ipv4("198.51.100.77")],
                techniques=[_t("T1078", "Valid Accounts")],
                hours_ago=0.6,
            )
        ],
        "expected_label": "true_positive",
        "expected_priority": {"P1", "P2"},
        "expected_techniques": {"T1110", "T1078"},
        "analyst_notes": "Many failures + success — multi-alert escalation.",
    },
    # 14. MFA fatigue then accept.
    {
        "id": "tp-14-mfa-fatigue-then-accept",
        "category": "TP",
        "description": "Repeated MFA prompts at unusual hours, eventually accepted.",
        "alerts": [
            _alert(
                source_alert_id=f"SA-TP14-{i}",
                title="MFA prompt at unusual hour",
                severity="high",
                entities=[_account("steve@contoso.com")],
                techniques=[_t("T1621", "Multi-Factor Authentication Request Generation")],
                hours_ago=1.2 - 0.1 * i,
            )
            for i in range(4)
        ],
        "expected_label": "true_positive",
        "expected_priority": {"P1", "P2"},
        "expected_techniques": {"T1621"},
        "analyst_notes": "High-severity multi-alert — escalation expected.",
    },
    # 15. Compromised service principal (cross-source corroboration).
    {
        "id": "tp-15-compromised-service-principal",
        "category": "TP",
        "description": "Service principal misbehaving across Sentinel + AWS.",
        "alerts": [
            _alert(
                source_alert_id="SA-TP15a",
                title="Service principal anomalous API calls",
                severity="high",
                source="azure_sentinel",
                entities=[_identity("sp-payments-prod")],
                techniques=[_t("T1078.004")],
                hours_ago=0.8,
            ),
            _alert(
                source_alert_id="SA-TP15b",
                title="Unusual S3 enumeration by federated identity",
                severity="high",
                source="aws_securityhub",
                entities=[_identity("sp-payments-prod")],
                techniques=[_t("T1530", "Data from Cloud Storage")],
                hours_ago=0.7,
            ),
        ],
        "expected_label": "true_positive",
        "expected_priority": {"P1", "P2"},
        "expected_techniques": {"T1078", "T1530"},
        "analyst_notes": "Multi-source corroboration — blast-radius escalation.",
    },
]


# ============= FALSE POSITIVES (10) ===========================================================

FP_CASES: list[dict] = [
    # 16. Legitimate traveller — country is in their baseline.
    {
        "id": "fp-16-legitimate-traveller",
        "category": "FP",
        "description": "Sales engineer signs in from Germany — already in baseline (traveller).",
        "alerts": [
            _alert(
                source_alert_id="SA-FP16",
                title="Sign-in from new location flagged",
                severity="medium",
                entities=[_account("alice@contoso.com")],
                indicators=[_ipv4("203.0.113.20")],
                techniques=[_t("T1078")],
            ),
        ],
        "baseline": _baseline(
            "account",
            "alice@contoso.com",
            countries={"US": 40.0, "DE": 18.0, "UK": 6.0},
            asns={"AS3320": 14.0, "AS15169": 30.0},
        ),
        "expected_label": "false_positive",
        "expected_priority": {"P3", "P4"},
        "expected_techniques": set(),
        "analyst_notes": "Country in baseline; deterministic deviation small; should NOT escalate.",
    },
    # 17. Admin doing legitimate bulk operation (known FP weakness of pure rules).
    {
        "id": "fp-17-admin-bulk-operation",
        "category": "FP",
        "description": "Domain admin runs a scheduled bulk user-provisioning in business hours.",
        "alerts": [
            _alert(
                source_alert_id="SA-FP17",
                title="Bulk user create",
                severity="medium",
                entities=[_account("admin-ops@contoso.com")],
                techniques=[_t("T1136", "Create Account")],
            ),
        ],
        "expected_label": "false_positive",
        "expected_priority": {"P3", "P4"},
        "expected_techniques": set(),
        "analyst_notes": (
            "EXPECTED DETERMINISTIC MISCLASSIFICATION: privileged-identity rule escalates this."
            " LLM enrichment + feedback loop are designed for exactly this."
        ),
    },
    # 18. Scheduled internal vulnerability scanner.
    {
        "id": "fp-18-scheduled-scanner",
        "category": "FP",
        "description": "Tenable scanner runs nightly, port-scan alerts on a non-critical host.",
        "alerts": [
            _alert(
                source_alert_id="SA-FP18",
                title="Port scan detected",
                severity="low",
                entities=[_host("scanner-internal-1")],
                indicators=[_ipv4("10.10.0.5")],  # private — won't trigger external IP rule
                techniques=[_t("T1046", "Network Service Discovery")],
            ),
        ],
        "expected_label": "false_positive",
        "expected_priority": {"P3", "P4"},
        "expected_techniques": set(),
        "analyst_notes": "Low severity, private IP, no privileged — should be P4.",
    },
    # 19. Vendor SSO from a familiar partner ASN.
    {
        "id": "fp-19-vendor-sso",
        "category": "FP",
        "description": "Known auditor sign-in from PartnerCorp via federated SSO.",
        "alerts": [
            _alert(
                source_alert_id="SA-FP19",
                title="Sign-in from federated partner",
                severity="medium",
                entities=[_identity("auditor@partner.com")],
                techniques=[_t("T1078.001", "Default Accounts")],
            ),
        ],
        "baseline": _baseline(
            "identity",
            "auditor@partner.com",
            countries={"US": 12.0},
            asns={"AS-PARTNER": 12.0},
        ),
        "expected_label": "false_positive",
        "expected_priority": {"P3", "P4"},
        "expected_techniques": set(),
        "analyst_notes": "Known vendor in baseline; severity medium without escalation.",
    },
    # 20. Dev/test VM traffic.
    {
        "id": "fp-20-dev-test-traffic",
        "category": "FP",
        "description": "Engineer's dev VM performing scripted security tests against itself.",
        "alerts": [
            _alert(
                source_alert_id="SA-FP20",
                title="Suspicious local activity on dev host",
                severity="low",
                entities=[_host("dev-vm-eng-7")],
                techniques=[_t("T1059")],
            ),
        ],
        "expected_label": "false_positive",
        "expected_priority": {"P3", "P4"},
        "expected_techniques": set(),
        "analyst_notes": "Low severity dev host — should be P4.",
    },
    # 21. Routine password change.
    {
        "id": "fp-21-routine-password-change",
        "category": "FP",
        "description": "User changed their password from a known device during office hours.",
        "alerts": [
            _alert(
                source_alert_id="SA-FP21",
                title="Password change",
                severity="informational",
                entities=[_account("charlie@contoso.com")],
                techniques=[_t("T1098")],
            ),
        ],
        "expected_label": "false_positive",
        "expected_priority": {"P4"},
        "expected_techniques": set(),
        "analyst_notes": "Informational severity → no scoring rule fires → P4.",
    },
    # 22. Expected OAuth renewal for a known internal app.
    {
        "id": "fp-22-expected-oauth-renewal",
        "category": "FP",
        "description": "Existing internal SaaS reauthorises its existing scopes (no new scopes).",
        "alerts": [
            _alert(
                source_alert_id="SA-FP22",
                title="OAuth consent refreshed",
                severity="low",
                entities=[_identity("internal-bi@contoso.com")],
                techniques=[_t("T1098")],
            ),
        ],
        "expected_label": "false_positive",
        "expected_priority": {"P3", "P4"},
        "expected_techniques": set(),
        "analyst_notes": "Low severity, no privileged marker — should be P4.",
    },
    # 23. Routine admin login from a baselined country (deterministic-FP weakness).
    {
        "id": "fp-23-routine-admin-login-known-country",
        "category": "FP",
        "description": "Admin signs in from their normal country at their normal hour.",
        "alerts": [
            _alert(
                source_alert_id="SA-FP23",
                title="Admin sign-in",
                severity="low",
                entities=[_account("admin-sara@contoso.com")],
            ),
        ],
        "baseline": _baseline(
            "account",
            "admin-sara@contoso.com",
            countries={"US": 80.0},
            hours={"9": 25.0, "10": 22.0},
        ),
        "expected_label": "false_positive",
        "expected_priority": {"P3", "P4"},
        "expected_techniques": set(),
        "analyst_notes": (
            "EXPECTED DETERMINISTIC MISCLASSIFICATION: admin marker triggers blast-radius escal."
            " from a low-severity sign-in. Again, the case the LLM enrichment + feedback exist for."
        ),
    },
    # 24. Shared inbox / service account polling.
    {
        "id": "fp-24-shared-inbox-polling",
        "category": "FP",
        "description": "A monitoring service polls a shared inbox at its expected rate.",
        "alerts": [
            _alert(
                source_alert_id="SA-FP24",
                title="Repeated authentication for shared inbox",
                severity="low",
                entities=[_identity("svc-helpdesk-inbox")],
            ),
        ],
        "expected_label": "false_positive",
        "expected_priority": {"P3", "P4"},
        "expected_techniques": set(),
        "analyst_notes": "Low severity, no privileged marker — should be P4.",
    },
    # 25. Routine backup traffic.
    {
        "id": "fp-25-routine-backup-traffic",
        "category": "FP",
        "description": "Backup agent moves data on its scheduled window.",
        "alerts": [
            _alert(
                source_alert_id="SA-FP25",
                title="Large data transfer (scheduled backup)",
                severity="low",
                entities=[_host("backup-orch-01")],
            ),
        ],
        "expected_label": "false_positive",
        "expected_priority": {"P3", "P4"},
        "expected_techniques": set(),
        "analyst_notes": "Low severity, no privileged marker, no critical asset — should be P4.",
    },
]


# ============= UNCERTAIN (5) ===================================================================

UNCERTAIN_CASES: list[dict] = [
    # 26. Cold start: a brand-new user signing in for the first time.
    {
        "id": "un-26-cold-start-first-sign-in",
        "category": "uncertain",
        "description": "Brand-new account, no baseline yet, single medium-severity sign-in alert.",
        "alerts": [
            _alert(
                source_alert_id="SA-UN26",
                title="Sign-in from new account, unfamiliar location",
                severity="medium",
                entities=[_account("new-hire@contoso.com")],
                indicators=[_ipv4("198.51.100.50")],
                techniques=[_t("T1078")],
            ),
        ],
        "expected_label": "uncertain",
        "expected_priority": {"P3"},
        "expected_techniques": set(),
        "analyst_notes": "No baseline, single signal — should be 'needs review', not escalated.",
    },
    # 27. Sign-in from a neighbouring country.
    {
        "id": "un-27-geo-drift",
        "category": "uncertain",
        "description": "Account normally in US; one sign-in from Canada (geographic drift).",
        "alerts": [
            _alert(
                source_alert_id="SA-UN27",
                title="Sign-in from new country (drift)",
                severity="medium",
                entities=[_account("rachel@contoso.com")],
            ),
        ],
        "baseline": _baseline("account", "rachel@contoso.com", countries={"US": 50.0}),
        "expected_label": "uncertain",
        "expected_priority": {"P3"},
        "expected_techniques": set(),
        "analyst_notes": "Novel but plausible — analyst review.",
    },
    # 28. Unknown hash, no execution.
    {
        "id": "un-28-partial-indicator-unknown-hash",
        "category": "uncertain",
        "description": "Unknown file hash detected on a host but no execution observed.",
        "alerts": [
            _alert(
                source_alert_id="SA-UN28",
                title="Unknown file hash observed",
                severity="medium",
                entities=[_host("ws-cust-12")],
                indicators=[_hash("sha256", "b" * 64)],
            ),
        ],
        "expected_label": "uncertain",
        "expected_priority": {"P3"},
        "expected_techniques": set(),
        "analyst_notes": "Indicator without execution — uncertain.",
    },
    # 29. Weak anomaly: slight deviation, no clear malice.
    {
        "id": "un-29-weak-anomaly-signal",
        "category": "uncertain",
        "description": "Slight off-hours activity for a user with sparse baseline.",
        "alerts": [
            _alert(
                source_alert_id="SA-UN29",
                title="Off-hours activity",
                severity="low",
                entities=[_account("trent@contoso.com")],
            ),
        ],
        "baseline": _baseline("account", "trent@contoso.com", hours={"9": 5.0, "14": 6.0}),
        "expected_label": "uncertain",
        "expected_priority": {"P3", "P4"},
        "expected_techniques": set(),
        "analyst_notes": "Low severity + sparse baseline — uncertain, not high-risk.",
    },
    # 30. User adopts a new SaaS app for the first time.
    {
        "id": "un-30-novel-app-usage",
        "category": "uncertain",
        "description": "User accesses a SaaS app they have never used before.",
        "alerts": [
            _alert(
                source_alert_id="SA-UN30",
                title="New service in user history",
                severity="informational",
                entities=[_identity("pat@contoso.com")],
            ),
        ],
        "baseline": _baseline("identity", "pat@contoso.com", services={"GitHub": 30.0}),
        "expected_label": "uncertain",
        "expected_priority": {"P4"},
        "expected_techniques": set(),
        "analyst_notes": "Informational severity — should be P4, certainly not escalated.",
    },
]


CASES: list[dict] = TP_CASES + FP_CASES + UNCERTAIN_CASES


def summary() -> dict[str, int]:
    return {
        "total": len(CASES),
        "TP": sum(1 for c in CASES if c["category"] == "TP"),
        "FP": sum(1 for c in CASES if c["category"] == "FP"),
        "uncertain": sum(1 for c in CASES if c["category"] == "uncertain"),
    }
