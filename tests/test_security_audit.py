from pathlib import Path

from linelift.security import HMACAuditLog, SecurityEvent, SecurityTracker


def test_hmac_chain_and_tamper_detection(tmp_path: Path) -> None:
    log_file = tmp_path / "audit.jsonl"
    audit = HMACAuditLog(log_file=log_file, secret_key="test-secret-key")
    tracker = SecurityTracker(audit_log=audit)

    tracker.record(SecurityEvent.LOGIN_SUCCESS, actor="admin@cspc.edu.ph")
    tracker.record(
        SecurityEvent.ACCESS_DENIED,
        actor="student@cspc.edu.ph",
        outcome="DENIED",
        details={"route": "/admin"},
    )

    valid, msg = audit.verify_chain()
    assert valid is True
    assert "Verified 2" in msg

    # Simulate tampering with the first line actor field
    content = log_file.read_text(encoding="utf-8")
    tampered = content.replace("admin@cspc.edu.ph", "attacker@cspc.edu.ph", 1)
    log_file.write_text(tampered, encoding="utf-8")

    valid_after, reason = audit.verify_chain()
    assert valid_after is False
    assert "Tampering detected" in reason
