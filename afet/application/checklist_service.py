"""FAT/SAT checklist service.

Manages acceptance checklists built from standard templates. Rules:
- PASS requires evidence when the item demands it.
- WAIVED requires a comment explaining the waiver.
- Sign-off is only possible when every item has a result (not NOT_TESTED).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timezone

from afet.domain import entities
from afet.domain.enums import ChecklistItemStatus, ChecklistStatus, ChecklistType
from afet.domain.validation import ValidationError, validate_checklist, validate_checklist_item
from afet.infrastructure.db import repositories as repo


@dataclass(frozen=True)
class TemplateItem:
    """One item of a built-in checklist template."""

    item_id: str
    description: str
    expected_result: str = ""
    requires_evidence: bool = False


TEMPLATES: dict[str, tuple[TemplateItem, ...]] = {
    ChecklistType.FAT.value: (
        TemplateItem("FAT-01", "Power supply voltages within specification", "24 V ±10%, 0 V reference verified", True),
        TemplateItem("FAT-02", "Emergency stop stops all motion", "All axes stop, safety relay opens", True),
        TemplateItem("FAT-03", "Safety interlocks prevent operation", "Machine cannot start with guard open", True),
        TemplateItem("FAT-04", "All I/O points tested", "I/O commissioning report PASS", True),
        TemplateItem("FAT-05", "HMI screens and alarms functional", "All screens reachable, alarms annunciate", False),
        TemplateItem("FAT-06", "Cycle time within specification", "Measured cycle time ≤ target", True),
        TemplateItem("FAT-07", "Backup of PLC/HMI programs taken", "Backup imported into AFET with hash", True),
    ),
    ChecklistType.SAT.value: (
        TemplateItem("SAT-01", "Machine installed per layout drawing", "Anchoring, clearances verified", False),
        TemplateItem("SAT-02", "Site power and grounding verified", "Voltage, phase rotation, PE continuity", True),
        TemplateItem("SAT-03", "Network communication with plant systems", "Ping/port checks PASS", True),
        TemplateItem("SAT-04", "Production trial run completed", "N consecutive good parts", True),
        TemplateItem("SAT-05", "Operator training completed", "Training record signed", True),
        TemplateItem("SAT-06", "Documentation handed over", "Drawings, manuals, backups delivered", False),
    ),
    ChecklistType.COMMISSIONING.value: (
        TemplateItem("COM-01", "Device inventory complete", "All devices registered with IP/serial", False),
        TemplateItem("COM-02", "I/O list imported and tested", "All points PASS or documented", True),
        TemplateItem("COM-03", "Servo parameters loaded and verified", "Parameters match datasheet", True),
        TemplateItem("COM-04", "Alarm list verified", "Alarms trigger and reset correctly", False),
        TemplateItem("COM-05", "Motion limits and soft limits set", "Axis limits verified in manual mode", True),
    ),
    ChecklistType.ELECTRICAL.value: (
        TemplateItem("ELE-01", "Main breaker and fuses rated correctly", "Rating matches load calculation", True),
        TemplateItem("ELE-02", "Cable cross sections verified", "Voltage drop ≤ 5%", True),
        TemplateItem("ELE-03", "PE / grounding continuity measured", "Continuity < 0.1 Ω", True),
        TemplateItem("ELE-04", "Insulation resistance measured", "≥ 1 MΩ at 500 V DC", True),
        TemplateItem("ELE-05", "Terminal torque checked", "Per manufacturer specification", False),
    ),
    ChecklistType.NETWORK.value: (
        TemplateItem("NET-01", "IP addresses assigned per network plan", "No duplicates, correct subnet", True),
        TemplateItem("NET-02", "Ping to all devices successful", "0% packet loss", True),
        TemplateItem("NET-03", "Required TCP ports reachable", "Port check PASS per device", True),
        TemplateItem("NET-04", "Network switch configuration verified", "VLAN/ports documented", False),
        TemplateItem("NET-05", "Network diagram updated", "Diagram matches reality", False),
    ),
    ChecklistType.SAFETY.value: (
        TemplateItem("SAF-01", "Risk assessment available and current", "Signed risk assessment", True),
        TemplateItem("SAF-02", "Emergency stop function verified", "Stops in category per design", True),
        TemplateItem("SAF-03", "Safety devices tested (light curtain, door)", "Interlock prevents operation", True),
        TemplateItem("SAF-04", "Safety distances verified", "Per applicable standard", True),
        TemplateItem("SAF-05", "Safety sign-off recorded", "Responsible person signed", True),
    ),
}


class ChecklistService:
    """Use cases for acceptance checklists."""

    def __init__(self, session_factory, audit_logger: logging.Logger):
        self._session_factory = session_factory
        self._audit = audit_logger

    def _audit_write(self, action: str, entity_type: str, entity_id: int | None, details: str) -> None:
        safe = str(details).replace("\r", "\\r").replace("\n", "\\n")
        self._audit.info("%s %s id=%s %s", action, entity_type, entity_id, safe)

    # -- checklists ------------------------------------------------------
    def create_checklist(
        self,
        name: str,
        checklist_type: str = ChecklistType.FAT.value,
        machine_id: int | None = None,
        description: str = "",
        with_template: bool = True,
    ) -> entities.Checklist:
        checklist = entities.Checklist(
            name=name.strip(),
            checklist_type=checklist_type,
            machine_id=machine_id,
            description=description.strip(),
            status=ChecklistStatus.DRAFT.value,
        )
        errors = validate_checklist(checklist)
        if errors:
            raise ValidationError(errors)
        with self._session_factory() as session:
            if machine_id is not None and repo.MachineRepository(session).get(machine_id) is None:
                raise ValidationError([f"Machine {machine_id} not found"])
            created = repo.ChecklistRepository(session).add(checklist)
            if with_template:
                items = repo.ChecklistItemRepository(session)
                for template_item in TEMPLATES.get(checklist_type, ()):
                    items.add(
                        entities.ChecklistItem(
                            checklist_id=created.id,
                            item_id=template_item.item_id,
                            description=template_item.description,
                            expected_result=template_item.expected_result,
                            requires_evidence=template_item.requires_evidence,
                        )
                    )
            repo.AuditLogRepository(session).add(
                entities.AuditLog(
                    action="CREATE", entity_type="Checklist", entity_id=created.id,
                    details=f"{created.name} ({created.checklist_type})",
                )
            )
            session.commit()
        self._audit_write("CREATE", "Checklist", created.id, f"{created.name} ({created.checklist_type})")
        return created

    def list_checklists(
        self,
        text: str = "",
        checklist_type: str = "",
        machine_id: int | None = None,
    ) -> list[entities.Checklist]:
        with self._session_factory() as session:
            return repo.ChecklistRepository(session).search(text, checklist_type, machine_id)

    def get_checklist(self, checklist_id: int) -> entities.Checklist | None:
        with self._session_factory() as session:
            return repo.ChecklistRepository(session).get(checklist_id)

    def delete_checklist(self, checklist_id: int) -> None:
        """Soft-delete a checklist and all its items."""
        with self._session_factory() as session:
            items = repo.ChecklistItemRepository(session)
            for item in items.list_for_checklist(checklist_id):
                items.soft_delete(item.id)
            repo.ChecklistRepository(session).soft_delete(checklist_id)
            repo.AuditLogRepository(session).add(
                entities.AuditLog(
                    action="DELETE", entity_type="Checklist", entity_id=checklist_id,
                    details="soft delete cascade",
                )
            )
            session.commit()
        self._audit_write("DELETE", "Checklist", checklist_id, "soft delete cascade")

    # -- items -----------------------------------------------------------
    def add_item(
        self,
        checklist_id: int,
        item_id: str,
        description: str,
        expected_result: str = "",
        requires_evidence: bool = False,
    ) -> entities.ChecklistItem:
        item = entities.ChecklistItem(
            checklist_id=checklist_id,
            item_id=item_id.strip(),
            description=description.strip(),
            expected_result=expected_result.strip(),
            requires_evidence=requires_evidence,
        )
        errors = validate_checklist_item(item)
        if errors:
            raise ValidationError(errors)
        with self._session_factory() as session:
            checklist = repo.ChecklistRepository(session).get(checklist_id)
            if checklist is None:
                raise ValidationError([f"Checklist {checklist_id} not found"])
            if checklist.status == ChecklistStatus.SIGNED_OFF.value:
                raise ValidationError(["Checklist is signed off — it can no longer be modified"])
            existing = repo.ChecklistItemRepository(session).list_for_checklist(checklist_id)
            if any(existing_item.item_id == item.item_id for existing_item in existing):
                raise ValidationError([f"Item ID '{item.item_id}' already exists in this checklist"])
            created = repo.ChecklistItemRepository(session).add(item)
            repo.AuditLogRepository(session).add(
                entities.AuditLog(
                    action="CREATE", entity_type="ChecklistItem", entity_id=created.id,
                    details=f"{created.item_id} in checklist {checklist_id}",
                )
            )
            session.commit()
        self._audit_write("CREATE", "ChecklistItem", created.id, f"{created.item_id} in checklist {checklist_id}")
        return created

    def list_items(self, checklist_id: int) -> list[entities.ChecklistItem]:
        with self._session_factory() as session:
            return repo.ChecklistItemRepository(session).list_for_checklist(checklist_id)

    def set_item_result(
        self,
        item_id: int,
        status: str,
        actual_result: str = "",
        comment: str = "",
        evidence_path: str = "",
        responsible_person: str = "",
    ) -> entities.ChecklistItem:
        """Record an item result, enforcing the evidence and waiver rules."""
        if status not in {s.value for s in ChecklistItemStatus}:
            raise ValidationError([f"Invalid item status: {status}"])
        with self._session_factory() as session:
            items = repo.ChecklistItemRepository(session)
            item = items.get(item_id)
            if item is None:
                raise ValidationError([f"Checklist item {item_id} not found"])
            checklist = repo.ChecklistRepository(session).get(item.checklist_id)
            if checklist is not None and checklist.status == ChecklistStatus.SIGNED_OFF.value:
                raise ValidationError(["Checklist is signed off — results can no longer be changed"])
            if status == ChecklistItemStatus.PASS.value and item.requires_evidence and not evidence_path.strip():
                raise ValidationError(
                    [f"Item {item.item_id} requires evidence — attach a file before marking PASS"]
                )
            if status == ChecklistItemStatus.WAIVED.value and not comment.strip():
                raise ValidationError(
                    [f"Item {item.item_id} cannot be WAIVED without a comment explaining the waiver"]
                )
            item.status = status
            item.actual_result = actual_result.strip()
            item.comment = comment.strip()
            item.evidence_path = evidence_path.strip()
            item.responsible_person = responsible_person.strip()
            item.tested_at = datetime.now(timezone.utc)
            updated = items.update(item)

            if checklist is not None:
                remaining = [
                    other for other in items.list_for_checklist(item.checklist_id)
                    if other.status == ChecklistItemStatus.NOT_TESTED.value
                ]
                if checklist.status == ChecklistStatus.DRAFT.value:
                    checklist.status = ChecklistStatus.IN_PROGRESS.value
                if not remaining and checklist.status == ChecklistStatus.IN_PROGRESS.value:
                    checklist.status = ChecklistStatus.COMPLETED.value
                repo.ChecklistRepository(session).update(checklist)

            repo.AuditLogRepository(session).add(
                entities.AuditLog(
                    action="RESULT", entity_type="ChecklistItem", entity_id=item_id,
                    details=f"{item.item_id}: {status}",
                )
            )
            session.commit()
        self._audit_write("RESULT", "ChecklistItem", item_id, f"{item.item_id}: {status}")
        return updated

    # -- summary & sign-off ----------------------------------------------
    def summary(self, checklist_id: int) -> dict[str, int]:
        """Count items per status (single GROUP BY query)."""
        counts = {status.value: 0 for status in ChecklistItemStatus}
        with self._session_factory() as session:
            for status, count in repo.ChecklistItemRepository(session).status_counts(checklist_id).items():
                counts[status] = count
        return counts

    def sign_off(self, checklist_id: int, signed_off_by: str) -> entities.Checklist:
        """Sign off a checklist — only when every item has a result."""
        signed_off_by = signed_off_by.strip()
        if not signed_off_by:
            raise ValidationError(["Signed-off by is required"])
        with self._session_factory() as session:
            checklists = repo.ChecklistRepository(session)
            checklist = checklists.get(checklist_id)
            if checklist is None:
                raise ValidationError([f"Checklist {checklist_id} not found"])
            if checklist.status == ChecklistStatus.SIGNED_OFF.value:
                raise ValidationError(["Checklist is already signed off"])
            items = repo.ChecklistItemRepository(session).list_for_checklist(checklist_id)
            if not items:
                raise ValidationError(["Checklist has no items to sign off"])
            pending = [item.item_id for item in items if item.status == ChecklistItemStatus.NOT_TESTED.value]
            if pending:
                raise ValidationError(
                    [f"Cannot sign off — items still NOT_TESTED: {', '.join(pending)}"]
                )
            checklist.status = ChecklistStatus.SIGNED_OFF.value
            checklist.signed_off_by = signed_off_by
            checklist.signed_off_at = datetime.now(timezone.utc)
            updated = checklists.update(checklist)
            repo.AuditLogRepository(session).add(
                entities.AuditLog(
                    action="SIGN_OFF", entity_type="Checklist", entity_id=checklist_id,
                    details=f"{checklist.name} by {signed_off_by}",
                )
            )
            session.commit()
        self._audit_write("SIGN_OFF", "Checklist", checklist_id, f"{checklist.name} by {signed_off_by}")
        return updated
