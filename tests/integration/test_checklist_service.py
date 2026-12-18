"""Integration tests for the FAT/SAT checklist service."""

from __future__ import annotations

import pytest

from afet.application.checklist_service import TEMPLATES, ChecklistService
from afet.domain.enums import ChecklistItemStatus, ChecklistStatus, ChecklistType
from afet.domain.validation import ValidationError


@pytest.fixture()
def checklist_service(session_factory, audit_logger):
    return ChecklistService(session_factory, audit_logger)


def test_create_checklist_with_template(checklist_service):
    checklist = checklist_service.create_checklist("FAT Machine 01", ChecklistType.FAT.value)
    assert checklist.id is not None
    assert checklist.status == ChecklistStatus.DRAFT.value
    items = checklist_service.list_items(checklist.id)
    assert len(items) == len(TEMPLATES[ChecklistType.FAT.value])
    assert items[0].item_id == "FAT-01"
    assert items[0].requires_evidence is True


def test_create_checklist_without_template(checklist_service):
    checklist = checklist_service.create_checklist("Empty", ChecklistType.SAT.value, with_template=False)
    assert checklist_service.list_items(checklist.id) == []


def test_create_checklist_requires_name(checklist_service):
    with pytest.raises(ValidationError):
        checklist_service.create_checklist("   ")


def test_create_checklist_rejects_invalid_type(checklist_service):
    with pytest.raises(ValidationError):
        checklist_service.create_checklist("X", "Not a type")


def test_all_templates_have_items():
    for checklist_type in ChecklistType:
        assert TEMPLATES[checklist_type.value], f"Template missing for {checklist_type.value}"


def test_set_item_result_pass(checklist_service):
    checklist = checklist_service.create_checklist("FAT", ChecklistType.FAT.value)
    item = checklist_service.list_items(checklist.id)[0]
    updated = checklist_service.set_item_result(
        item.id, ChecklistItemStatus.PASS.value, actual_result="24.1 V", evidence_path="evidence/psu.jpg"
    )
    assert updated.status == ChecklistItemStatus.PASS.value
    assert updated.tested_at is not None
    refreshed = checklist_service.get_checklist(checklist.id)
    assert refreshed.status == ChecklistStatus.IN_PROGRESS.value


def test_pass_requires_evidence_when_item_demands_it(checklist_service):
    checklist = checklist_service.create_checklist("FAT", ChecklistType.FAT.value)
    item = checklist_service.list_items(checklist.id)[0]  # FAT-01 requires evidence
    with pytest.raises(ValidationError):
        checklist_service.set_item_result(item.id, ChecklistItemStatus.PASS.value, actual_result="ok")


def test_pass_allowed_without_evidence_when_not_required(checklist_service):
    checklist = checklist_service.create_checklist("FAT", ChecklistType.FAT.value)
    item = next(i for i in checklist_service.list_items(checklist.id) if not i.requires_evidence)
    updated = checklist_service.set_item_result(item.id, ChecklistItemStatus.PASS.value)
    assert updated.status == ChecklistItemStatus.PASS.value


def test_waived_requires_comment(checklist_service):
    checklist = checklist_service.create_checklist("FAT", ChecklistType.FAT.value)
    item = checklist_service.list_items(checklist.id)[0]
    with pytest.raises(ValidationError):
        checklist_service.set_item_result(item.id, ChecklistItemStatus.WAIVED.value)
    updated = checklist_service.set_item_result(
        item.id, ChecklistItemStatus.WAIVED.value, comment="Customer agreed to defer"
    )
    assert updated.status == ChecklistItemStatus.WAIVED.value


def test_set_item_result_rejects_invalid_status(checklist_service):
    checklist = checklist_service.create_checklist("FAT", ChecklistType.FAT.value)
    item = checklist_service.list_items(checklist.id)[0]
    with pytest.raises(ValidationError):
        checklist_service.set_item_result(item.id, "MAYBE")


def test_set_item_result_rejects_unknown_item(checklist_service):
    with pytest.raises(ValidationError):
        checklist_service.set_item_result(9999, ChecklistItemStatus.PASS.value)


def test_sign_off_requires_all_items_resolved(checklist_service):
    checklist = checklist_service.create_checklist("FAT", ChecklistType.FAT.value)
    with pytest.raises(ValidationError):
        checklist_service.sign_off(checklist.id, "Engineer A")


def test_sign_off_after_all_items_resolved(checklist_service):
    checklist = checklist_service.create_checklist("FAT", ChecklistType.FAT.value)
    for item in checklist_service.list_items(checklist.id):
        checklist_service.set_item_result(
            item.id,
            ChecklistItemStatus.PASS.value,
            evidence_path="evidence/file.jpg" if item.requires_evidence else "",
        )
    signed = checklist_service.sign_off(checklist.id, "Engineer A")
    assert signed.status == ChecklistStatus.SIGNED_OFF.value
    assert signed.signed_off_by == "Engineer A"
    assert signed.signed_off_at is not None


