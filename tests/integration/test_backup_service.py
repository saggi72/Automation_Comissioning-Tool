"""Integration tests for the backup & version manager service."""

from __future__ import annotations

import pytest

from afet.application.backup_service import BackupService, sha256_file
from afet.domain.enums import BackupCategory
from afet.domain.validation import ValidationError


@pytest.fixture()
def backup_service(session_factory, audit_logger, tmp_path):
    return BackupService(session_factory, audit_logger, tmp_path / "backups")


def _write_file(tmp_path, name: str, content: str):
    path = tmp_path / name
    path.write_text(content, encoding="utf-8")
    return path


def test_create_backup(backup_service):
    backup = backup_service.create_backup("Main PLC program", BackupCategory.PLC_PROJECT.value)
    assert backup.id is not None
    assert backup.name == "Main PLC program"
    assert backup.category == "PLC Project"
    listed = backup_service.list_backups()
    assert [b.id for b in listed] == [backup.id]
    assert listed[0].name == "Main PLC program"


def test_create_backup_requires_name(backup_service):
    with pytest.raises(ValidationError):
        backup_service.create_backup("   ")


def test_create_backup_rejects_invalid_category(backup_service):
    with pytest.raises(ValidationError):
        backup_service.create_backup("X", "Not a category")


def test_import_version_copies_and_hashes(backup_service, tmp_path):
    backup = backup_service.create_backup("PLC program")
    source = _write_file(tmp_path, "program.txt", "line 1\nline 2\n")
    version = backup_service.import_version(backup.id, source, notes="initial", created_by="Engineer A")
    assert version.version_number == 1
    assert version.file_name == "program.txt"
    assert version.file_hash == sha256_file(source)
    assert version.file_size == source.stat().st_size
    assert version.created_by == "Engineer A"
    stored = backup_service.get_version(version.id)
    assert stored.file_path != str(source)
    assert "backups" in stored.file_path


def test_import_version_increments_number(backup_service, tmp_path):
    backup = backup_service.create_backup("PLC program")
    v1 = backup_service.import_version(backup.id, _write_file(tmp_path, "a.txt", "one"))
    v2 = backup_service.import_version(backup.id, _write_file(tmp_path, "b.txt", "two"))
    assert (v1.version_number, v2.version_number) == (1, 2)
    versions = backup_service.list_versions(backup.id)
    assert [v.version_number for v in versions] == [2, 1]


def test_import_version_rejects_missing_file(backup_service, tmp_path):
    backup = backup_service.create_backup("PLC program")
    with pytest.raises(ValidationError):
        backup_service.import_version(backup.id, tmp_path / "missing.txt")


def test_import_version_rejects_unknown_backup(backup_service, tmp_path):
    with pytest.raises(ValidationError):
        backup_service.import_version(9999, _write_file(tmp_path, "a.txt", "x"))


def test_verify_pass(backup_service, tmp_path):
    backup = backup_service.create_backup("PLC program")
    version = backup_service.import_version(backup.id, _write_file(tmp_path, "a.txt", "content"))
    result = backup_service.verify_version(version.id)
    assert result.status == "PASS"
    assert result.actual_hash == result.expected_hash


def test_verify_fail_when_file_changed(backup_service, tmp_path):
    backup = backup_service.create_backup("PLC program")
    version = backup_service.import_version(backup.id, _write_file(tmp_path, "a.txt", "content"))
    stored = backup_service.get_version(version.id)
    from pathlib import Path

    Path(stored.file_path).write_text("tampered", encoding="utf-8")
    result = backup_service.verify_version(version.id)
    assert result.status == "FAIL"


def test_verify_missing_when_file_deleted(backup_service, tmp_path):
    backup = backup_service.create_backup("PLC program")
    version = backup_service.import_version(backup.id, _write_file(tmp_path, "a.txt", "content"))
    stored = backup_service.get_version(version.id)
    from pathlib import Path

    Path(stored.file_path).unlink()
    result = backup_service.verify_version(version.id)
    assert result.status == "MISSING"


