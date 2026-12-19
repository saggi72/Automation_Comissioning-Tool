"""Integration tests for the network diagnostic service."""

from __future__ import annotations

import socket

import pytest

from afet.application.network_service import NetworkService
from afet.domain.adapters import AdapterCapability


@pytest.fixture()
def network_service(comm_logger):
    return NetworkService(comm_logger)


def test_list_interfaces_returns_list(network_service):
    interfaces = network_service.list_interfaces()
    assert isinstance(interfaces, list)
    assert len(interfaces) >= 1


def test_check_port_open(network_service):
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(("127.0.0.1", 0))
    server.listen(1)
    port = server.getsockname()[1]
    try:
        result = network_service.check_port("127.0.0.1", port, timeout_s=1.0)
    finally:
        server.close()
    assert result.open is True
    assert result.response_ms is not None


def test_check_port_closed(network_service):
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(("127.0.0.1", 0))
    port = server.getsockname()[1]
    server.close()
    result = network_service.check_port("127.0.0.1", port, timeout_s=0.5)
    assert result.open is False
    assert result.error


def test_check_port_invalid_host(network_service):
    result = network_service.check_port("bad host; rm", 80)
    assert result.open is False
    assert "Invalid host" in result.error


def test_check_port_invalid_port(network_service):
    result = network_service.check_port("127.0.0.1", 70000)
    assert result.open is False
    assert "Invalid port" in result.error


def test_ping_localhost_returns_result(network_service):
    result = network_service.ping("127.0.0.1", timeout_ms=1000)
    assert result.host == "127.0.0.1"
    assert isinstance(result.success, bool)


def test_ping_invalid_host(network_service):
    result = network_service.ping("not a host!")
    assert result.success is False
    assert "Invalid host" in result.error


def test_ping_series_aggregates(network_service):
    result = network_service.ping_series("127.0.0.1", count=2, timeout_ms=1000)
    assert result.sent == 2
    assert 0 <= result.received <= 2
    assert 0 <= result.loss_percent <= 100


def test_list_adapters_reports_capabilities_honestly(network_service):
    adapters = network_service.list_adapters()
    assert len(adapters) >= 4
    by_id = {adapter.info.adapter_id: adapter.info.capability for adapter in adapters}
    # Implemented adapters report IMPLEMENTED; the rest stay NOT_AVAILABLE.
    assert by_id["modbus_tcp"] == AdapterCapability.IMPLEMENTED
    assert by_id["mqtt"] == AdapterCapability.IMPLEMENTED
    assert by_id["opc_ua"] == AdapterCapability.NOT_AVAILABLE
    assert by_id["modbus_rtu"] == AdapterCapability.NOT_AVAILABLE


# -- regression tests after independent review ---------------------------------


def test_ping_series_aggregation_deterministic(network_service, monkeypatch):
    from afet.domain.network import PingResult
    from afet.infrastructure.network import adapters as net

    results = iter(
        [
            PingResult(host="h", success=True, rtt_ms=10.0),
            PingResult(host="h", success=False, error="timeout"),
            PingResult(host="h", success=True, rtt_ms=30.0),
            PingResult(host="h", success=False, error="timeout"),
        ]
    )
    monkeypatch.setattr(net, "ping_once", lambda host, timeout_ms: next(results))
    series = network_service.ping_series("h", count=4)
    assert series.sent == 4
    assert series.received == 2
    assert series.loss_percent == 50.0
    assert series.min_ms == 10.0
    assert series.avg_ms == 20.0
    assert series.max_ms == 30.0


def test_ping_series_stops_when_interrupted(network_service, monkeypatch):
    from afet.domain.network import PingResult
    from afet.infrastructure.network import adapters as net

    calls = {"count": 0}

    def fake_ping(host, timeout_ms):
        calls["count"] += 1
        return PingResult(host=host, success=True, rtt_ms=5.0)

    monkeypatch.setattr(net, "ping_once", fake_ping)
    series = network_service.ping_series("h", count=10, should_stop=lambda: calls["count"] >= 2)
    assert series.sent == 2
    assert series.received == 2


def test_log_injection_is_sanitized(tmp_path):
    from afet.infrastructure.logging.setup import get_comm_logger

    logger = get_comm_logger(tmp_path)
    service = NetworkService(logger)
    service.ping("evil\n2026-12-18 | INFO | afet.comm | FORGED ENTRY")
    content = (tmp_path / "comm.log").read_text(encoding="utf-8")
    assert "\\n" in content  # newline escaped, not a real line break
    forged_lines = [line for line in content.splitlines() if "FORGED ENTRY" in line]
    assert len(forged_lines) == 1
    assert "PING evil" in forged_lines[0]
