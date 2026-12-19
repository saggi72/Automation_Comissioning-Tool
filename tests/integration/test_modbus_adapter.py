"""Integration tests for the Modbus TCP adapter against a local simulator.

A pymodbus server runs in a background thread on a free local port; the
adapter connects to it and reads registers. This proves the adapter
contract works over a real Modbus TCP exchange with a simulator — it is
not real hardware validation.
"""

from __future__ import annotations

import asyncio
import socket
import threading
import time

import pytest

pymodbus = pytest.importorskip("pymodbus")

from afet.domain.adapters import (
    AdapterCapability,
    AdapterError,
    ConnectionState,
)
from afet.infrastructure.network.modbus_tcp import ModbusTcpAdapter


def _free_port() -> int:
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


@pytest.fixture()
def modbus_server():
    """Start a Modbus TCP server with known register values."""
    from pymodbus.datastore import (
        ModbusDeviceContext,
        ModbusSequentialDataBlock,
        ModbusServerContext,
    )
    from pymodbus.server import ModbusTcpServer

    # Holding registers 1..10 = 100, 101, ... ; input registers 1..5 = 200, 201, ...
    holding = ModbusSequentialDataBlock(1, [100 + i for i in range(10)])
    inputs = ModbusSequentialDataBlock(1, [200 + i for i in range(5)])
    device = ModbusDeviceContext(hr=holding, ir=inputs)
    context = ModbusServerContext(devices=device, single=True)

    port = _free_port()
    loop = asyncio.new_event_loop()
    holder: dict = {}

    async def serve() -> None:
        server = ModbusTcpServer(context, address=("127.0.0.1", port))
        holder["server"] = server
        await server.serve_forever()

    def run() -> None:
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(serve())
        except (asyncio.CancelledError, RuntimeError):
            pass  # loop stopped during shutdown

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    time.sleep(0.5)
    yield port
    loop.call_soon_threadsafe(loop.stop)
    thread.join(timeout=5)
    loop.close()


def test_adapter_metadata_is_honest():
    adapter = ModbusTcpAdapter()
    assert adapter.info.adapter_id == "modbus_tcp"
    assert adapter.info.capability == AdapterCapability.IMPLEMENTED
    assert adapter.info.supported_operations == (
        "read_holding_registers",
        "read_input_registers",
    )


def test_read_holding_registers_from_simulator(modbus_server):
    adapter = ModbusTcpAdapter()
    adapter.connect("127.0.0.1", modbus_server)
    try:
        assert adapter.state == ConnectionState.CONNECTED
        result = adapter.read(0, count=3)
        assert result.values == [100, 101, 102]
        assert result.simulated is False  # real Modbus TCP exchange with the simulator
        assert result.elapsed_ms >= 0
    finally:
        adapter.disconnect()
    assert adapter.state == ConnectionState.DISCONNECTED


def test_read_input_registers_from_simulator(modbus_server):
    adapter = ModbusTcpAdapter()
    adapter.connect("127.0.0.1", modbus_server)
    try:
        result = adapter.read(0, count=2, register_type="input")
        assert result.values == [200, 201]
    finally:
        adapter.disconnect()


def test_read_without_connection_raises():
    adapter = ModbusTcpAdapter()
    with pytest.raises(AdapterError):
        adapter.read(0)


def test_invalid_read_range_raises(modbus_server):
    adapter = ModbusTcpAdapter()
    adapter.connect("127.0.0.1", modbus_server)
    try:
        with pytest.raises(AdapterError):
            adapter.read(-1)
        with pytest.raises(AdapterError):
            adapter.read(0, count=0)
        with pytest.raises(AdapterError):
            adapter.read(0, count=126)
    finally:
        adapter.disconnect()


def test_connect_to_closed_port_raises():
    adapter = ModbusTcpAdapter()
    with pytest.raises(AdapterError):
        adapter.connect("127.0.0.1", 1, timeout=0.5)
    assert adapter.state == ConnectionState.ERROR


def test_diagnostics_record_events(modbus_server):
    adapter = ModbusTcpAdapter()
    adapter.connect("127.0.0.1", modbus_server)
    adapter.read(0, count=1)
    adapter.disconnect()
    events = adapter.diagnostics()
    assert len(events) >= 3  # connecting, connected, read, disconnected
    assert any("Connected" in event.message for event in events)
    assert any("Read" in event.message for event in events)


def test_disconnect_is_idempotent():
    adapter = ModbusTcpAdapter()
    adapter.disconnect()
    adapter.disconnect()
    assert adapter.state == ConnectionState.DISCONNECTED


def test_registry_reports_modbus_tcp_as_implemented():
    from afet.domain.adapters import build_default_registry

    registry = build_default_registry()
    modbus = registry.get("modbus_tcp")
    assert modbus is not None
    assert modbus.info.capability == AdapterCapability.IMPLEMENTED
    # Other protocols stay honestly NOT_AVAILABLE
    for adapter_id in ("modbus_rtu", "opc_ua", "profinet", "ethernet_ip"):
        adapter = registry.get(adapter_id)
        assert adapter is not None
        assert adapter.info.capability == AdapterCapability.NOT_AVAILABLE
        assert adapter.is_available() is False
