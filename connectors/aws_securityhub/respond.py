"""AWS WRITE connector (Phase 8) — separate, opt-in, least-privilege (CLAUDE.md §2, §7).

Distinct from the read-only Security Hub ingestion connector. Each action maps to the minimal IAM
action it needs (documented per type). It executes only after the executor has validated the
tenant's per-action write grant. In replay/test mode the action is simulated and flagged — no real
AWS call is ever made.
"""

from __future__ import annotations

from core.config import get_settings
from core.respond.actions import ActionType, ResponseAction

# Least-privilege IAM action per containment action (requested narrowly, not a broad write role).
_REQUIRED_PERMISSION = {
    ActionType.isolate_host: "ec2:ModifyInstanceAttribute (quarantine security group)",
    ActionType.block_ip: "ec2:CreateNetworkAclEntry (deny inbound)",
    ActionType.disable_user: "iam:UpdateLoginProfile / iam:DeleteAccessKey",
    ActionType.quarantine_file: "s3:PutObjectTagging (quarantine tag) — destructive workflow",
}


class AwsResponder:
    source = "aws_securityhub"
    supported = frozenset(_REQUIRED_PERMISSION)

    def __init__(self, *, live: bool = False) -> None:
        self._live = live

    @classmethod
    def from_settings(cls) -> AwsResponder:
        settings = get_settings()
        live = not settings.replay_mode and bool(settings.aws_client_role_arn)
        return cls(live=live)

    def supports(self, action_type: ActionType) -> bool:
        return action_type in self.supported

    def execute(self, action: ResponseAction) -> dict:
        if self._live:  # pragma: no cover - real AWS write path, never exercised in tests
            raise RuntimeError("live AWS response not enabled in this build")
        return {
            "simulated": True,
            "connector": self.source,
            "action": action.type.value,
            "target": action.target_entity,
            "reversible": action.reversible,
            "required_permission": _REQUIRED_PERMISSION[action.type],
            "undo": _undo(action) if action.reversible else None,
        }

    def undo(self, action: ResponseAction) -> dict:
        if self._live:  # pragma: no cover - real AWS write path, never exercised in tests
            raise RuntimeError("live AWS response not enabled in this build")
        return {"simulated": True, "connector": self.source, "undone": _undo(action)}


def _undo(action: ResponseAction) -> dict:
    inverse = {
        ActionType.isolate_host: "restore_security_group",
        ActionType.block_ip: "delete_network_acl_entry",
        ActionType.disable_user: "restore_login_profile",
    }
    return {"inverse": inverse.get(action.type, "unknown"), "target": action.target_entity}
