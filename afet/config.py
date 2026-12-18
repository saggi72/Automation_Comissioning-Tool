"""Application configuration: data paths and settings.

All runtime data lives in a per-user application data directory. The location
can be overridden with the ``AFET_DATA_DIR`` environment variable (used by
tests and portable installs). No personal machine paths are hardcoded.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

APP_NAME = "AFET"


def default_data_dir() -> Path:
    """Return the default per-user data directory for AFET."""
    override = os.environ.get("AFET_DATA_DIR")
    if override:
        return Path(override)
    local_appdata = os.environ.get("LOCALAPPDATA")
    if local_appdata:
        return Path(local_appdata) / APP_NAME
    return Path.home() / f".{APP_NAME.lower()}"


@dataclass(frozen=True)
class AppPaths:
    """Filesystem locations used by the application."""

    data_dir: Path
    logs_dir: Path
    documents_dir: Path
    backups_dir: Path
    db_path: Path

    @classmethod
    def from_data_dir(cls, data_dir: Path | str) -> "AppPaths":
        data_dir = Path(data_dir)
        return cls(
            data_dir=data_dir,
            logs_dir=data_dir / "logs",
            documents_dir=data_dir / "documents",
            backups_dir=data_dir / "backups",
            db_path=data_dir / "afet.db",
        )

    def ensure(self) -> None:
        """Create all required directories."""
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        self.documents_dir.mkdir(parents=True, exist_ok=True)
        self.backups_dir.mkdir(parents=True, exist_ok=True)


def get_app_paths() -> AppPaths:
    """Return the application paths for the current environment."""
    return AppPaths.from_data_dir(default_data_dir())
