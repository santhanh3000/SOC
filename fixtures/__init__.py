"""Replay-mode fixtures: canned canonical alerts for running the pipeline without creds.

Each JSON file under ``fixtures/alerts`` is a fully-formed canonical :class:`~core.schema.Alert`,
so the whole pipeline can run end-to-end on sample data with no real client credentials
(CLAUDE.md §4). Vendor-specific raw->canonical mapping is exercised by the connectors in Phase 1.
"""

from __future__ import annotations

import json
from pathlib import Path

from core.schema import Alert

FIXTURES_DIR = Path(__file__).resolve().parent
ALERTS_DIR = FIXTURES_DIR / "alerts"
SENTINEL_FIXTURES_DIR = FIXTURES_DIR / "sentinel"  # raw vendor payloads for replay mode
AWS_SECURITYHUB_FIXTURES_DIR = FIXTURES_DIR / "aws_securityhub"  # raw ASFF findings for replay
# Microsoft Defender asset inventory + exposure for replay mode (DASHBOARD-S2): raw device records
# under microsoft/assets and raw exposure/EASM records under microsoft/exposure.
MICROSOFT_FIXTURES_DIR = FIXTURES_DIR / "microsoft"


def load_alert_fixtures() -> list[Alert]:
    """Load every canned alert under ``fixtures/alerts`` as a validated :class:`Alert`."""
    return [
        Alert.model_validate(json.loads(path.read_text(encoding="utf-8")))
        for path in sorted(ALERTS_DIR.glob("*.json"))
    ]
