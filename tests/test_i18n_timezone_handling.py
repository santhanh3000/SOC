"""Timezone, date-format and multi-script handling for a globally-deployed SOC (Phase 2).

OwlSOC ingests from tenants worldwide, but every replay fixture carries a clean `Z`-suffixed UTC
timestamp and an ASCII entity value, so the happy path is the only path exercised. These tests cover
the input shapes real tenants actually emit: timestamps with no offset, non-UTC offsets, vendor
formats `datetime.fromisoformat` rejects, and identities in non-Latin scripts and in decomposed
Unicode.

Tests marked `xfail(strict=True)` document defects that are live at the time of writing. They are
strict on purpose: when the corresponding fix lands, the test XPASSes, strict mode turns that into a
failure, and whoever applied the fix is told to delete the marker. Do not relax a marker to silence
it — either the defect is fixed (remove the marker) or it is not (leave it).

No Anthropic API calls, no database, no network. Fixtures load from `fixtures/i18n/`, which nothing
globs for replay (see `fixtures/i18n/README.md`).
"""

from __future__ import annotations

import copy
import json
import unicodedata
from datetime import UTC, datetime
from pathlib import Path

import pytest

from core.baseline.deviation import activity_from_alerts
from core.normalize.sentinel import SentinelNormalizer
from core.triage.engine import build_cases

I18N_DIR = Path(__file__).resolve().parent.parent / "fixtures" / "i18n"


def _load(name: str) -> dict:
    return json.loads((I18N_DIR / name).read_text(encoding="utf-8"))


def _normalize(raw: dict) -> object:
    return SentinelNormalizer().normalize(raw, tenant_id="tenant-i18n")


def _respin(
    base: dict,
    *,
    alert_id: str,
    when: str | None = None,
    account: str | None = None,
    ip: str | None = None,
    host: str | None = None,
) -> dict:
    """Clone a fixture, overriding the fields a given test varies."""
    raw = copy.deepcopy(base)
    raw["SystemAlertId"] = alert_id
    if when is not None:
        raw["TimeGenerated"] = when
        raw["StartTime"] = when
    entities = raw.get("Entities")
    was_json_string = isinstance(entities, str)
    if was_json_string:
        entities = json.loads(entities)
    for entity in entities or []:
        kind = (entity.get("Type") or "").lower()
        if kind == "account" and account is not None:
            entity["Name"] = account
            entity.pop("UPNSuffix", None)
        if kind == "ip" and ip is not None:
            entity["Address"] = ip
        if kind == "host" and host is not None:
            entity["HostName"] = host
    raw["Entities"] = json.dumps(entities) if was_json_string else entities
    return raw


# --- Date-format coverage ------------------------------------------------------------------------

# Formats these vendors genuinely emit, and whether the production parser
# (`core/normalize/sentinel.py:108`) accepts them. Recorded as the current contract so a future
# parser change has to update this table deliberately rather than by accident.
PARSES_AWARE = [
    pytest.param("2026-05-21T22:11:09Z", id="utc-z"),
    pytest.param("2026-05-21T22:11:09+09:00", id="tokyo-offset"),
    pytest.param("2026-05-21T22:11:09+05:30", id="india-half-hour-offset"),
    pytest.param("2026-05-21T22:11:09+0900", id="offset-without-colon"),
    pytest.param("2026-05-21 22:11:09Z", id="space-separator"),
    pytest.param("2026-05-21T22:11:09.1234567Z", id="azure-7-digit-fractional"),
]

REJECTED = [
    pytest.param("2026-05-21T22:11:09z", id="lowercase-z"),
    pytest.param("Thu, 21 May 2026 22:11:09 GMT", id="rfc-1123"),
    pytest.param("05/21/2026 22:11:09", id="us-slash-format"),
    pytest.param(" 2026-05-21T22:11:09Z ", id="surrounding-whitespace"),
    pytest.param(1779746269000, id="epoch-millis"),
]


@pytest.mark.parametrize("value", PARSES_AWARE)
def test_supported_timestamp_formats_yield_timezone_aware_values(value):
    raw = _respin(_load("sentinel_naive_timestamp.json"), alert_id="ts-ok", when=str(value))
    alert = _normalize(raw)
    assert alert.created_at is not None, f"{value!r} should parse"
    assert alert.created_at.tzinfo is not None, f"{value!r} parsed but is timezone-naive"


