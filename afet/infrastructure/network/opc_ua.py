"""OPC UA adapter — read-only baseline implementation.

Uses asyncua when installed. Reads node values only; never writes nodes,
changes subscriptions or modifies device configuration.

asyncua is asyncio-based, so the adapter keeps a private event loop in a
background thread for the lifetime of the connection.
"""

from __future__ import annotations

import asyncio
import logging
import threading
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


class OpcUaAdapter(ProtocolAdapter):
    """Read-only OPC UA client."""

    def __init__(self) -> None:
        self._info = AdapterInfo(
            adapter_id="opc_ua",
            version="1.0.0",
            vendor="AFET",
            supported_protocols=("OPC UA",),
            supported_operations=("read_node",),
            dependencies=("asyncua",),
            capability=AdapterCapability.IMPLEMENTED,
        )
        self._client = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._thread: threading.Thread | None = None
        self._state = ConnectionState.DISCONNECTED
        self._events: list[DiagnosticEvent] = []
        self._endpoint = ""

    # -- metadata --------------------------------------------------------
    @property
    def info(self) -> AdapterInfo:
        return self._info

    def is_available(self) -> bool:
        try:
            import asyncua  # noqa: F401
        except ImportError:
            return False
        return True

    # -- connection lifecycle -------------------------------------------
    @property
    def state(self) -> ConnectionState:
        return self._state

    def connect(self, host: str, port: int = 4840, **options) -> None:
        if not self.is_available():
            raise AdapterError("asyncua is not installed")
        if not host or not isinstance(port, int) or not 1 <= port <= 65535:
            raise AdapterError(f"Invalid endpoint: {host}:{port}")
        endpoint = options.get("endpoint") or f"opc.tcp://{host}:{port}"
        self._state = ConnectionState.CONNECTING
        self._event("INFO", f"Connecting to {endpoint}")
        try:
            from asyncua import Client

            loop = asyncio.new_event_loop()
            thread = threading.Thread(target=loop.run_forever, daemon=True)
            thread.start()
            client = Client(url=endpoint, timeout=options.get("timeout", 5))
            future = asyncio.run_coroutine_threadsafe(client.connect(), loop)
            future.result(timeout=options.get("timeout", 5) + 5)
            self._loop = loop
            self._thread = thread
            self._client = client
            self._endpoint = endpoint
            self._state = ConnectionState.CONNECTED
            self._event("INFO", f"Connected to {endpoint}")
        except AdapterError:
            self._state = ConnectionState.ERROR
            raise
        except Exception as error:
            self._state = ConnectionState.ERROR
            self._event("ERROR", f"Connection failed: {error}")
            raise AdapterError(f"Connection failed: {error}") from error

    def disconnect(self) -> None:
        if self._client is not None and self._loop is not None:
            try:
                future = asyncio.run_coroutine_threadsafe(self._client.disconnect(), self._loop)
                future.result(timeout=5)
            except Exception:
                pass
        if self._loop is not None:
            self._loop.call_soon_threadsafe(self._loop.stop)
            if self._thread is not None:
                self._thread.join(timeout=5)
            self._loop.close()
        self._client = None
        self._loop = None
        self._thread = None
        if self._state != ConnectionState.DISCONNECTED:
            self._event("INFO", "Disconnected")
        self._state = ConnectionState.DISCONNECTED

    # -- read-only operations -------------------------------------------
    def read(self, address: int = 0, count: int = 1, **options) -> ReadResult:
        """Read a node value.

        Options: ``node_id`` = OPC UA node id string (e.g. "ns=2;i=2").
        The ``address``/``count`` arguments are unused and kept for
        interface compatibility.
        """
        if self._state != ConnectionState.CONNECTED or self._client is None or self._loop is None:
            raise AdapterError("Not connected")
        node_id = options.get("node_id", "")
        if not node_id:
            raise AdapterError("node_id is required")
        started = time.perf_counter()
        try:
            node = self._client.get_node(node_id)
            future = asyncio.run_coroutine_threadsafe(node.read_value(), self._loop)
            value = future.result(timeout=options.get("timeout", 5))
        except AdapterError:
            raise
        except Exception as error:
            self._event("ERROR", f"Read failed for {node_id}: {error}")
            raise AdapterError(f"Read failed: {error}") from error
        elapsed_ms = (time.perf_counter() - started) * 1000.0
        self._event("INFO", f"Read {node_id} in {elapsed_ms:.1f} ms")
        return ReadResult(values=[value], unit="node_value", elapsed_ms=elapsed_ms, simulated=False)

    # -- diagnostics -----------------------------------------------------
    def diagnostics(self) -> list[DiagnosticEvent]:
        return list(self._events)

    def _event(self, level: str, message: str) -> None:
        event = DiagnosticEvent(timestamp=datetime.now(UTC), level=level, message=message)
        self._events.append(event)
        if len(self._events) > 200:
            self._events = self._events[-200:]
        logger.info("opc_ua %s %s", level, message)
