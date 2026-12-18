"""Network diagnostic domain models (pure Python)."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class NetworkInterfaceInfo:
    """One network interface and its addresses."""

    name: str = ""
    is_up: bool = False
    speed_mbps: int | None = None
    mac: str = ""
    ipv4: list[str] = field(default_factory=list)
    netmask: list[str] = field(default_factory=list)


@dataclass
class PingResult:
    """Result of a single ping attempt."""

    host: str = ""
    success: bool = False
    rtt_ms: float | None = None
    error: str = ""


@dataclass
class PingSeriesResult:
    """Aggregated result of a ping series."""

    host: str = ""
    sent: int = 0
    received: int = 0
    loss_percent: float = 0.0
    min_ms: float | None = None
    avg_ms: float | None = None
    max_ms: float | None = None
    error: str = ""


@dataclass
class PortCheckResult:
    """Result of a TCP port check."""

    host: str = ""
    port: int = 0
    open: bool = False
    response_ms: float | None = None
    error: str = ""