def test_compare_identical(backup_service, tmp_path):
    backup = backup_service.create_backup("PLC program")
    v1 = backup_service.import_version(backup.id, _write_file(tmp_path, "a.txt", "same"))
    v2 = backup_service.import_version(backup.id, _write_file(tmp_path, "b.txt", "same"))
    result = backup_service.compare_versions(v1.id, v2.id)
    assert result.same_hash is True
    assert "identical" in result.message


def test_compare_text_diff(backup_service, tmp_path):
    backup = backup_service.create_backup("PLC program")
    v1 = backup_service.import_version(backup.id, _write_file(tmp_path, "a.txt", "line 1\nline 2\n"))
    v2 = backup_service.import_version(backup.id, _write_file(tmp_path, "b.txt", "line 1\nline 2 changed\n"))
    result = backup_service.compare_versions(v1.id, v2.id)
    assert result.same_hash is False
    assert result.text_diff_available is True
    assert any("line 2 changed" in line for line in result.diff_lines)
    assert "changed lines" in result.message


def test_compare_binary_files(backup_service, tmp_path):
    backup = backup_service.create_backup("PLC program")
    v1 = backup_service.import_version(backup.id, _write_file(tmp_path, "a.bin", "abc"))
    v2 = backup_service.import_version(backup.id, _write_file(tmp_path, "b.bin", "abd"))
    result = backup_service.compare_versions(v1.id, v2.id)
    assert result.same_hash is False
    assert result.text_diff_available is False
    assert "Binary" in result.message


def test_restore_checklist_is_manual(backup_service, tmp_path):
    backup = backup_service.create_backup("PLC program")
    version = backup_service.import_version(backup.id, _write_file(tmp_path, "a.txt", "x"))
    steps = backup_service.restore_checklist(version.id)
    assert len(steps) >= 5
    assert any("never writes to devices" in step for step in steps)


def test_delete_backup_cascades_versions(backup_service, tmp_path):
    backup = backup_service.create_backup("PLC program")
    version = backup_service.import_version(backup.id, _write_file(tmp_path, "a.txt", "x"))
    backup_service.delete_backup(backup.id)
    assert backup_service.list_backups() == []
    assert backup_service.list_versions(backup.id) == []
    assert backup_service.get_version(version.id) is None


def test_import_writes_audit_log(backup_service, service, tmp_path):
    backup = backup_service.create_backup("PLC program")
    backup_service.import_version(backup.id, _write_file(tmp_path, "a.txt", "x"))
    logs = service.recent_audit_logs()
    assert any(log.action == "IMPORT" and log.entity_type == "BackupVersion" for log in logs)


# -- regression tests after independent review ---------------------------------


def test_same_filename_import_creates_distinct_versions(backup_service, tmp_path):
    backup = backup_service.create_backup("PLC program")
    v1 = backup_service.import_version(backup.id, _write_file(tmp_path, "program.txt", "one"))
    v2 = backup_service.import_version(backup.id, _write_file(tmp_path, "program.txt", "two"))
    assert v1.version_number != v2.version_number
    assert v1.file_path != v2.file_path
    assert backup_service.verify_version(v1.id).status == "PASS"
    assert backup_service.verify_version(v2.id).status == "PASS"


def test_compare_reports_missing_file(backup_service, tmp_path):
    backup = backup_service.create_backup("PLC program")
    v1 = backup_service.import_version(backup.id, _write_file(tmp_path, "a.txt", "one"))
    v2 = backup_service.import_version(backup.id, _write_file(tmp_path, "b.txt", "two"))
    from pathlib import Path

    Path(backup_service.get_version(v2.id).file_path).unlink()
    result = backup_service.compare_versions(v1.id, v2.id)
    assert "missing" in result.message.lower()
