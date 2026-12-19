"""Integration tests for the OPC UA adapter against a local simulator.

An asyncua server runs in a background thread on a free local port; the
adapter connects to it and reads node values. This proves the adapter
contract works over a real OPC UA exchange with a simulator — it is not
real hardware validation.
"""

from __future__ import annotations

import asyncio
import socket
import threading
import time

import pytest

pytest.importorskip("asyncua")

from afet.domain.adapters import (
    AdapterCapability,
    AdapterError,
    ConnectionState,
)
from afet.infrastructure.network.opc_ua import OpcUaAdapter


def _free_port() -> int:
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


@pytest.fixture()
def opcua_server():
    """Start an OPC UA server with a known variable."""
    from asyncua import Server

    port = _free_port()
    loop = asyncio.new_event_loop()
    holder: dict = {}

    async def serve() -> None:
        server = Server()
        await server.init()
        server.set_endpoint(f"opc.tcp://127.0.0.1:{port}")
        idx = await server.register_namespace("http://afet.test")
        obj = await server.nodes.objects.add_object(idx, "Machine")
        temperature = await obj.add_variable(idx, "Temperature", 42.5)
        await temperature.set_writable(False)
        holder["server"] = server
        holder["temperature_node"] = temperature.nodeid.to_string()
        await server.start()

    def run() -> None:
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(serve())
            loop.run_forever()
        except (asyncio.CancelledError, RuntimeError):
            pass

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    for _ in range(100):
        if "server" in holder:
            break
        time.sleep(0.1)
    time.sleep(0.3)
    yield port, holder.get("temperature_node", "")

    async def stop() -> None:
        server = holder.get("server")
        if server is not None:
            await server.stop()

    try:
        asyncio.run_coroutine_threadsafe(stop(), loop).result(timeout=5)
    except Exception:
        pass
    loop.call_soon_threadsafe(loop.stop)
    thread.join(timeout=5)
    loop.close()


def test_adapter_metadata_is_honest():
    adapter = OpcUaAdapter()
    assert adapter.info.adapter_id == "opc_ua"
    assert adapter.info.capability == AdapterCapability.IMPLEMENTED
    assert adapter.info.supported_operations == ("read_node",)


def test_read_node_value_from_simulator(opcua_server):
    port, node_id = opcua_server
    adapter = OpcUaAdapter()
    adapter.connect("127.0.0.1", port)
    try:
        assert adapter.state == ConnectionState.CONNECTED
        result = adapter.read(node_id=node_id)
        assert result.values == [42.5]
        assert result.unit == "node_value"
        assert result.simulated is False  # real OPC UA exchange with the simulator
    finally:
        adapter.disconnect()
    assert adapter.state == ConnectionState.DISCONNECTED


def test_read_without_connection_raises():
    adapter = OpcUaAdapter()
    with pytest.raises(AdapterError):
        adapter.read(node_id="ns=2;i=2")


def test_read_without_node_id_raises(opcua_server):
    port, _ = opcua_server
    adapter = OpcUaAdapter()
    adapter.connect("127.0.0.1", port)
    try:
        with pytest.raises(AdapterError):
            adapter.read()
    finally:
        adapter.disconnect()


def test_read_unknown_node_raises(opcua_server):
    port, _ = opcua_server
    adapter = OpcUaAdapter()
    adapter.connect("127.0.0.1", port)
    try:
        with pytest.raises(AdapterError):
            adapter.read(node_id="ns=99;i=9999")
    finally:
        adapter.disconnect()


def test_connect_to_closed_port_raises():
    adapter = OpcUaAdapter()
    with pytest.raises(AdapterError):
        adapter.connect("127.0.0.1", 1, timeout=1)
    assert adapter.state == ConnectionState.ERROR


def test_diagnostics_record_events(opcua_server):
    port, node_id = opcua_server
    adapter = OpcUaAdapter()
    adapter.connect("127.0.0.1", port)
    adapter.read(node_id=node_id)
    adapter.disconnect()
    events = adapter.diagnostics()
    assert any("Connected" in event.message for event in events)
    assert any("Read" in event.message for event in events)


def test_disconnect_is_idempotent():
    adapter = OpcUaAdapter()
    adapter.disconnect()
    adapter.disconnect()
    assert adapter.state == ConnectionState.DISCONNECTED


def test_registry_reports_opc_ua_as_implemented():
    from afet.domain.adapters import build_default_registry

    registry = build_default_registry()
    opcua = registry.get("opc_ua")
    assert opcua is not None
    assert opcua.info.capability == AdapterCapability.IMPLEMENTED
    for adapter_id in ("modbus_rtu", "profinet", "ethernet_ip"):
        adapter = registry.get(adapter_id)
        assert adapter is not None
        assert adapter.info.capability == AdapterCapability.NOT_AVAILABLE
        assert adapter.is_available() is False
