"""Network diagnostic service: interfaces, ping, port checks and adapters.

All operations are read-only. Diagnostics are logged to the communication log.
Log values are sanitized so host input cannot forge log entries.
"""

from __future__ import annotations

import logging
import statistics
from collections.abc import Callable

from afet.domain.adapters import AdapterRegistry, ProtocolAdapter, build_default_registry
from afet.domain.network import NetworkInterfaceInfo, PingResult, PingSeriesResult, PortCheckResult
from afet.infrastructure.network import adapters as net


def _log_safe(value: object) -> str:
    """Escape control characters so user input cannot forge log lines."""
    return str(value).replace("\r", "\\r").replace("\n", "\\n")


class NetworkService:
    """Use cases for industrial network diagnostics."""

    def __init__(self, comm_logger: logging.Logger, registry: AdapterRegistry | None = None):
        self._comm = comm_logger
        self._registry = registry or build_default_registry()

    # -- interfaces ------------------------------------------------------
    def list_interfaces(self) -> list[NetworkInterfaceInfo]:
        interfaces = net.list_interfaces()
        self._comm.info("Interfaces listed: %d", len(interfaces))
        return interfaces

    # -- ping ------------------------------------------------------------
    def ping(self, host: str, timeout_ms: int = 1000) -> PingResult:
        result = net.ping_once(host, timeout_ms)
        self._comm.info(
            "PING %s success=%s rtt=%s error=%s",
            _log_safe(result.host), result.success, result.rtt_ms, _log_safe(result.error),
        )
        return result

    def ping_series(
        self,
        host: str,
        count: int = 4,
        timeout_ms: int = 1000,
        should_stop: Callable[[], bool] | None = None,
    ) -> PingSeriesResult:
        """Ping a host several times and aggregate loss and RTT statistics.

        ``should_stop`` is checked between attempts so a worker thread can be
        interrupted without waiting for the whole series.
        """
        count = max(1, min(count, 100))
        timeout_ms = max(100, min(timeout_ms, 60000))
        rtts: list[float] = []
        received = 0
        sent = 0
        last_error = ""
        for _ in range(count):
            if should_stop is not None and should_stop():
                break
            sent += 1
            result = net.ping_once(host, timeout_ms)
            if result.success:
                received += 1
                if result.rtt_ms is not None:
                    rtts.append(result.rtt_ms)
            elif result.error:
                last_error = result.error
        series = PingSeriesResult(
            host=host,
            sent=sent,
            received=received,
            loss_percent=round((sent - received) * 100 / sent, 1) if sent else 0.0,
            min_ms=min(rtts) if rtts else None,
            avg_ms=round(statistics.fmean(rtts), 2) if rtts else None,
            max_ms=max(rtts) if rtts else None,
            error="" if received else last_error,
        )
        self._comm.info(
            "PING SERIES %s sent=%d received=%d loss=%.1f%% min=%s avg=%s max=%s",
            _log_safe(host), series.sent, series.received, series.loss_percent,
            series.min_ms, series.avg_ms, series.max_ms,
        )
        return series

    # -- ports -----------------------------------------------------------
    def check_port(self, host: str, port: int, timeout_s: float = 2.0) -> PortCheckResult:
        result = net.check_tcp_port(host, port, timeout_s)
        self._comm.info(
            "TCP %s:%d open=%s response=%sms error=%s",
            _log_safe(result.host), result.port, result.open, result.response_ms,
            _log_safe(result.error),
        )
        return result

    # -- adapters --------------------------------------------------------
    def list_adapters(self) -> list[ProtocolAdapter]:
        return self._registry.all()