@pytest.mark.parametrize("value", REJECTED)
def test_unsupported_timestamp_formats_degrade_to_none_rather_than_raising(value):
    """Documents today's behaviour: the alert still ingests, but loses its source time.

    This is deliberate (ingestion must not be lost to one bad field), but it is silent: nothing
    records that the timestamp was unparseable, so the alert simply drops out of the timeline.
    """
    raw = _respin(_load("sentinel_naive_timestamp.json"), alert_id="ts-bad", when=str(value))
    alert = _normalize(raw)
    assert alert.created_at is None
    # The correlation fallback keeps it safe: received_at is always aware.
    assert alert.received_at.tzinfo is not None


def test_a_missing_offset_produces_a_naive_canonical_timestamp():
    """The root cause behind the two xfails below. Pinned so the fix is visible as a diff here."""
    alert = _normalize(_load("sentinel_naive_timestamp.json"))
    assert alert.created_at is not None
    assert alert.created_at.tzinfo is None  # <- flip to `is not None` when UTC coercion lands


def test_non_utc_offsets_are_preserved_rather_than_converted_to_utc():
    """CLAUDE.md §6 asks for one canonical shape; offsets are currently stored as received."""
    alert = _normalize(_load("sentinel_tokyo_offset.json"))
    assert alert.created_at.utcoffset().total_seconds() == 9 * 3600
    # Same instant, so comparisons against aware values are still correct.
    assert alert.created_at == datetime(2026, 5, 21, 13, 11, 9, tzinfo=UTC)


# --- Correlation must survive mixed timestamp awareness -----------------------------------------


@pytest.mark.xfail(
    strict=True,
    reason="Naive created_at raises TypeError in core/triage/correlate.py:71 (_within subtracts a "
    "naive from an aware datetime), aborting build_cases for the whole tenant before anything is "
    "persisted. Remove this marker once normalizers coerce to UTC.",
)
def test_a_naive_alert_does_not_abort_triage_for_the_whole_tenant():
    """One source that omits offsets must not take down the tenant's entire triage run.

    Both alerts share an IP indicator, so correlation reaches the time-window check.
    """
    base = _load("sentinel_naive_timestamp.json")
    aware = _normalize(_respin(base, alert_id="mix-aware", when="2026-05-21T22:11:09Z"))
    naive = _normalize(_respin(base, alert_id="mix-naive", when="2026-05-21T22:12:09"))
    cases = build_cases([aware, naive])
    assert len(cases) >= 1


@pytest.mark.xfail(
    strict=True,
    reason="activity_from_alerts calls .astimezone(UTC) on a possibly-naive datetime "
    "(core/baseline/deviation.py:78), which assumes the HOST timezone. Remove once coercion lands.",
)
def test_activity_hour_is_independent_of_the_host_timezone():
    """`hour` drives time-of-day anomaly scoring, so a host-dependent value is a detection bug."""
    base = _load("sentinel_naive_timestamp.json")
    naive = _normalize(_respin(base, alert_id="hour-naive", when="2026-05-21T22:11:09"))
    aware = _normalize(_respin(base, alert_id="hour-aware", when="2026-05-21T22:11:09Z"))
    assert activity_from_alerts([naive]).hour == activity_from_alerts([aware]).hour


# --- Multi-script identity handling --------------------------------------------------------------


def test_non_latin_entity_values_survive_normalisation_intact():
    """Cyrillic hostnames and accented accounts must not be mangled or dropped."""
    alert = _normalize(_load("sentinel_nfd_account.json"))
    values = {e.value for e in alert.entities}
    assert any("СЕРВЕР" in v for v in values), f"Cyrillic hostname lost: {values}"
    assert any("garc" in v for v in values), f"accented account lost: {values}"


def test_homoglyph_identities_stay_distinct_after_canonicalisation():
    """A Cyrillic-'a' lookalike must NOT fold into the Latin domain — that would hide an attack.

    Asserted at the canonicalisation level rather than the case level: two alerts that share no
    other signal would come out as two cases regardless, which would prove nothing about the
    homoglyph. Nothing currently *flags* the lookalike (that is detection content, not
    normalisation), but conflating the two would be actively harmful, so it is pinned here.
    """
    latin = "admin@paypal.com"
    cyrillic = "admin@p\u0430ypal.com"  # U+0430 CYRILLIC SMALL LETTER A
    assert latin != cyrillic
    # The canonical form used for correlation signals (core/triage/correlate.py:65-66).
    assert latin.strip().lower() != cyrillic.strip().lower()
    # And they must remain distinct under Unicode normalisation, which the NFC fix would add.
    assert unicodedata.normalize("NFC", latin) != unicodedata.normalize("NFC", cyrillic)


