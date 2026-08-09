from astraos.security import PermissionManager, PermissionRequest, RiskLevel


def test_default_confirm_allows_low_denies_high():
    pm = PermissionManager()
    assert pm.check(PermissionRequest("shell", "run", RiskLevel.LOW)) is True
    assert pm.check(PermissionRequest("shell", "run", RiskLevel.HIGH)) is False


def test_explicit_allow_policy_overrides_confirm():
    pm = PermissionManager(confirm=lambda req: False)
    pm.allow("shell", "run")
    assert pm.check(PermissionRequest("shell", "run", RiskLevel.CRITICAL)) is True


def test_explicit_deny_policy_overrides_confirm():
    pm = PermissionManager(confirm=lambda req: True)
    pm.deny("shell", "run")
    assert pm.check(PermissionRequest("shell", "run", RiskLevel.LOW)) is False


def test_wildcard_action_policy_applies_to_all_actions():
    pm = PermissionManager(confirm=lambda req: False)
    pm.allow("shell")
    assert pm.check(PermissionRequest("shell", "delete", RiskLevel.CRITICAL)) is True


def test_require_raises_on_denial():
    import pytest

    pm = PermissionManager(confirm=lambda req: False)
    with pytest.raises(Exception):
        pm.require(PermissionRequest("shell", "run", RiskLevel.HIGH))


def test_audit_log_records_every_check():
    pm = PermissionManager()
    pm.check(PermissionRequest("shell", "run", RiskLevel.LOW))
    pm.check(PermissionRequest("shell", "run", RiskLevel.HIGH))
    entries = pm.audit_log.entries()
    assert len(entries) == 2
    assert entries[0].allowed is True
    assert entries[1].allowed is False
