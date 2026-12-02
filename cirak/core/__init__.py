"""
Core components: Data models, Signals, and Worker threads.
"""

from cirak.core.models import (
    TestStatus,
    TestResult,
    PhysicalLinkInfo,
    LLDPInfo,
    DHCPInfo,
    PingResult,
    DNSResult,
    ExternalResult,
    AutoTestReport,
    ARPDevice,
    WiFiNetwork,
)
try:
    from cirak.core.signals import (
        NetworkSignals,
        AutoTestSignals,
        DiscoverySignals,
        RogueSignals,
    )
    from cirak.core.worker import BaseWorker, WorkerSignals
except ImportError:
    NetworkSignals = None  # type: ignore[assignment,misc]
    AutoTestSignals = None  # type: ignore[assignment,misc]
    DiscoverySignals = None  # type: ignore[assignment,misc]
    RogueSignals = None  # type: ignore[assignment,misc]
    BaseWorker = None  # type: ignore[assignment,misc]
    WorkerSignals = None  # type: ignore[assignment,misc]

__all__ = [
    "TestStatus",
    "TestResult",
    "PhysicalLinkInfo",
    "LLDPInfo",
    "DHCPInfo",
    "PingResult",
    "DNSResult",
    "ExternalResult",
    "AutoTestReport",
    "ARPDevice",
    "WiFiNetwork",
    "NetworkSignals",
    "AutoTestSignals",
    "DiscoverySignals",
    "RogueSignals",
    "BaseWorker",
    "WorkerSignals",
]
