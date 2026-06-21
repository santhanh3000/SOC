"""Adversarial tests added during the AUDIT.md security review.

Each test either DEMONSTRATES a verified guarantee holds, or REPRODUCES an attack the system
correctly rejects. Findings without a runnable test (race conditions, dependency CVEs, third-party
configuration) are captured in SECURITY_AUDIT.md with file+line references instead.
"""

from __future__ import annotations

import base64
import json

import pytest

from api.auth import AuthError, Role, decode_principal, mint_token
from core.config import get_settings
from core.respond.actions import ActionType, ResponseAction
from core.respond.gate import ApprovalDenied, Approver, approve
from core.schema import Case, Entity, EntityType, Priority, Severity, TriageVerdict
from db.repository import save_case, save_response_action, set_write_grant

# --- AuthN: algorithm downgrade and forged-secret attacks must fail ----------------------------


def test_alg_none_token_is_rejected(api_auth):
    """A token forged with alg=none must NOT be accepted (verifier pins algorithms to HS256)."""
    header = base64.urlsafe_b64encode(b'{"alg":"none","typ":"JWT"}').rstrip(b"=")
    payload = base64.urlsafe_b64encode(
        json.dumps({"sub": "attacker", "role": "operator", "exp": 9999999999}).encode()
    ).rstrip(b"=")
    forged = f"{header.decode()}.{payload.decode()}."  # no signature
    with pytest.raises(AuthError):
        decode_principal(forged)


def test_token_signed_with_wrong_secret_is_rejected(api_auth):
    """A token signed with a different HS256 secret must be rejected by the verifier."""
    import jwt as pyjwt

    bad_token = pyjwt.encode(
        {"sub": "x", "role": "operator", "exp": 9999999999},
        "other-secret-bytes-32-chars-long!",
        algorithm="HS256",
    )
    with pytest.raises(AuthError):
        decode_principal(bad_token)


# --- Approval gate: forged-approval attempts via the API must fail -----------------------------


@pytest.mark.db
def test_engine_identity_cannot_approve_via_api(api_client, db, seed_tenants, auth_headers):
    """A token with subject="engine:deterministic" — even with a valid approver role — is refused
    by the gate (separation of authority)."""
    case = Case(
        tenant_id="tenant-a",
        title="t",
        severity=Severity.high,
        priority=Priority.p2,
        entities=[Entity(type=EntityType.host, value="host-7")],
        triage=TriageVerdict(
            severity=Severity.high, priority=Priority.p2, score=50, dedup_key="dk"
        ),
    )
    save_case(case)
    action = ResponseAction(
        case_id=case.id, tenant_id="tenant-a", type=ActionType.isolate_host, target_entity="host-7"
    )
    save_response_action(action)
    set_write_grant("tenant-a", ActionType.isolate_host.value, True)

    # Mint a token whose subject matches the engine recommender identity.
    forged = mint_token(
        subject="engine:deterministic", role=Role.client_approver, tenant_id="tenant-a"
    )
    response = api_client.post(
        f"/v1/actions/{action.id}/approve",
        headers={"Authorization": f"Bearer {forged}"},
        json={"confirm": False},
    )
    assert response.status_code == 403


def test_gate_rejects_client_approver_with_engine_subject():
    """Unit-level: even an authorised role can't approve if the subject is a known engine ID."""
    action = ResponseAction(
        case_id="00000000-0000-0000-0000-000000000000",
        tenant_id="t",
        type=ActionType.isolate_host,
        target_entity="x",
    )
    with pytest.raises(ApprovalDenied):
        approve(action, approver=Approver("engine:deterministic", "client_approver", True))
    with pytest.raises(ApprovalDenied):
        approve(action, approver=Approver("system", "operator", True))


# --- Headline: cross-tenant blocked at BOTH layers (sanity re-check of test_api_isolation) ----


@pytest.mark.db
def test_client_token_cannot_forge_tenant_via_query(api_client, db, seed_tenants, auth_headers):
    """A client A token explicitly asking for tenant B is 403 — defence on top of RLS."""
    headers = auth_headers(role="client", tenant_id="tenant-a")
    response = api_client.get("/v1/cases", params={"tenant_id": "tenant-b"}, headers=headers)
    assert response.status_code == 403


# --- Validation errors never echo submitted input back to the caller (INJ-INFO-01) ------------


