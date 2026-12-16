from __future__ import annotations

from enum import Enum
from typing import Any

from .audit import HMACAuditLog
from .logging_config import setup_security_logger


class SecurityEvent(str, Enum):
    LOGIN_SUCCESS = "AUTH_LOGIN_SUCCESS"
    LOGIN_FAILURE = "AUTH_LOGIN_FAILURE"
    LOGOUT = "AUTH_LOGOUT"
    ACCESS_DENIED = "RBAC_ACCESS_DENIED"
    ROLE_CHANGED = "RBAC_ROLE_CHANGED"
    QUEUE_OVERRIDE = "QUEUE_ADMIN_OVERRIDE"
    AUDIT_VERIFIED = "AUDIT_CHAIN_VERIFIED"
    AUDIT_TAMPER_ALERT = "AUDIT_CHAIN_TAMPER_ALERT"


class SecurityTracker:
    """Unified interface for logging security events and recording HMAC audit entries."""

    def __init__(self, audit_log: HMACAuditLog) -> None:
        self.audit_log = audit_log
        self.logger = setup_security_logger()

    def record(
        self,
        event: SecurityEvent | str,
        actor: str,
        outcome: str = "SUCCESS",
        details: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        event_name = event.value if isinstance(event, SecurityEvent) else str(event)
        entry = self.audit_log.append(
            event_type=event_name,
            actor=actor,
            outcome=outcome,
            details=details,
        )

        msg = f"event={event_name} actor={actor} outcome={outcome} details={details or {}}"
        if outcome.upper() in {"FAILURE", "DENIED", "ALERT"}:
            self.logger.warning(msg)
        else:
            self.logger.info(msg)

        return entry

    def run_integrity_check(self, actor: str = "SYSTEM") -> tuple[bool, str]:
        valid, message = self.audit_log.verify_chain()
        if valid:
            self.record(
                SecurityEvent.AUDIT_VERIFIED,
                actor=actor,
                outcome="SUCCESS",
                details={"message": message},
            )
        else:
            self.record(
                SecurityEvent.AUDIT_TAMPER_ALERT,
                actor=actor,
                outcome="ALERT",
                details={"reason": message},
            )
        return valid, message
