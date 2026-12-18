"""Backup & version manager service.

Import copies files into the application's backup storage, computes SHA-256
hashes and keeps a version history. Restore is a manual checklist only — the
application never restores or downloads anything to real hardware.
"""

from __future__ import annotations

import difflib
import hashlib
import logging
import shutil
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from afet.domain import entities
from afet.domain.enums import BackupCategory
from afet.domain.validation import ValidationError, validate_backup
from afet.infrastructure.db import repositories as repo

HASH_CHUNK_SIZE = 1024 * 1024
TEXT_DIFF_MAX_LINES = 2000
TEXT_SUFFIXES = {".txt", ".csv", ".json", ".xml", ".yaml", ".yml", ".ini", ".cfg", ".md", ".log", ".asc", ".st"}


@dataclass
class VerificationResult:
    """Outcome of verifying a stored backup file against its recorded hash."""

    version_id: int
    status: str = "NOT_VERIFIED"  # PASS / FAIL / MISSING / NOT_VERIFIED
    expected_hash: str = ""
    actual_hash: str = ""
    message: str = ""


@dataclass
class ComparisonResult:
    """Outcome of comparing two backup versions."""

    version_a: int
    version_b: int
    same_hash: bool = False
    size_a: int = 0
    size_b: int = 0
    text_diff_available: bool = False
    diff_lines: list[str] = field(default_factory=list)
    message: str = ""


