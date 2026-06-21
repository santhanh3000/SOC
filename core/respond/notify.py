"""Immediate, transparent notification of an autonomous action (Phase 9 §6).

The client is never surprised: every autonomous action fires a notification stating what was
detected, what OwlSOC did, why (verdict + confidence + evidence), the blast radius, and the undo
link. This module produces the structured ``Notification`` and emits it via an injectable sink
(default: log + audit). Real channels (email/Slack/webhook) are connectors layered on this sink —
the structured content is the same regardless of channel.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass, field

from core.brand import PRODUCT_NAME
from core.respond.actions import ResponseAction

logger = logging.getLogger(__name__)

NotificationSink = Callable[["Notification"], None]


@dataclass(frozen=True)
class Notification:
    tenant_id: str
    case_id: str
    action_id: str
    action_type: str
    target: str
    what_happened: str  # plain-language: what OwlSOC did
    why: str  # the verdict + confidence + evidence basis
    blast_radius: str
    reversible: bool
    undo_path: str  # API path the client (or alert) uses to reverse it
    detail: dict = field(default_factory=dict)


def build_notification(action: ResponseAction, *, why: str) -> Notification:
    spec = action.spec()
    return Notification(
        tenant_id=action.tenant_id,
        case_id=str(action.case_id),
        action_id=str(action.id),
        action_type=action.type.value,
        target=action.target_entity,
        what_happened=(
            f"{PRODUCT_NAME} auto-executed {action.type.value} on {action.target_entity}."
        ),
        why=why,
        blast_radius=spec.blast_radius.value,
        reversible=spec.reversibility.value == "reversible",
        undo_path=f"/v1/actions/{action.id}/undo",
        detail={"result": action.result},
    )


def default_sink(notification: Notification) -> None:
    """Log the notification (and the caller also writes it to the immutable audit store)."""
    logger.warning(
        "AUTONOMOUS ACTION notify tenant=%s case=%s action=%s target=%s undo=%s",
        notification.tenant_id,
        notification.case_id,
        notification.action_type,
        notification.target,
        notification.undo_path,
    )
