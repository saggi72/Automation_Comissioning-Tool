"""Structured logging configuration with rotation.

Log channels:
- ``app.log``   — application log (INFO and above)
- ``error.log`` — errors only
- ``audit.log`` — data-changing operations (separate logger, no propagation)
- ``comm.log``  — communication/diagnostic operations (separate logger, no propagation)

Credentials, tokens and passwords must never be written to any log channel.
"""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
MAX_BYTES = 2 * 1024 * 1024
BACKUP_COUNT = 5


def _rotating_handler(path: Path, level: int, formatter: logging.Formatter) -> RotatingFileHandler:
    handler = RotatingFileHandler(
        path,
        maxBytes=MAX_BYTES,
        backupCount=BACKUP_COUNT,
        encoding="utf-8",
    )
    handler.setLevel(level)
    handler.setFormatter(formatter)
    return handler


def setup_logging(logs_dir: Path | str, level: int = logging.INFO) -> None:
    """Configure the root logger with rotating file handlers and a console handler."""
    logs_dir = Path(logs_dir)
    logs_dir.mkdir(parents=True, exist_ok=True)

    root = logging.getLogger()
    root.setLevel(level)
    for handler in list(root.handlers):
        root.removeHandler(handler)

    formatter = logging.Formatter(LOG_FORMAT)
    root.addHandler(_rotating_handler(logs_dir / "app.log", level, formatter))
    root.addHandler(_rotating_handler(logs_dir / "error.log", logging.ERROR, formatter))

    console = logging.StreamHandler()
    console.setLevel(level)
    console.setFormatter(formatter)
    root.addHandler(console)


def get_audit_logger(logs_dir: Path | str) -> logging.Logger:
    """Return the dedicated audit logger writing to ``audit.log``.

    Reconfigures the handler when called with a different directory.
    """
    return _channel_logger("afet.audit", logs_dir, "audit.log")


def get_comm_logger(logs_dir: Path | str) -> logging.Logger:
    """Return the dedicated communication logger writing to ``comm.log``."""
    return _channel_logger("afet.comm", logs_dir, "comm.log")


def _channel_logger(name: str, logs_dir: Path | str, filename: str) -> logging.Logger:
    """Return a dedicated logger writing to one rotating file channel."""
    logger = logging.getLogger(name)
    logs_dir = Path(logs_dir)
    logs_dir.mkdir(parents=True, exist_ok=True)
    target = str(logs_dir / filename)
    for handler in list(logger.handlers):
        if getattr(handler, "baseFilename", None) != target:
            logger.removeHandler(handler)
            handler.close()
    if not logger.handlers:
        formatter = logging.Formatter(LOG_FORMAT)
        logger.addHandler(_rotating_handler(logs_dir / filename, logging.INFO, formatter))
    logger.setLevel(logging.INFO)
    logger.propagate = False
    return logger
