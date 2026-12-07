"""
Layer 7: DNS Name Resolution & Server Latency test.
Measures lookup time for local campus domains and internet hosts.
"""

from pathlib import Path
import socket
import time
from typing import Optional, List
from cirak.backend.base import BaseTest
from cirak.backend.network_detector import NetworkDetector
from cirak.core.models import TestResult, TestStatus, DNSResult
from cirak import config


class DNSTest(BaseTest):
    """Diagnoses real DNS resolution latency and server health."""

    def __init__(
        self,
        domain: Optional[str] = None,
        interface: Optional[str] = None,
        simulate: bool = False,
        fallback_domain: Optional[str] = None,
    ):
        iface = interface or NetworkDetector.get_active_interface()
        super().__init__(name="5. DNS Çözümleme", interface=iface, simulate=simulate)
        user_cfg = config.load_user_settings()
        self.domain = (domain or "").strip() or str(user_cfg.get("dns_target") or config.DEFAULT_DNS_TARGET)
        self.fallback_domain = (
            (fallback_domain or "").strip()
            or str(user_cfg.get("fallback_dns_target") or config.FALLBACK_DNS_TARGET)
        )

    def get_configured_dns_servers(self) -> List[str]:
        if self.simulate:
            return ["198.51.100.10", "198.51.100.11"]
        servers = NetworkDetector.get_dns_servers()
        return servers or ["Sistem DNS"]

    def run(self) -> TestResult:
        """Run real DNS query and calculate round-trip latency."""
        start_time = time.time()
        dns_servers = self.get_configured_dns_servers()
        primary_dns = dns_servers[0] if dns_servers else "Sistem DNS"

        if self.simulate:
            summary = f"Sorgu: {self.domain} | DNS 1: {primary_dns} (4.2 ms)"
            return self._create_result(
                status=TestStatus.PASSED,
                start_time=start_time,
                summary=summary,
                details={
                    "domain": self.domain,
                    "resolved_ip": "198.51.100.15",
                    "latency_ms": 4.2,
                    "dns_server": primary_dns,
                }
            )

        t_query = time.perf_counter()
        try:
            resolved_ip = socket.gethostbyname(self.domain)
            latency_ms = (time.perf_counter() - t_query) * 1000.0

            summary = f"Sorgu: {self.domain} -> {resolved_ip} ({latency_ms:.1f} ms)"
            return self._create_result(
                status=TestStatus.PASSED,
                start_time=start_time,
                summary=summary,
                details={
                    "domain": self.domain,
                    "resolved_ip": resolved_ip,
                    "latency_ms": round(latency_ms, 2),
                    "dns_server": primary_dns,
                    "all_servers": dns_servers,
                }
            )
        except socket.gaierror as e:
            if self.fallback_domain and self.domain != self.fallback_domain:
                try:
                    t_fallback = time.perf_counter()
                    resolved_ip = socket.gethostbyname(self.fallback_domain)
                    latency_ms = (time.perf_counter() - t_fallback) * 1000.0
                    summary = f"Sorgu: {self.fallback_domain} -> {resolved_ip} ({latency_ms:.1f} ms)"
                    return self._create_result(
                        status=TestStatus.WARNING,
                        start_time=start_time,
                        summary=summary,
                        details={
                            "domain": self.fallback_domain,
                            "resolved_ip": resolved_ip,
                            "latency_ms": round(latency_ms, 2),
                            "dns_server": primary_dns,
                        }
                    )
                except Exception:
                    pass
            return self._create_result(
                status=TestStatus.FAILED,
                start_time=start_time,
                summary=f"DNS Çözümlenemedi ({self.domain}): {e.strerror}",
                details={"domain": self.domain, "error": str(e), "dns_server": primary_dns}
            )
