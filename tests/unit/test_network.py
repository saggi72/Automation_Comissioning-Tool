"""Unit tests for network domain and infrastructure helpers."""

from __future__ import annotations

import pytest

from afet.domain.adapters import AdapterCapability, build_default_registry
from afet.infrastructure.network.adapters import parse_ping_rtt, validate_host


def test_validate_host_accepts_ipv4():
    assert validate_host("192.168.1.10") == "192.168.1.10"


def test_validate_host_accepts_ipv6():
    assert validate_host("::1") == "::1"


def test_validate_host_rejects_leading_dash():
    with pytest.raises(ValueError):
        validate_host("-n")


def test_validate_host_accepts_hostname():
    assert validate_host("plc-01.factory.local") == "plc-01.factory.local"


def test_validate_host_rejects_injection():
    with pytest.raises(ValueError):
        validate_host("8.8.8.8 & calc.exe")
    with pytest.raises(ValueError):
        validate_host("host; rm -rf /")
    with pytest.raises(ValueError):
        validate_host("")


def test_parse_ping_rtt_english():
    output = "Reply from 127.0.0.1: bytes=32 time<1ms TTL=128"
    assert parse_ping_rtt(output) == 1.0


def test_parse_ping_rtt_with_decimal():
    output = "Reply from 192.168.1.1: bytes=32 time=12.5ms TTL=64"
    assert parse_ping_rtt(output) == 12.5


def test_parse_ping_rtt_vietnamese_locale():
    output = "Hồi đáp từ 127.0.0.1: byte=32 thời gian<1ms TTL=128"
    assert parse_ping_rtt(output) == 1.0


def test_parse_ping_rtt_missing():
    assert parse_ping_rtt("Request timed out.") is None


def test_parse_ping_rtt_german_locale_fallback():
    output = "Antwort von 127.0.0.1: Bytes=32 Zeit<1ms TTL=128"
    assert parse_ping_rtt(output) == 1.0


def test_registry_rejects_duplicate_registration():
    registry = build_default_registry()
    with pytest.raises(ValueError):
        registry.register(registry.get("modbus_tcp"))


def test_default_registry_declares_protocols_honestly():
    registry = build_default_registry()
    adapters = registry.all()
    assert len(adapters) >= 4
    ids = {adapter.info.adapter_id for adapter in adapters}
    assert {"modbus_tcp", "modbus_rtu", "opc_ua", "mqtt"} <= ids
    # Implemented adapters report IMPLEMENTED; the rest stay NOT_AVAILABLE.
    implemented = {"modbus_tcp", "mqtt", "opc_ua"}
    for adapter in adapters:
        if adapter.info.adapter_id in implemented:
            assert adapter.info.capability == AdapterCapability.IMPLEMENTED
        else:
            assert adapter.info.capability == AdapterCapability.NOT_AVAILABLE
            assert adapter.is_available() is False


def test_registry_get():
    registry = build_default_registry()
    adapter = registry.get("modbus_tcp")
    assert adapter is not None
    assert adapter.info.supported_protocols == ("Modbus TCP",)
    assert registry.get("unknown") is None
