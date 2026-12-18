"""Protocol adapter interface and registry.

Adapters declare their capability honestly. A protocol adapter that has not
been implemented must report NOT_AVAILABLE — never claim support just because
an interface exists.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum


class AdapterCapability(str, Enum):
    """Honest capability levels for adapters."""

    IMPLEMENTED = "IMPLEMENTED"
    PARTIALLY_IMPLEMENTED = "PARTIALLY_IMPLEMENTED"
    SIMULATED = "SIMULATED"
    NOT_AVAILABLE = "NOT_AVAILABLE"
    NOT_VERIFIED = "NOT_VERIFIED"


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


class DeclaredProtocolAdapter(ProtocolAdapter):
    """A protocol adapter that is declared but not implemented yet."""

    def __init__(self, info: AdapterInfo):
        self._info = info

    @property
    def info(self) -> AdapterInfo:
        return self._info

    def is_available(self) -> bool:
        return False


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
    """Registry with the protocol adapters planned for AFET.

    None of the industrial protocol adapters are implemented yet; they are
    declared as NOT_AVAILABLE so the UI reports the truth.
    """
    registry = AdapterRegistry()
    declared = [
        AdapterInfo(
            adapter_id="modbus_tcp",
            version="0.0.0",
            vendor="AFET",
            supported_protocols=("Modbus TCP",),
            supported_operations=("read",),
            capability=AdapterCapability.NOT_AVAILABLE,
        ),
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
            adapter_id="mqtt",
            version="0.0.0",
            vendor="AFET",
            supported_protocols=("MQTT",),
            supported_operations=("subscribe",),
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
