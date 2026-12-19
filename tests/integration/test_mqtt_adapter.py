"""Integration tests for the MQTT adapter against a local broker.

An amqtt broker runs in a background thread on a free local port; the
adapter connects, subscribes, and receives a published message. This
proves the adapter contract works over a real MQTT exchange with a
simulator — it is not real hardware validation.
"""

from __future__ import annotations

import asyncio
import socket
import threading
import time

import pytest

pytest.importorskip("paho.mqtt.client")
amqtt = pytest.importorskip("amqtt")

from afet.domain.adapters import (
    AdapterCapability,
    AdapterError,
    ConnectionState,
)
from afet.infrastructure.network.mqtt import MqttAdapter


def _free_port() -> int:
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


@pytest.fixture()
def mqtt_broker():
    """Start an amqtt broker on a free local port."""
    from amqtt.broker import Broker

    port = _free_port()
    config = {
        "listeners": {
            "default": {
                "type": "tcp",
                "bind": f"127.0.0.1:{port}",
                "max_connections": 10,
            }
        },
        "sys_interval": 0,
        "auth": {"allow-anonymous": True},
        "topic-check": {"enabled": False},
    }
    loop = asyncio.new_event_loop()
    holder: dict = {}

    async def serve() -> None:
        broker = Broker(config)
        holder["broker"] = broker
        await broker.start()

    def run() -> None:
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(serve())
            loop.run_forever()
        except (asyncio.CancelledError, RuntimeError):
            pass

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    time.sleep(1.0)
    yield port

    async def stop() -> None:
        broker = holder.get("broker")
        if broker is not None:
            await broker.shutdown()

    try:
        asyncio.run_coroutine_threadsafe(stop(), loop).result(timeout=5)
    except Exception:
        pass
    loop.call_soon_threadsafe(loop.stop)
    thread.join(timeout=5)
    loop.close()


def test_adapter_metadata_is_honest():
    adapter = MqttAdapter()
    assert adapter.info.adapter_id == "mqtt"
    assert adapter.info.capability == AdapterCapability.IMPLEMENTED
    assert "subscribe" in adapter.info.supported_operations


def test_subscribe_and_read_latest(mqtt_broker):
    adapter = MqttAdapter()
    adapter.connect("127.0.0.1", mqtt_broker)
    try:
        assert adapter.state == ConnectionState.CONNECTED
        adapter.subscribe("afet/test/temperature")

        # Publish a message with a separate client
        import paho.mqtt.client as mqtt

        publisher = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="afet-test-publisher")
        publisher.connect("127.0.0.1", mqtt_broker)
        publisher.loop_start()
        time.sleep(0.3)
        publisher.publish("afet/test/temperature", "42.5")
        time.sleep(0.5)
        publisher.loop_stop()
        publisher.disconnect()

        result = adapter.read(topic="afet/test/temperature")
        assert result.values == ["42.5"]
        assert result.unit == "payload"
    finally:
        adapter.disconnect()
    assert adapter.state == ConnectionState.DISCONNECTED


def test_read_without_message_raises(mqtt_broker):
    adapter = MqttAdapter()
    adapter.connect("127.0.0.1", mqtt_broker)
    try:
        adapter.subscribe("afet/test/empty")
        with pytest.raises(AdapterError):
            adapter.read(topic="afet/test/empty")
    finally:
        adapter.disconnect()


def test_read_without_connection_raises():
    adapter = MqttAdapter()
    with pytest.raises(AdapterError):
        adapter.read(topic="x")


def test_subscribe_without_connection_raises():
    adapter = MqttAdapter()
    with pytest.raises(AdapterError):
        adapter.subscribe("x")


def test_connect_to_closed_port_raises():
    adapter = MqttAdapter()
    with pytest.raises(AdapterError):
        adapter.connect("127.0.0.1", 1, timeout=1)
    assert adapter.state == ConnectionState.ERROR


def test_diagnostics_record_events(mqtt_broker):
    adapter = MqttAdapter()
    adapter.connect("127.0.0.1", mqtt_broker)
    adapter.subscribe("afet/test/diag")
    adapter.disconnect()
    events = adapter.diagnostics()
    assert any("Connected" in event.message for event in events)
    assert any("Subscribed" in event.message for event in events)


def test_registry_reports_mqtt_as_implemented():
    from afet.domain.adapters import build_default_registry

    registry = build_default_registry()
    mqtt_adapter = registry.get("mqtt")
    assert mqtt_adapter is not None
    assert mqtt_adapter.info.capability == AdapterCapability.IMPLEMENTED
    for adapter_id in ("modbus_rtu", "opc_ua", "profinet", "ethernet_ip"):
        adapter = registry.get(adapter_id)
        assert adapter is not None
        assert adapter.info.capability == AdapterCapability.NOT_AVAILABLE
