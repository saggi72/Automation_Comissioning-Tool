"""Shared pytest fixtures."""

from __future__ import annotations

import logging

import pytest

from afet.application.project_service import ProjectService
from afet.infrastructure.db.session import init_database, make_session_factory


@pytest.fixture()
def session_factory(tmp_path):
    """Session factory backed by a migrated temporary SQLite database."""
    engine = init_database(tmp_path / "test.db")
    factory = make_session_factory(engine)
    yield factory
    engine.dispose()


@pytest.fixture()
def audit_logger(tmp_path):
    logger = logging.getLogger(f"afet.audit.test.{id(tmp_path)}")
    logger.addHandler(logging.NullHandler())
    logger.propagate = False
    return logger


@pytest.fixture()
def comm_logger(tmp_path):
    logger = logging.getLogger(f"afet.comm.test.{id(tmp_path)}")
    logger.addHandler(logging.NullHandler())
    logger.propagate = False
    return logger


@pytest.fixture()
def service(session_factory, audit_logger):
    return ProjectService(session_factory, audit_logger)