def test_sign_off_requires_name(checklist_service):
    checklist = checklist_service.create_checklist("FAT", ChecklistType.FAT.value)
    with pytest.raises(ValidationError):
        checklist_service.sign_off(checklist.id, "   ")


def test_summary_counts(checklist_service):
    checklist = checklist_service.create_checklist("FAT", ChecklistType.FAT.value)
    items = checklist_service.list_items(checklist.id)
    checklist_service.set_item_result(items[0].id, ChecklistItemStatus.PASS.value, evidence_path="e.jpg")
    checklist_service.set_item_result(items[1].id, ChecklistItemStatus.FAIL.value)
    counts = checklist_service.summary(checklist.id)
    assert counts[ChecklistItemStatus.PASS.value] == 1
    assert counts[ChecklistItemStatus.FAIL.value] == 1
    assert counts[ChecklistItemStatus.NOT_TESTED.value] == len(items) - 2


def test_search_and_filter(checklist_service):
    checklist_service.create_checklist("FAT Line 1", ChecklistType.FAT.value)
    checklist_service.create_checklist("SAT Line 1", ChecklistType.SAT.value)
    assert len(checklist_service.list_checklists(text="FAT")) == 1
    assert len(checklist_service.list_checklists(checklist_type=ChecklistType.SAT.value)) == 1
    assert len(checklist_service.list_checklists()) == 2


def test_delete_checklist_cascades_items(checklist_service):
    checklist = checklist_service.create_checklist("FAT", ChecklistType.FAT.value)
    checklist_service.delete_checklist(checklist.id)
    assert checklist_service.list_checklists() == []
    assert checklist_service.list_items(checklist.id) == []


def test_add_custom_item(checklist_service):
    checklist = checklist_service.create_checklist("FAT", ChecklistType.FAT.value, with_template=False)
    item = checklist_service.add_item(checklist.id, "CUS-01", "Custom check", "Passes", requires_evidence=False)
    assert item.id is not None
    assert len(checklist_service.list_items(checklist.id)) == 1


def test_writes_audit_log(checklist_service, service):
    checklist = checklist_service.create_checklist("FAT", ChecklistType.FAT.value)
    logs = service.recent_audit_logs()
    assert any(log.action == "CREATE" and log.entity_type == "Checklist" for log in logs)


def test_signed_off_checklist_is_immutable(checklist_service):
    checklist = checklist_service.create_checklist("FAT", ChecklistType.FAT.value)
    for item in checklist_service.list_items(checklist.id):
        checklist_service.set_item_result(
            item.id,
            ChecklistItemStatus.PASS.value,
            evidence_path="evidence/file.jpg" if item.requires_evidence else "",
        )
    checklist_service.sign_off(checklist.id, "Engineer A")
    first = checklist_service.list_items(checklist.id)[0]
    with pytest.raises(ValidationError):
        checklist_service.set_item_result(first.id, ChecklistItemStatus.FAIL.value)
    with pytest.raises(ValidationError):
        checklist_service.add_item(checklist.id, "NEW-01", "Late addition")


def test_re_sign_off_rejected(checklist_service):
    checklist = checklist_service.create_checklist("FAT", ChecklistType.FAT.value)
    for item in checklist_service.list_items(checklist.id):
        checklist_service.set_item_result(
            item.id,
            ChecklistItemStatus.PASS.value,
            evidence_path="evidence/file.jpg" if item.requires_evidence else "",
        )
    checklist_service.sign_off(checklist.id, "Engineer A")
    with pytest.raises(ValidationError):
        checklist_service.sign_off(checklist.id, "Engineer B")


def test_completed_state_when_all_items_resolved(checklist_service):
    checklist = checklist_service.create_checklist("FAT", ChecklistType.FAT.value)
    for item in checklist_service.list_items(checklist.id):
        checklist_service.set_item_result(
            item.id,
            ChecklistItemStatus.PASS.value,
            evidence_path="evidence/file.jpg" if item.requires_evidence else "",
        )
    refreshed = checklist_service.get_checklist(checklist.id)
    assert refreshed.status == ChecklistStatus.COMPLETED.value


def test_duplicate_item_id_rejected(checklist_service):
    checklist = checklist_service.create_checklist("FAT", ChecklistType.FAT.value, with_template=False)
    checklist_service.add_item(checklist.id, "X-01", "First")
    with pytest.raises(ValidationError):
        checklist_service.add_item(checklist.id, "X-01", "Duplicate")
