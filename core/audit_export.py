"""Serialize audit rows to CSV or JSON for the compliance export — streaming, secret-free.

The audit log is secret-free by construction (``record_audit`` only ever stores who/what/when +
metadata — never credentials, tokens, message bodies, or recipient addresses; CLAUDE.md §7), so
faithfully emitting it cannot leak secrets. These formatters only ever emit :data:`EXPORT_FIELDS`;
the internal row ``id`` used for keyset paging is deliberately dropped. Both are generators so the
route can stream an arbitrarily large export without buffering it in memory.
"""

from __future__ import annotations

import csv
import io
import json
from collections.abc import Iterable, Iterator

# The columns a client/auditor gets — and the ONLY columns. `detail` carries the action's
# outcome/metadata (already secret-free). The internal primary-key `id` is never exported.
EXPORT_FIELDS = ("occurred_at", "actor", "action", "target", "detail")

# A spreadsheet may run a cell beginning with one of these characters as a formula. The audit
# `target` can carry an UNTRUSTED alert id (CLAUDE.md §7), so `=cmd|'/c calc'!A1` must not reach
# a downloaded .csv raw. A leading single quote makes it literal text, never executed
# (OWASP CSV-injection guidance); normal values are unchanged.
_CSV_FORMULA_LEAD = "=+-@\t\r\n"


def _csv_safe(value: str) -> str:
    """Neutralise a leading spreadsheet-formula trigger (no-op for normal text)."""
    return f"'{value}" if value and value[0] in _CSV_FORMULA_LEAD else value


def _normalise(row: dict) -> dict:
    occurred = row.get("occurred_at")
    return {
        "occurred_at": occurred.isoformat() if occurred is not None else "",
        "actor": row.get("actor") or "",
        "action": row.get("action") or "",
        "target": row.get("target") if row.get("target") is not None else "",
        "detail": row.get("detail") if row.get("detail") is not None else {},
    }


def to_csv(rows: Iterable[dict]) -> Iterator[str]:
    """Stream the rows as CSV (header first). ``detail`` is a compact JSON string per cell so the
    structured metadata survives a spreadsheet round-trip; csv handles quoting/escaping."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)

    def drain() -> str:
        text = buffer.getvalue()
        buffer.seek(0)
        buffer.truncate(0)
        return text

    writer.writerow(EXPORT_FIELDS)
    yield drain()
    for row in rows:
        value = _normalise(row)
        writer.writerow(
            [
                value["occurred_at"],
                _csv_safe(value["actor"]),
                _csv_safe(value["action"]),
                _csv_safe(value["target"]),
                # `detail` is a JSON object string (always starts with `{`) — never a formula.
                json.dumps(value["detail"], sort_keys=True, separators=(",", ":")),
            ]
        )
        yield drain()


def to_json(rows: Iterable[dict]) -> Iterator[str]:
    """Stream the rows as a single valid JSON array of objects (keyed by :data:`EXPORT_FIELDS`)."""
    yield "["
    first = True
    for row in rows:
        chunk = json.dumps(_normalise(row), sort_keys=True)
        yield chunk if first else ("," + chunk)
        first = False
    yield "]"