def sha256_file(path: Path) -> str:
    """Compute the SHA-256 hash of a file with streaming reads."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(HASH_CHUNK_SIZE), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _log_safe(value: object) -> str:
    """Escape control characters so user input cannot forge log lines."""
    return str(value).replace("\r", "\\r").replace("\n", "\\n")


class BackupService:
    """Use cases for backup import, versioning, verification and comparison."""

    def __init__(self, session_factory, audit_logger: logging.Logger, backups_dir: Path | str):
        self._session_factory = session_factory
        self._audit = audit_logger
        self._backups_dir = Path(backups_dir)

    def _audit_write(self, action: str, entity_type: str, entity_id: int | None, details: str) -> None:
        self._audit.info("%s %s id=%s %s", action, entity_type, entity_id, _log_safe(details))

    # -- backups ---------------------------------------------------------
    def create_backup(
        self,
        name: str,
        category: str = BackupCategory.PLC_PROJECT.value,
        machine_id: int | None = None,
        device_id: int | None = None,
        description: str = "",
    ) -> entities.Backup:
        backup = entities.Backup(
            name=name.strip(),
            category=category,
            machine_id=machine_id,
            device_id=device_id,
            description=description.strip(),
        )
        errors = validate_backup(backup)
        if errors:
            raise ValidationError(errors)
        with self._session_factory() as session:
            if machine_id is not None and repo.MachineRepository(session).get(machine_id) is None:
                raise ValidationError([f"Machine {machine_id} not found"])
            if device_id is not None and repo.DeviceRepository(session).get(device_id) is None:
                raise ValidationError([f"Device {device_id} not found"])
            created = repo.BackupRepository(session).add(backup)
            repo.AuditLogRepository(session).add(
                entities.AuditLog(
                    action="CREATE", entity_type="Backup", entity_id=created.id,
                    details=f"{created.name} ({created.category})",
                )
            )
            session.commit()
        self._audit_write("CREATE", "Backup", created.id, f"{created.name} ({created.category})")
        return created

    def list_backups(self, text: str = "", category: str = "") -> list[entities.Backup]:
        with self._session_factory() as session:
            return repo.BackupRepository(session).search(text, category)

    def get_backup(self, backup_id: int) -> entities.Backup | None:
        with self._session_factory() as session:
            return repo.BackupRepository(session).get(backup_id)

    def delete_backup(self, backup_id: int) -> None:
        """Soft-delete a backup and all its versions."""
        with self._session_factory() as session:
            versions = repo.BackupVersionRepository(session)
            for version in versions.list_for_backup(backup_id):
                versions.soft_delete(version.id)
            repo.BackupRepository(session).soft_delete(backup_id)
            repo.AuditLogRepository(session).add(
                entities.AuditLog(
                    action="DELETE", entity_type="Backup", entity_id=backup_id,
                    details="soft delete cascade",
                )
            )
            session.commit()
        self._audit_write("DELETE", "Backup", backup_id, "soft delete cascade")

    # -- versions --------------------------------------------------------
    def import_version(
        self,
        backup_id: int,
        source_path: Path | str,
        notes: str = "",
        created_by: str = "",
    ) -> entities.BackupVersion:
        """Copy a file into backup storage and record a new version."""
        source_path = Path(source_path)
        if not source_path.is_file():
            raise ValidationError([f"File not found: {source_path}"])
        with self._session_factory() as session:
            backup = repo.BackupRepository(session).get(backup_id)
            if backup is None:
                raise ValidationError([f"Backup {backup_id} not found"])
            versions = repo.BackupVersionRepository(session)
            version_number = versions.next_version_number(backup_id)

            target_dir = self._backups_dir / str(backup_id)
            target_dir.mkdir(parents=True, exist_ok=True)
            target_path = target_dir / f"v{version_number}_{source_path.name}"
            shutil.copy2(source_path, target_path)

            try:
                version = versions.add(
                    entities.BackupVersion(
                        backup_id=backup_id,
                        version_number=version_number,
                        file_name=source_path.name,
                        file_path=str(target_path),
                        file_hash=sha256_file(target_path),
                        file_size=target_path.stat().st_size,
                        notes=notes.strip(),
                        created_by=created_by.strip(),
                    )
                )
                repo.AuditLogRepository(session).add(
                    entities.AuditLog(
                        action="IMPORT", entity_type="BackupVersion", entity_id=version.id,
                        details=f"{backup.name} v{version_number}: {source_path.name}",
                    )
                )
                session.commit()
            except Exception:
                session.rollback()
                target_path.unlink(missing_ok=True)
                raise
        self._audit_write(
            "IMPORT", "BackupVersion", version.id,
            f"{backup.name} v{version_number}: {source_path.name}",
        )
        return version

    def list_versions(self, backup_id: int) -> list[entities.BackupVersion]:
        with self._session_factory() as session:
            return repo.BackupVersionRepository(session).list_for_backup(backup_id)

    def get_version(self, version_id: int) -> entities.BackupVersion | None:
        with self._session_factory() as session:
            return repo.BackupVersionRepository(session).get(version_id)

    # -- verification ----------------------------------------------------
    def verify_version(self, version_id: int) -> VerificationResult:
        """Re-hash the stored file and compare it with the recorded hash."""
        version = self.get_version(version_id)
        if version is None:
            raise ValidationError([f"Backup version {version_id} not found"])
        result = VerificationResult(version_id=version_id, expected_hash=version.file_hash)
        path = Path(version.file_path)
        if not path.is_file():
            result.status = "MISSING"
            result.message = f"File missing on disk: {path.name}"
        else:
            result.actual_hash = sha256_file(path)
            if result.actual_hash == version.file_hash:
                result.status = "PASS"
                result.message = "Hash matches the recorded value"
            else:
                result.status = "FAIL"
                result.message = "Hash mismatch — file changed after import"
        self._audit_write("VERIFY", "BackupVersion", version_id, f"{result.status}: {result.message}")
        return result

    # -- comparison ------------------------------------------------------
    def compare_versions(self, version_a_id: int, version_b_id: int) -> ComparisonResult:
        """Compare two versions: hash, size and (for text files) a line diff."""
        version_a = self.get_version(version_a_id)
        version_b = self.get_version(version_b_id)
        if version_a is None or version_b is None:
            raise ValidationError(["Both versions must exist to compare"])
        result = ComparisonResult(
            version_a=version_a_id,
            version_b=version_b_id,
            same_hash=version_a.file_hash == version_b.file_hash,
            size_a=version_a.file_size,
            size_b=version_b.file_size,
        )
        if result.same_hash:
            result.message = "Files are identical (same SHA-256 hash)"
            return result

        path_a = Path(version_a.file_path)
        path_b = Path(version_b.file_path)
        missing = [p.name for p in (path_a, path_b) if not p.is_file()]
        if missing:
            result.message = f"File missing on disk: {', '.join(missing)}"
            return result
        if (
            path_a.suffix.lower() in TEXT_SUFFIXES
            and path_b.suffix.lower() in TEXT_SUFFIXES
        ):
            lines_a = self._read_text_lines(path_a)
            lines_b = self._read_text_lines(path_b)
            diff = list(
                difflib.unified_diff(lines_a, lines_b, fromfile=version_a.file_name, tofile=version_b.file_name, n=1)
            )
            result.text_diff_available = True
            result.diff_lines = diff[:500]
            if len(diff) > 500:
                result.diff_lines.append(f"... (diff truncated at 500 lines of {len(diff)})\n")
            changed = sum(1 for line in diff if line.startswith(("+", "-")) and not line.startswith(("+++", "---")))
            result.message = f"Text diff: {changed} changed lines"
        else:
            result.message = "Binary or non-text files — compare by hash and size only"
        self._audit_write("COMPARE", "BackupVersion", version_a_id, f"vs {version_b_id}: {result.message}")
        return result

    @staticmethod
    def _read_text_lines(path: Path) -> list[str]:
        """Read up to TEXT_DIFF_MAX_LINES lines of a text file."""
        try:
            with path.open("r", encoding="utf-8", errors="replace") as handle:
                lines = []
                for index, line in enumerate(handle):
                    if index >= TEXT_DIFF_MAX_LINES:
                        lines.append(f"... (truncated at {TEXT_DIFF_MAX_LINES} lines)\n")
                        break
                    lines.append(line)
                return lines
        except OSError as error:
            return [f"<cannot read file: {error}>\n"]

    # -- restore checklist -----------------------------------------------
    def restore_checklist(self, version_id: int) -> list[str]:
        """Generate a manual restore checklist. Nothing is restored automatically."""
        version = self.get_version(version_id)
        if version is None:
            raise ValidationError([f"Backup version {version_id} not found"])
        backup = self.get_backup(version.backup_id)
        name = backup.name if backup else f"backup {version.backup_id}"
        return [
            f"1. Confirm the machine is in a safe state (stopped, outputs de-energized) before any restore.",
            f"2. Verify the backup file first: {version.file_name} (SHA-256 {version.file_hash[:16]}…).",
            f"3. Open the vendor engineering tool for '{name}' and connect to the target device.",
            f"4. Compare the current device program/parameters with this backup before overwriting.",
            f"5. Restore manually through the vendor tool — AFET never writes to devices.",
            f"6. After restore, run the commissioning checklist and record the result in AFET.",
            f"7. Keep this version in history; do not delete it after a successful restore.",
        ]
