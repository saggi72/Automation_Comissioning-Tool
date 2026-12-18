"""Integration tests for the knowledge base service."""

from __future__ import annotations

import pytest

from afet.application.knowledge_service import KnowledgeService
from afet.domain.entities import KnowledgeDocument
from afet.domain.validation import ValidationError


@pytest.fixture()
def knowledge_service(session_factory, audit_logger, tmp_path):
    return KnowledgeService(session_factory, audit_logger, tmp_path / "documents")


def test_create_document(knowledge_service):
    document = knowledge_service.create_document(
        KnowledgeDocument(title="S7-1500 Datasheet", category="Datasheet", tags="siemens, plc")
    )
    assert document.id is not None
    assert document.category == "Datasheet"


def test_create_requires_title(knowledge_service):
    with pytest.raises(ValidationError):
        knowledge_service.create_document(KnowledgeDocument(title="  "))


def test_create_rejects_invalid_category(knowledge_service):
    with pytest.raises(ValidationError):
        knowledge_service.create_document(KnowledgeDocument(title="X", category="Nope"))


def test_search_by_text_and_tag(knowledge_service):
    knowledge_service.create_document(
        KnowledgeDocument(title="Servo Manual", category="Manual", tags="omron, servo")
    )
    knowledge_service.create_document(
        KnowledgeDocument(title="Network Diagram", category="Network Diagram", tags="profinet")
    )
    assert len(knowledge_service.search_documents(text="servo")) == 1
    assert len(knowledge_service.search_documents(text="omron")) == 1
    assert len(knowledge_service.search_documents(category="Manual")) == 1
    assert len(knowledge_service.search_documents()) == 2


def test_update_document(knowledge_service):
    document = knowledge_service.create_document(KnowledgeDocument(title="Old", category="Other"))
    document.title = "New Title"
    document.tags = "updated"
    updated = knowledge_service.update_document(document)
    assert updated.title == "New Title"
    assert updated.tags == "updated"


def test_delete_document_soft(knowledge_service):
    document = knowledge_service.create_document(KnowledgeDocument(title="Temp", category="Other"))
    knowledge_service.delete_document(document.id)
    assert knowledge_service.search_documents() == []
    assert knowledge_service.get_document(document.id) is None


def test_attach_file_copies_into_storage(knowledge_service, tmp_path):
    document = knowledge_service.create_document(KnowledgeDocument(title="Doc", category="Other"))
    source = tmp_path / "manual.pdf"
    source.write_bytes(b"%PDF-1.4 test")
    updated = knowledge_service.attach_file(document.id, source)
    assert updated.file_path
    from pathlib import Path

    assert Path(updated.file_path).is_file()
    assert Path(updated.file_path).read_bytes() == b"%PDF-1.4 test"


def test_attach_missing_file_rejected(knowledge_service, tmp_path):
    document = knowledge_service.create_document(KnowledgeDocument(title="Doc", category="Other"))
    with pytest.raises(ValidationError):
        knowledge_service.attach_file(document.id, tmp_path / "missing.pdf")


def test_link_to_machine_validated(knowledge_service, service):
    project = service.create_project("P")
    plant = service.create_plant(project.id, "PL")
    line = service.create_line(plant.id, "L")
    machine = service.create_machine(line.id, "M")
    document = knowledge_service.create_document(
        KnowledgeDocument(title="Linked", category="Other", machine_id=machine.id)
    )
    assert document.machine_id == machine.id
    with pytest.raises(ValidationError):
        knowledge_service.create_document(KnowledgeDocument(title="Bad", category="Other", machine_id=9999))


def test_writes_audit_log(knowledge_service, service):
    knowledge_service.create_document(KnowledgeDocument(title="Doc", category="Other"))
    logs = service.recent_audit_logs()
    assert any(log.action == "CREATE" and log.entity_type == "KnowledgeDocument" for log in logs)
