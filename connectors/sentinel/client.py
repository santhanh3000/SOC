"""Read-only Azure Log Analytics client for the Sentinel connector.

Authenticates with an Azure AD app registration via the OAuth2 client-credentials flow and
queries the Log Analytics ``SecurityAlert`` table, where Microsoft Sentinel writes analytics-rule
alerts. This is strictly read-only: the app registration needs only a reader role
(Log Analytics Reader / Microsoft Sentinel Reader). No write/respond scope is ever requested
(CLAUDE.md §2, §7).
"""

from __future__ import annotations

import logging
import time
from typing import Any

import httpx

logger = logging.getLogger(__name__)

_AUTHORITY = "https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token"
_SCOPE = "https://api.loganalytics.io/.default"
_QUERY_URL = "https://api.loganalytics.io/v1/workspaces/{workspace}/query"
_MAX_RETRIES = 3


class SentinelAuthError(RuntimeError):
    """Raised when Azure AD authentication or authorization fails."""


class SentinelQueryError(RuntimeError):
    """Raised when a Log Analytics query fails after retries."""


class LogAnalyticsClient:
    """Minimal read-only client over the Log Analytics query API."""

    def __init__(
        self,
        *,
        tenant_id: str,
        client_id: str,
        client_secret: str,
        workspace_id: str,
        client: httpx.Client | None = None,
    ) -> None:
        self._tenant_id = tenant_id
        self._client_id = client_id
        self._client_secret = client_secret
        self._workspace_id = workspace_id
        self._http = client or httpx.Client(timeout=30.0)

    def _token(self) -> str:
        resp = self._http.post(
            _AUTHORITY.format(tenant=self._tenant_id),
            data={
                "grant_type": "client_credentials",
                "client_id": self._client_id,
                "client_secret": self._client_secret,
                "scope": _SCOPE,
            },
        )
        if resp.status_code != 200:
            # Never log the response body — it may echo credentials.
            raise SentinelAuthError(f"Azure AD token request failed (HTTP {resp.status_code}).")
        return resp.json()["access_token"]

    def query(self, kql: str) -> list[dict[str, Any]]:
        """Run a KQL query and return rows as dicts. Retries transient 429/5xx responses."""
        url = _QUERY_URL.format(workspace=self._workspace_id)
        token = self._token()
        last_error: str | None = None
        for attempt in range(1, _MAX_RETRIES + 1):
            resp = self._http.post(
                url,
                headers={"Authorization": f"Bearer {token}"},
                json={"query": kql},
            )
            if resp.status_code in (401, 403):
                raise SentinelAuthError(
                    f"Log Analytics query unauthorized (HTTP {resp.status_code}); "
                    "check the reader role assignment."
                )
            if resp.status_code == 429 or resp.status_code >= 500:
                retry_after = min(60, float(resp.headers.get("Retry-After", 2**attempt)))
                last_error = f"HTTP {resp.status_code}"
                logger.warning(
                    "Log Analytics throttled/unavailable (%s); retry %d/%d after %.0fs",
                    last_error,
                    attempt,
                    _MAX_RETRIES,
                    retry_after,
                )
                time.sleep(retry_after)
                continue
            if resp.status_code != 200:
                raise SentinelQueryError(f"Log Analytics query failed (HTTP {resp.status_code}).")
            return _rows_from_response(resp.json())
        raise SentinelQueryError(
            f"Log Analytics query failed after {_MAX_RETRIES} retries ({last_error})."
        )


def _rows_from_response(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Convert a Log Analytics query response into a list of row dicts."""
    tables = payload.get("tables") or []
    if not tables:
        return []
    table = tables[0]
    columns = [col["name"] for col in table.get("columns", [])]
    return [dict(zip(columns, row, strict=False)) for row in table.get("rows", [])]
