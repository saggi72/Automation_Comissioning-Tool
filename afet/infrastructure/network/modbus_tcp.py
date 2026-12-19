"""Modbus TCP adapter — read-only baseline implementation.

Uses pymodbus when installed. Reads holding and input registers only;
never writes coils, registers or device configuration.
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

MAX_READ_COUNT = 125  # Modbus limit for holding/input registers


class ModbusTcpAdapter(ProtocolAdapter):
    """Read-only Modbus TCP client."""

    def __init__(self) -> None:
        self._info = AdapterInfo(
            adapter_id="modbus_tcp",
            version="1.0.0",
            vendor="AFET",
            supported_protocols=("Modbus TCP",),
            supported_operations=("read_holding_registers", "read_input_registers"),
            dependencies=("pymodbus",),
            capability=AdapterCapability.IMPLEMENTED,
        )
        self._client = None
        self._state = ConnectionState.DISCONNECTED
        self._events: list[DiagnosticEvent] = []
        self._host = ""
        self._port = 502

    # -- metadata --------------------------------------------------------
    @property
    def info(self) -> AdapterInfo:
        return self._info

    def is_available(self) -> bool:
        try:
            import pymodbus  # noqa: F401
        except ImportError:
            return False
        return True

    # -- connection lifecycle -------------------------------------------
    @property
    def state(self) -> ConnectionState:
        return self._state

    def connect(self, host: str, port: int = 502, **options) -> None:
        if not self.is_available():
            raise AdapterError("pymodbus is not installed")
        if not host or not isinstance(port, int) or not 1 <= port <= 65535:
            raise AdapterError(f"Invalid endpoint: {host}:{port}")
        self._state = ConnectionState.CONNECTING
        self._event("INFO", f"Connecting to {host}:{port}")
        try:
            from pymodbus.client import ModbusTcpClient

            self._client = ModbusTcpClient(host, port=port, timeout=options.get("timeout", 3))
            if not self._client.connect():
                raise AdapterError(f"Cannot connect to {host}:{port}")
            self._host = host
            self._port = port
            self._state = ConnectionState.CONNECTED
            self._event("INFO", f"Connected to {host}:{port}")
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
                self._client.close()
            except Exception:
                pass
            self._client = None
        if self._state != ConnectionState.DISCONNECTED:
            self._event("INFO", "Disconnected")
        self._state = ConnectionState.DISCONNECTED

    # -- read-only operations -------------------------------------------
    def read(self, address: int, count: int = 1, **options) -> ReadResult:
        """Read holding registers (default) or input registers.

        Options: ``register_type`` = "holding" (default) | "input",
        ``unit`` = Modbus unit/slave id (default 1).
        """
        if self._state != ConnectionState.CONNECTED or self._client is None:
            raise AdapterError("Not connected")
        if address < 0 or count < 1 or count > MAX_READ_COUNT:
            raise AdapterError(f"Invalid read range: address={address}, count={count}")
        register_type = options.get("register_type", "holding")
        unit = options.get("unit", 1)
        started = time.perf_counter()
        try:
            # pymodbus >= 3.10 uses device_id; older versions use slave
            unit_kwarg = {"device_id": unit}
            try:
                if register_type == "input":
                    response = self._client.read_input_registers(address, count=count, **unit_kwarg)
                else:
                    response = self._client.read_holding_registers(address, count=count, **unit_kwarg)
            except TypeError:
                unit_kwarg = {"slave": unit}
                if register_type == "input":
                    response = self._client.read_input_registers(address, count=count, **unit_kwarg)
                else:
                    response = self._client.read_holding_registers(address, count=count, **unit_kwarg)
            if response.isError():
                raise AdapterError(f"Modbus error response: {response}")
            values = list(response.registers)
        except AdapterError:
            self._event("ERROR", f"Read failed at {address}+{count}")
            raise
        except Exception as error:
            self._event("ERROR", f"Read failed: {error}")
            raise AdapterError(f"Read failed: {error}") from error
        elapsed_ms = (time.perf_counter() - started) * 1000.0
        self._event("INFO", f"Read {count} register(s) at {address} in {elapsed_ms:.1f} ms")
        return ReadResult(values=values, unit="register", elapsed_ms=elapsed_ms, simulated=False)

    # -- diagnostics -----------------------------------------------------
    def diagnostics(self) -> list[DiagnosticEvent]:
        return list(self._events)

    def _event(self, level: str, message: str) -> None:
        event = DiagnosticEvent(timestamp=datetime.now(UTC), level=level, message=message)
        self._events.append(event)
        if len(self._events) > 200:
            self._events = self._events[-200:]
        logger.info("modbus_tcp %s %s", level, message)