def test_two_alerts_sharing_only_a_homoglyph_account_are_not_correlated():
    """End-to-end companion: lookalike accounts, every other signal identical.

    Host and IP are shared, so the pair reaches the signal-intersection check and correlates on
    those. The point asserted is narrower: the homoglyph accounts contribute no shared signal, so
    the case's entity list keeps both spellings rather than merging them into one identity.
    """
    base = _load("sentinel_naive_timestamp.json")
    latin = _normalize(
        _respin(
            base,
            alert_id="h-latin",
            when="2026-05-21T22:11:09Z",
            account="admin@paypal.com",
            ip="10.0.0.9",
            host="WS-SHARED",
        )
    )
    cyrillic = _normalize(
        _respin(
            base,
            alert_id="h-cyr",
            when="2026-05-21T22:12:09Z",
            account="admin@p\u0430ypal.com",
            ip="10.0.0.9",
            host="WS-SHARED",
        )
    )
    cases = build_cases([latin, cyrillic])
    assert len(cases) == 1  # correlated via the shared host/IP, as expected
    accounts = {e.value for e in cases[0].entities if e.type.value == "account"}
    assert len(accounts) == 2, f"lookalike accounts were merged into one identity: {accounts}"


def test_the_same_account_in_nfc_and_nfd_canonicalises_identically():
    """Pins the root cause of the split below: canonicalisation is not Unicode-normalising."""
    user = "josé.garcía"
    nfc, nfd = unicodedata.normalize("NFC", user), unicodedata.normalize("NFD", user)
    assert nfc != nfd  # different byte sequences, same identity
    # What core/triage/correlate.py:65 does today:
    assert nfc.strip().lower() != nfd.strip().lower()  # <- becomes equal once NFC-folded


@pytest.mark.xfail(
    strict=True,
    reason="Entity canonicalisation (core/triage/correlate.py:65) applies .strip().lower() with no "
    "Unicode normalisation, so the same account in NFD (macOS / some directory services) and NFC "
    "(Active Directory) does not correlate. Remove once canonicalisation NFC-folds.",
)
def test_one_incident_is_not_split_by_the_unicode_form_of_the_account():
    """Same user, two sources — differing IP *and* host, so the account is the only shared signal.

    The fixture ships a shared Cyrillic host entity; if it is left identical the two alerts
    correlate via the host and mask the defect entirely. Vary every other signal.
    """
    base = _load("sentinel_nfd_account.json")
    user = "josé.garcía"
    nfc = _respin(
        base,
        alert_id="u-nfc",
        when="2026-05-21T22:11:09Z",
        account=unicodedata.normalize("NFC", user),
        ip="10.0.0.1",
        host="WS-ES-0001",
    )
    nfd = _respin(
        base,
        alert_id="u-nfd",
        when="2026-05-21T22:12:09Z",
        account=unicodedata.normalize("NFD", user),
        ip="10.0.0.2",
        host="WS-ES-0002",
    )
    cases = build_cases([_normalize(nfc), _normalize(nfd)])
    assert len(cases) == 1, "NFC and NFD spellings of one account were treated as two incidents"


def test_control_identical_accounts_with_different_ips_do_correlate():
    """Control: with IP and host both differing, an identical account still correlates the pair.

    Without this control, a split in the test above could be caused by the differing IP/host
    rather than by the Unicode form.
    """
    base = _load("sentinel_nfd_account.json")
    user = unicodedata.normalize("NFC", "josé.garcía")
    a = _respin(
        base,
        alert_id="c-1",
        when="2026-05-21T22:11:09Z",
        account=user,
        ip="10.0.0.1",
        host="WS-ES-0001",
    )
    b = _respin(
        base,
        alert_id="c-2",
        when="2026-05-21T22:12:09Z",
        account=user,
        ip="10.0.0.2",
        host="WS-ES-0002",
    )
    assert len(build_cases([_normalize(a), _normalize(b)])) == 1