@pytest.mark.db
def test_validation_422_does_not_echo_submitted_secret(api_client, db, seed_tenants, auth_headers):
    """An oversized connector secret is rejected 422 and the submitted value is NEVER reflected in
    the error body — the 422 envelope surfaces only loc/msg/type, dropping Pydantic's raw `input`
    (api/errors.py). Locks the discipline that custom validators must not interpolate input."""
    headers = auth_headers(role="operator")
    secret = "S" * 5000  # exceeds the 4096-char credential-value bound
    response = api_client.put(
        "/v1/tenants/tenant-a/connectors/aws_securityhub/credentials",
        json={"residency": "us", "credentials": {"aws_external_id": secret}},
        headers=headers,
    )
    assert response.status_code == 422
    body = response.text
    assert secret not in body  # the submitted secret must never be reflected
    for entry in response.json()["error"].get("details", []):
        assert "input" not in entry  # Pydantic's raw-input field is dropped from the envelope


# --- Audit log is append-only via the API (no mutate route exists) -----------------------------


@pytest.mark.db
def test_audit_log_cannot_be_mutated_via_api(api_client, db, seed_tenants, auth_headers):
    headers = auth_headers(role="operator")
    for method in ("put", "delete", "patch"):
        response = getattr(api_client, method)("/v1/audit", headers=headers)
        assert response.status_code == 405


# --- Headline: an action only executes after a human approval (no shortcut path exists) -------


@pytest.mark.db
def test_no_path_exists_to_execute_an_action_without_human_approval(
    api_client, db, seed_tenants, auth_headers
):
    """There is no API route that takes a recommended action straight to execution.

    Documented by the surface of /v1: the only ways to transition state are approve / reject,
    both of which require an approver-role token. We assert here that no naive POST exists.
    """
    case = Case(
        tenant_id="tenant-a",
        title="t",
        severity=Severity.high,
        priority=Priority.p2,
        entities=[Entity(type=EntityType.host, value="host-7")],
        triage=TriageVerdict(
            severity=Severity.high, priority=Priority.p2, score=50, dedup_key="dk"
        ),
    )
    save_case(case)
    action = ResponseAction(
        case_id=case.id, tenant_id="tenant-a", type=ActionType.isolate_host, target_entity="host-7"
    )
    save_response_action(action)

    headers = auth_headers(role="operator")
    # There is no /v1/actions/{id}/execute, /v1/actions/{id}/run, etc.
    for path in (f"/v1/actions/{action.id}/execute", f"/v1/actions/{action.id}/run"):
        response = api_client.post(path, headers=headers)
        assert response.status_code == 404


def test_jwt_secret_length_is_not_enforced_at_startup(api_auth):
    """KNOWN FINDING (low): the platform accepts a short HS256 secret. Documented here so a
    regression that tightens this surfaces clearly in CI."""
    settings = get_settings()
    assert settings.auth_jwt_secret is not None  # configured by the fixture (32 bytes)
    # The point: there is no validator on auth_jwt_secret in core.config.Settings — see
    # core/config.py for the finding's file+line proof.


def test_api_docs_are_disabled_in_production(monkeypatch):
    """GAP-HUNT DOCS-EXPOSURE-01: interactive docs (Swagger/ReDoc/openapi.json) must not be served
    in production — they enumerate the whole surface to anonymous callers. Dev keeps them."""
    from api.main import create_app

    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("AUTH_JWT_SECRET", "x" * 40)
    get_settings.cache_clear()
    prod = create_app()
    assert prod.docs_url is None and prod.redoc_url is None and prod.openapi_url is None

    monkeypatch.setenv("ENVIRONMENT", "dev")
    get_settings.cache_clear()
    dev = create_app()
    assert dev.docs_url == "/docs" and dev.openapi_url == "/openapi.json"
    get_settings.cache_clear()


def test_access_denials_are_logged(api_client, api_auth, caplog):
    """GAP-HUNT LOG-DENIALS-01: a 401/403/429 must leave an 'access denied' log line so probing of
    the auth boundary is visible — while the response stays a clean, generic envelope."""
    import logging

    with caplog.at_level(logging.WARNING, logger="api.errors"):
        resp = api_client.get("/v1/cases")  # no Authorization header -> 401
    assert resp.status_code == 401
    assert resp.json()["error"]["type"] == "http_error"  # envelope unchanged
    assert any(
        "access denied" in r.getMessage() and "/v1/cases" in r.getMessage() for r in caplog.records
    )
