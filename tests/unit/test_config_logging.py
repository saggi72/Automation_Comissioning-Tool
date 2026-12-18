"""Unit tests for configuration and logging setup."""

from __future__ import annotations

import logging

from afet.config import AppPaths, default_data_dir, get_app_paths
from afet.infrastructure.logging.setup import get_audit_logger, get_comm_logger, setup_logging


def test_default_data_dir_uses_env_override(monkeypatch, tmp_path):
    monkeypatch.setenv("AFET_DATA_DIR", str(tmp_path / "custom"))
    assert default_data_dir() == tmp_path / "custom"


def test_app_paths_ensure_creates_directories(tmp_path):
    paths = AppPaths.from_data_dir(tmp_path / "afet")
    paths.ensure()
    assert paths.data_dir.is_dir()
    assert paths.logs_dir.is_dir()
    assert paths.documents_dir.is_dir()
    assert paths.db_path.name == "afet.db"


def test_get_app_paths_returns_app_paths(monkeypatch, tmp_path):
    monkeypatch.setenv("AFET_DATA_DIR", str(tmp_path))
    paths = get_app_paths()
    assert isinstance(paths, AppPaths)
    assert paths.data_dir == tmp_path


def test_setup_logging_creates_log_files(tmp_path):
    setup_logging(tmp_path, level=logging.INFO)
    logging.getLogger("afet.test").info("hello")
    logging.getLogger("afet.test").error("boom")
    assert (tmp_path / "app.log").exists()
    assert (tmp_path / "error.log").exists()


def test_audit_logger_writes_to_audit_file(tmp_path):
    logger = get_audit_logger(tmp_path)
    logger.info("audit entry")
    assert (tmp_path / "audit.log").exists()
    assert "audit entry" in (tmp_path / "audit.log").read_text(encoding="utf-8")


def test_comm_logger_writes_to_comm_file(tmp_path):
    logger = get_comm_logger(tmp_path)
    logger.info("ping 127.0.0.1 success=True")
    assert (tmp_path / "comm.log").exists()
    assert "ping 127.0.0.1" in (tmp_path / "comm.log").read_text(encoding="utf-8")
