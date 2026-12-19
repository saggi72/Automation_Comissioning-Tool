"""MQTT adapter — read-only baseline implementation.

Uses paho-mqtt when installed. Subscribes to topics and keeps the latest
payload per topic; never publishes commands or changes device state.
"""

from __future__ import annotations

import logging
import time
from datetime import UTC, datetime

from afet.domain.adapters import (
    AdapterCapability,
    AdapterError,
    AdapterInfo,
    ConnectionState,
    DiagnosticEvent,
    ProtocolAdapter,
    ReadResult,
)

logger = logging.getLogger(__name__)


class MqttAdapter(ProtocolAdapter):
    """Read-only MQTT subscriber."""

    def __init__(self) -> None:
        self._info = AdapterInfo(
            adapter_id="mqtt",
            version="1.0.0",
            vendor="AFET",
            supported_protocols=("MQTT",),
            supported_operations=("subscribe", "read_latest"),
            dependencies=("paho-mqtt",),
            capability=AdapterCapability.IMPLEMENTED,
        )
        self._client = None
        self._state = ConnectionState.DISCONNECTED
        self._events: list[DiagnosticEvent] = []
        self._latest: dict[str, str] = {}
        self._topics: list[str] = []

    # -- metadata --------------------------------------------------------
    @property
    def info(self) -> AdapterInfo:
        return self._info

    def is_available(self) -> bool:
        try:
            import paho.mqtt.client  # noqa: F401
        except ImportError:
            return False
        return True

    # -- connection lifecycle -------------------------------------------
    @property
    def state(self) -> ConnectionState:
        return self._state

    def connect(self, host: str, port: int = 1883, **options) -> None:
        if not self.is_available():
            raise AdapterError("paho-mqtt is not installed")
        if not host or not isinstance(port, int) or not 1 <= port <= 65535:
            raise AdapterError(f"Invalid endpoint: {host}:{port}")
        self._state = ConnectionState.CONNECTING
        self._event("INFO", f"Connecting to {host}:{port}")
        try:
            import paho.mqtt.client as mqtt

            client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=options.get("client_id", ""))
            client.on_connect = self._on_connect
            client.on_message = self._on_message
            client.on_disconnect = self._on_disconnect
            client.connect(host, port, keepalive=options.get("keepalive", 30))
            client.loop_start()
            deadline = time.monotonic() + options.get("timeout", 5)
            while self._state == ConnectionState.CONNECTING and time.monotonic() < deadline:
                time.sleep(0.05)
            if self._state != ConnectionState.CONNECTED:
                client.loop_stop()
                raise AdapterError(f"Cannot connect to {host}:{port}")
            self._client = client
        except AdapterError:
            self._state = ConnectionState.ERROR
            raise
        except Exception as error:
            self._state = ConnectionState.ERROR
            self._event("ERROR", f"Connection failed: {error}")
            raise AdapterError(f"Connection failed: {error}") from error

    def disconnect(self) -> None:
        if self._client is not None:
            try:
                self._client.loop_stop()
                self._client.disconnect()
            except Exception:
                pass
            self._client = None
        if self._state != ConnectionState.DISCONNECTED:
            self._event("INFO", "Disconnected")
        self._state = ConnectionState.DISCONNECTED

    # -- read-only operations -------------------------------------------
    def subscribe(self, topic: str) -> None:
        """Subscribe to a topic (read-only)."""
        if self._state != ConnectionState.CONNECTED or self._client is None:
            raise AdapterError("Not connected")
        if not topic:
            raise AdapterError("Topic must not be empty")
        self._client.subscribe(topic)
        if topic not in self._topics:
            self._topics.append(topic)
        self._event("INFO", f"Subscribed to {topic}")

    def read(self, address: int = 0, count: int = 1, **options) -> ReadResult:
        """Return the latest payload for a topic.

        Options: ``topic`` = topic name. The ``address``/``count`` arguments
        are unused and kept for interface compatibility.
        """
        if self._state != ConnectionState.CONNECTED:
            raise AdapterError("Not connected")
        topic = options.get("topic", "")
        if not topic:
            raise AdapterError("Topic is required")
        if topic not in self._latest:
            raise AdapterError(f"No message received yet on {topic}")
        payload = self._latest[topic]
        return ReadResult(values=[payload], unit="payload", elapsed_ms=0.0, simulated=False)

    # -- diagnostics -----------------------------------------------------
    def diagnostics(self) -> list[DiagnosticEvent]:
        return list(self._events)

    # -- callbacks -------------------------------------------------------
    def _on_connect(self, client, userdata, flags, reason_code, properties=None) -> None:
        if reason_code == 0:
            self._state = ConnectionState.CONNECTED
            self._event("INFO", "Connected")
        else:
            self._state = ConnectionState.ERROR
            self._event("ERROR", f"Connect refused: {reason_code}")

    def _on_message(self, client, userdata, message) -> None:
        try:
            payload = message.payload.decode("utf-8", errors="replace")
        except Exception:
            payload = repr(message.payload)
        self._latest[message.topic] = payload
        self._event("INFO", f"Message on {message.topic}: {payload[:80]}")

    def _on_disconnect(self, client, userdata, flags, reason_code, properties=None) -> None:
        if self._state == ConnectionState.CONNECTED:
            self._event("WARNING", f"Disconnected: {reason_code}")
        self._state = ConnectionState.DISCONNECTED

    def _event(self, level: str, message: str) -> None:
        event = DiagnosticEvent(timestamp=datetime.now(UTC), level=level, message=message)
        self._events.append(event)
        if len(self._events) > 200:
            self._events = self._events[-200:]
        logger.info("mqtt %s %s", level, message)
