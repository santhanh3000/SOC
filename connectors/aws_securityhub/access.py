"""Cross-account, read-only access to AWS Security Hub findings.

Authenticates via STS AssumeRole into the *client's* account using an **external ID** — the
standard third-party access pattern that defeats the confused-deputy problem. Our platform holds
its own IAM principal (resolved from the default boto3 credential chain); the client creates a
role that trusts that principal and grants read-only Security Hub access. We assume the role per
fetch and use only the resulting short-lived credentials — no long-lived client keys are ever
stored (CLAUDE.md §2, §7).

Client-side setup to document for onboarding:

* Trust policy on the client role (gated by the external ID)::

    {
      "Effect": "Allow",
      "Principal": {"AWS": "arn:aws:iam::<OUR_ACCOUNT_ID>:role/<OUR_PRINCIPAL>"},
      "Action": "sts:AssumeRole",
      "Condition": {"StringEquals": {"sts:ExternalId": "<EXTERNAL_ID>"}}
    }

* Permissions on the client role: the AWS managed policy ``AWSSecurityHubReadOnlyAccess``
  (read-only). We never request write/respond permissions.
"""

from __future__ import annotations

import logging
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any, Protocol

logger = logging.getLogger(__name__)

_SESSION_NAME = "aisoc-securityhub-read"


class SecurityHubAccess(Protocol):
    """Yields raw ASFF findings. Implemented by boto3 in prod, by fakes in tests."""

    def get_findings(self, *, since: datetime | None) -> Iterator[dict[str, Any]]: ...


def build_findings_filter(since: datetime | None) -> dict[str, Any]:
    """Build an ASFF filter for GetFindings: active findings, optionally updated since ``since``."""
    filters: dict[str, Any] = {"RecordState": [{"Value": "ACTIVE", "Comparison": "EQUALS"}]}
    if since is not None:
        filters["UpdatedAt"] = [
            {"Start": since.astimezone(UTC).isoformat(), "End": datetime.now(UTC).isoformat()}
        ]
    return filters


class Boto3SecurityHubAccess:
    """Real access: assume the client role per fetch, then page GetFindings across regions."""

    def __init__(self, *, role_arn: str, external_id: str, regions: list[str]) -> None:
        self._role_arn = role_arn
        self._external_id = external_id
        self._regions = regions

    def get_findings(self, *, since: datetime | None) -> Iterator[dict[str, Any]]:
        import boto3  # lazy import: the heavy SDK is only needed in live mode

        sts = boto3.client("sts")
        assumed = sts.assume_role(
            RoleArn=self._role_arn,
            RoleSessionName=_SESSION_NAME,
            ExternalId=self._external_id,
        )
        creds = assumed["Credentials"]
        filters = build_findings_filter(since)
        for region in self._regions:
            client = boto3.client(
                "securityhub",
                region_name=region,
                aws_access_key_id=creds["AccessKeyId"],
                aws_secret_access_key=creds["SecretAccessKey"],
                aws_session_token=creds["SessionToken"],
            )
            paginator = client.get_paginator("get_findings")
            for page in paginator.paginate(Filters=filters):
                yield from page.get("Findings", [])
