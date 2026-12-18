"""Knowledge base service.

Manages technical documents with metadata, tags, categories and links to
machines/devices. Files are copied into the app documents storage.
"""

from __future__ import annotations

import logging
import shutil
from pathlib import Path

from afet.domain import entities
from afet.domain.validation import ValidationError, validate_knowledge_document
from afet.infrastructure.db import repositories as repo


class KnowledgeService:
    """Use cases for the knowledge base."""

    def __init__(self, session_factory, audit_logger: logging.Logger, documents_dir: Path | str):
        self._session_factory = session_factory
        self._audit = audit_logger
        self._documents_dir = Path(documents_dir)

    def _audit_write(self, action: str, entity_type: str, entity_id: int | None, details: str) -> None:
        safe = str(details).replace("\r", "\\r").replace("\n", "\\n")
        self._audit.info("%s %s id=%s %s", action, entity_type, entity_id, safe)

    # -- CRUD ------------------------------------------------------------
    def create_document(self, document: entities.KnowledgeDocument) -> entities.KnowledgeDocument:
        document.title = document.title.strip()
        document.tags = document.tags.strip()
        document.description = document.description.strip()
        errors = validate_knowledge_document(document)
        if errors:
            raise ValidationError(errors)
        with self._session_factory() as session:
            self._check_refs(session, document)
            created = repo.KnowledgeDocumentRepository(session).add(document)
            repo.AuditLogRepository(session).add(
                entities.AuditLog(
                    action="CREATE", entity_type="KnowledgeDocument", entity_id=created.id,
                    details=f"{created.title} ({created.category})",
                )
            )
            session.commit()
        self._audit_write("CREATE", "KnowledgeDocument", created.id, f"{created.title} ({created.category})")
        return created

    def update_document(self, document: entities.KnowledgeDocument) -> entities.KnowledgeDocument:
        document.title = document.title.strip()
        document.tags = document.tags.strip()
        document.description = document.description.strip()
        errors = validate_knowledge_document(document)
        if errors:
            raise ValidationError(errors)
        with self._session_factory() as session:
            self._check_refs(session, document)
            updated = repo.KnowledgeDocumentRepository(session).update(document)
            repo.AuditLogRepository(session).add(
                entities.AuditLog(
                    action="UPDATE", entity_type="KnowledgeDocument", entity_id=updated.id,
                    details=f"{updated.title} ({updated.category})",
                )
            )
            session.commit()
        self._audit_write("UPDATE", "KnowledgeDocument", updated.id, f"{updated.title} ({updated.category})")
        return updated

    def delete_document(self, document_id: int) -> None:
        with self._session_factory() as session:
            repo.KnowledgeDocumentRepository(session).soft_delete(document_id)
            repo.AuditLogRepository(session).add(
                entities.AuditLog(
                    action="DELETE", entity_type="KnowledgeDocument", entity_id=document_id,
                    details="soft delete",
                )
            )
            session.commit()
        self._audit_write("DELETE", "KnowledgeDocument", document_id, "soft delete")

    def get_document(self, document_id: int) -> entities.KnowledgeDocument | None:
        with self._session_factory() as session:
            return repo.KnowledgeDocumentRepository(session).get(document_id)

    def search_documents(
        self,
        text: str = "",
        category: str = "",
        machine_id: int | None = None,
        device_id: int | None = None,
    ) -> list[entities.KnowledgeDocument]:
        with self._session_factory() as session:
            return repo.KnowledgeDocumentRepository(session).search(text, category, machine_id, device_id)

    # -- files -----------------------------------------------------------
    def attach_file(self, document_id: int, source_path: Path | str) -> entities.KnowledgeDocument:
        """Copy a file into knowledge storage and link it to the document."""
        source_path = Path(source_path)
        if not source_path.is_file():
            raise ValidationError([f"File not found: {source_path}"])
        with self._session_factory() as session:
            documents = repo.KnowledgeDocumentRepository(session)
            document = documents.get(document_id)
            if document is None:
                raise ValidationError([f"Document {document_id} not found"])
            target_dir = self._documents_dir / "knowledge" / str(document_id)
            target_dir.mkdir(parents=True, exist_ok=True)
            target_path = target_dir / source_path.name
            shutil.copy2(source_path, target_path)
            document.file_path = str(target_path)
            updated = documents.update(document)
            repo.AuditLogRepository(session).add(
                entities.AuditLog(
                    action="ATTACH", entity_type="KnowledgeDocument", entity_id=document_id,
                    details=source_path.name,
                )
            )
            session.commit()
        self._audit_write("ATTACH", "KnowledgeDocument", document_id, source_path.name)
        return updated

    # -- helpers ---------------------------------------------------------
    @staticmethod
    def _check_refs(session, document: entities.KnowledgeDocument) -> None:
        if document.machine_id is not None and repo.MachineRepository(session).get(document.machine_id) is None:
            raise ValidationError([f"Machine {document.machine_id} not found"])
        if document.device_id is not None and repo.DeviceRepository(session).get(document.device_id) is None:
            raise ValidationError([f"Device {document.device_id} not found"])
