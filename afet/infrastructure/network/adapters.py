"""Network infrastructure adapters: ping, TCP port check, interface info.

All operations are read-only. Hosts are validated before use and external
commands are executed without a shell to prevent command injection.
"""

from __future__ import annotations

import ipaddress
import platform
import re
import socket
import subprocess
import time

from afet.domain.network import NetworkInterfaceInfo, PingResult, PortCheckResult

_HOSTNAME_RE = re.compile(r"^[A-Za-z0-9]([A-Za-z0-9\-\.]{0,253}[A-Za-z0-9])?$")


def validate_host(host: str) -> str:
    """Validate a hostname or IP address; raise ValueError when invalid."""
    host = (host or "").strip()
    if not host:
        raise ValueError("Host is required")
    try:
        ipaddress.ip_address(host)
        return host
    except ValueError:
        pass
    if not _HOSTNAME_RE.match(host):
        raise ValueError(f"Invalid host: {host}")
    return host


def _ping_command(host: str, timeout_ms: int) -> list[str]:
    system = platform.system().lower()
    if system == "windows":
        return ["ping", "-n", "1", "-w", str(timeout_ms), host]
    return ["ping", "-c", "1", "-W", str(max(timeout_ms // 1000, 1)), host]


_RTT_RE = re.compile(r"(?:time|thời gian)[=<]\s*(\d+(?:[.,]\d+)?)\s*ms", re.IGNORECASE)
_RTT_FALLBACK_RE = re.compile(r"(\d+(?:[.,]\d+)?)\s*ms", re.IGNORECASE)


def parse_ping_rtt(output: str) -> float | None:
    """Extract the RTT in milliseconds from ping output (any locale)."""
    match = _RTT_RE.search(output) or _RTT_FALLBACK_RE.search(output)
    if match:
        return float(match.group(1).replace(",", "."))
    return None


def ping_once(host: str, timeout_ms: int = 1000) -> PingResult:
    """Ping a host once. Returns a result object; never raises for network errors."""
    try:
        host = validate_host(host)
    except ValueError as error:
        return PingResult(host=host, success=False, error=str(error))
    try:
        completed = subprocess.run(
            _ping_command(host, timeout_ms),
            capture_output=True,
            text=True,
            errors="replace",
            timeout=max(timeout_ms / 1000 + 2, 3),
            shell=False,
        )
    except subprocess.TimeoutExpired:
        return PingResult(host=host, success=False, error="Ping timed out")
    except OSError as error:
        return PingResult(host=host, success=False, error=f"Ping failed: {error}")

    output = (completed.stdout or "") + (completed.stderr or "")
    rtt = parse_ping_rtt(output)
    success = completed.returncode == 0
    if success:
        return PingResult(host=host, success=True, rtt_ms=rtt)
    detail = next((line.strip() for line in output.splitlines() if line.strip()), "")
    return PingResult(host=host, success=False, error=detail or "Host unreachable")


def check_tcp_port(host: str, port: int, timeout_s: float = 2.0) -> PortCheckResult:
    """Check whether a TCP port accepts connections."""
    try:
        host = validate_host(host)
    except ValueError as error:
        return PortCheckResult(host=host, port=port, open=False, error=str(error))
    if not 1 <= port <= 65535:
        return PortCheckResult(host=host, port=port, open=False, error=f"Invalid port: {port}")
    if timeout_s <= 0:
        return PortCheckResult(host=host, port=port, open=False, error=f"Invalid timeout: {timeout_s}")

    start = time.perf_counter()
    try:
        with socket.create_connection((host, port), timeout=timeout_s):
            elapsed = (time.perf_counter() - start) * 1000
            return PortCheckResult(host=host, port=port, open=True, response_ms=round(elapsed, 2))
    except (OSError, ValueError) as error:
        return PortCheckResult(host=host, port=port, open=False, error=str(error))


def list_interfaces() -> list[NetworkInterfaceInfo]:
    """List network interfaces with addresses (psutil, with stdlib fallback)."""
    try:
        import psutil
    except ImportError:  # pragma: no cover - depends on environment
        return _list_interfaces_stdlib()

    try:
        stats = psutil.net_if_stats()
        addresses = psutil.net_if_addrs()
    except psutil.Error:  # pragma: no cover - depends on OS state
        return _list_interfaces_stdlib()

    interfaces: list[NetworkInterfaceInfo] = []
    for name, addr_list in addresses.items():
        stat = stats.get(name)
        info = NetworkInterfaceInfo(
            name=name,
            is_up=bool(stat.isup) if stat else False,
            speed_mbps=stat.speed if stat and stat.speed > 0 else None,
        )
        for addr in addr_list:
            if addr.family == socket.AF_INET:
                info.ipv4.append(addr.address)
                info.netmask.append(addr.netmask or "")
            elif getattr(psutil, "AF_LINK", None) is not None and addr.family == psutil.AF_LINK:
                info.mac = addr.address
        interfaces.append(info)
    return sorted(interfaces, key=lambda item: item.name)


def _list_interfaces_stdlib() -> list[NetworkInterfaceInfo]:
    """Minimal fallback: hostname and its resolved IPv4 addresses."""
    try:
        hostname = socket.gethostname()
        addresses = socket.gethostbyname_ex(hostname)[2]
    except OSError:
        addresses = []
    return [NetworkInterfaceInfo(name=socket.gethostname(), is_up=True, ipv4=addresses)]
