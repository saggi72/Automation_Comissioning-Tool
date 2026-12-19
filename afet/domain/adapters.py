"""Protocol adapter interface and registry.

Adapters declare their capability honestly. A protocol adapter that has not
been implemented must report NOT_AVAILABLE — never claim support just because
an interface exists.

The contract covers the full lifecycle: metadata, connection management,
read-only operations, diagnostic events and connection status. Baseline
adapters are read-only: they must never write parameters or change device
configuration.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class AdapterCapability(str, Enum):
    """Honest capability levels for adapters."""

    IMPLEMENTED = "IMPLEMENTED"
    PARTIALLY_IMPLEMENTED = "PARTIALLY_IMPLEMENTED"
    SIMULATED = "SIMULATED"
    NOT_AVAILABLE = "NOT_AVAILABLE"
    NOT_VERIFIED = "NOT_VERIFIED"


class ConnectionState(str, Enum):
    """Connection lifecycle states for a protocol adapter."""

    DISCONNECTED = "DISCONNECTED"
    CONNECTING = "CONNECTING"
    CONNECTED = "CONNECTED"
    ERROR = "ERROR"


class AdapterError(Exception):
    """Raised when an adapter operation fails."""


@dataclass(frozen=True)
class AdapterInfo:
    """Declared metadata for an adapter."""

    adapter_id: str
    version: str
    vendor: str
    supported_devices: tuple[str, ...] = ()
    supported_protocols: tuple[str, ...] = ()
    supported_operations: tuple[str, ...] = ()
    dependencies: tuple[str, ...] = ()
    capability: AdapterCapability = AdapterCapability.NOT_AVAILABLE


@dataclass(frozen=True)
class DiagnosticEvent:
    """A timestamped diagnostic event emitted by an adapter."""

    timestamp: datetime
    level: str  # INFO / WARNING / ERROR
    message: str


@dataclass
class ReadResult:
    """Result of a read-only operation."""

    values: list[int | float | str] = field(default_factory=list)
    unit: str = ""
    elapsed_ms: float = 0.0
    simulated: bool = False


class ProtocolAdapter(ABC):
    """Base interface for industrial protocol adapters.

    Implementations must be read-only by default and must never write
    parameters or change device configuration in the baseline.
    """

    @property
    @abstractmethod
    def info(self) -> AdapterInfo:
        """Return the adapter's declared metadata."""

    @abstractmethod
    def is_available(self) -> bool:
        """Return True only when the adapter can actually communicate."""

    # -- connection lifecycle -------------------------------------------
    @property
    @abstractmethod
    def state(self) -> ConnectionState:
        """Current connection state."""

    @abstractmethod
    def connect(self, host: str, port: int, **options) -> None:
        """Open a connection. Raises AdapterError on failure."""

    @abstractmethod
    def disconnect(self) -> None:
        """Close the connection. Safe to call when already disconnected."""

    # -- read-only operations -------------------------------------------
    @abstractmethod
    def read(self, address: int, count: int = 1, **options) -> ReadResult:
        """Read values from the device. Raises AdapterError on failure."""

    # -- diagnostics -----------------------------------------------------
    @abstractmethod
    def diagnostics(self) -> list[DiagnosticEvent]:
        """Return recent diagnostic events (newest last)."""


class DeclaredProtocolAdapter(ProtocolAdapter):
    """A protocol adapter that is declared but not implemented yet."""

    def __init__(self, info: AdapterInfo):
        self._info = info

    @property
    def info(self) -> AdapterInfo:
        return self._info

    def is_available(self) -> bool:
        return False

    @property
    def state(self) -> ConnectionState:
        return ConnectionState.DISCONNECTED

    def connect(self, host: str, port: int, **options) -> None:
        raise AdapterError(f"Adapter {self._info.adapter_id} is not implemented")

    def disconnect(self) -> None:
        return None

    def read(self, address: int, count: int = 1, **options) -> ReadResult:
        raise AdapterError(f"Adapter {self._info.adapter_id} is not implemented")

    def diagnostics(self) -> list[DiagnosticEvent]:
        return []


class AdapterRegistry:
    """Registry of known adapters."""

    def __init__(self) -> None:
        self._adapters: dict[str, ProtocolAdapter] = {}

    def register(self, adapter: ProtocolAdapter) -> None:
        adapter_id = adapter.info.adapter_id
        if adapter_id in self._adapters:
            raise ValueError(f"Adapter already registered: {adapter_id}")
        self._adapters[adapter_id] = adapter

    def get(self, adapter_id: str) -> ProtocolAdapter | None:
        return self._adapters.get(adapter_id)

    def all(self) -> list[ProtocolAdapter]:
        return list(self._adapters.values())


def build_default_registry() -> AdapterRegistry:
    """Registry with the protocol adapters available in AFET.

    Modbus TCP and MQTT are implemented (read-only). The remaining industrial
    protocol adapters are declared as NOT_AVAILABLE so the UI reports the truth.
    """
    from afet.infrastructure.network.modbus_tcp import ModbusTcpAdapter
    from afet.infrastructure.network.mqtt import MqttAdapter

    registry = AdapterRegistry()
    registry.register(ModbusTcpAdapter())
    registry.register(MqttAdapter())
    declared = [
        AdapterInfo(
            adapter_id="modbus_rtu",
            version="0.0.0",
            vendor="AFET",
            supported_protocols=("Modbus RTU",),
            supported_operations=("read",),
            capability=AdapterCapability.NOT_AVAILABLE,
        ),
        AdapterInfo(
            adapter_id="opc_ua",
            version="0.0.0",
            vendor="AFET",
            supported_protocols=("OPC UA",),
            supported_operations=("read",),
            capability=AdapterCapability.NOT_AVAILABLE,
        ),
        AdapterInfo(
            adapter_id="profinet",
            version="0.0.0",
            vendor="AFET",
            supported_protocols=("PROFINET",),
            supported_operations=("discovery",),
            capability=AdapterCapability.NOT_AVAILABLE,
        ),
        AdapterInfo(
            adapter_id="ethernet_ip",
            version="0.0.0",
            vendor="AFET",
            supported_protocols=("EtherNet/IP",),
            supported_operations=("discovery",),
            capability=AdapterCapability.NOT_AVAILABLE,
        ),
    ]
    for info in declared:
        registry.register(DeclaredProtocolAdapter(info))
    return registry
