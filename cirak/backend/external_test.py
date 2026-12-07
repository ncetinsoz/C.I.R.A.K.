"""
Layer 7: External Network & Internet Connectivity test.
Verifies WAN exit, NAT, firewall policy, and HTTP reachability (HTTP 200/204 OK).
"""

import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Optional
from cirak import config
from cirak.backend.base import BaseTest
from cirak.backend.network_detector import NetworkDetector
from cirak.core.models import TestResult, TestStatus


class ExternalTest(BaseTest):
    """Diagnoses WAN internet reachability and optional internal HTTP portal availability."""

    def __init__(
        self,
        target_url: Optional[str] = None,
        interface: Optional[str] = None,
        timeout_sec: float = 2.5,
        simulate: bool = False,
        internal_url: Optional[str] = None,
    ):
        iface = interface or NetworkDetector.get_active_interface()
        super().__init__(name="6. Erişim Testi (İç & Dış Ağ)", interface=iface, simulate=simulate)
        user_cfg = config.load_user_settings()
        self.target_url = (target_url or "").strip() or str(user_cfg.get("external_url") or config.DEFAULT_EXTERNAL_URL)
        if internal_url is not None:
            self.internal_url = internal_url.strip() or None
        else:
            self.internal_url = str(user_cfg.get("internal_campus_url") or "").strip() or None
        self.timeout_sec = timeout_sec

    @staticmethod
    def _is_placeholder_url(url: Optional[str]) -> bool:
        if not url:
            return True
        parsed = urllib.parse.urlparse(url if "://" in url else f"http://{url}")
        h = (parsed.hostname or "").lower().rstrip(".")
        return not h or h == "invalid" or h.endswith(".invalid")

    def run(self) -> TestResult:
        """Execute HTTP reachability probe against configured WAN (and optional LAN) endpoints."""
        start_time = time.time()

        if self.simulate:
            int_url = self.internal_url or "http://intranet.campus.example"
            summary = "İç Ağ: 200 OK (8.2 ms) | Dış Ağ: 200 OK (14.5 ms)"
            return self._create_result(
                status=TestStatus.PASSED,
                start_time=start_time,
                summary=summary,
                details={
                    "http_status": 200,
                    "latency_ms": 14.5,
                    "is_online": True,
                    "internal_url": int_url,
                    "internal_ok": True,
                    "internal_status": 200,
                    "internal_ms": 8.2,
                    "external_url": self.target_url,
                    "external_ok": True,
                    "external_status": 200,
                    "external_ms": 14.5,
                },
            )

        def probe_http(url: str) -> tuple[bool, int, float, str]:
            try:
                t0 = time.perf_counter()
                req = urllib.request.Request(
                    url,
                    headers={"User-Agent": "CIRAK-Handheld-Tester/0.4"},
                )
                with urllib.request.urlopen(req, timeout=self.timeout_sec) as resp:
                    status_code = int(resp.getcode() or 0)
                    lat_ms = (time.perf_counter() - t0) * 1000.0
                    return True, status_code, lat_ms, ""
            except urllib.error.HTTPError as exc:
                lat_ms = (time.perf_counter() - t0) * 1000.0
                code = int(exc.code or 0)
                return (200 <= code < 400), code, lat_ms, str(exc)
            except Exception as exc:
                return False, 0, 0.0, str(exc)

        ext_ok, ext_code, ext_ms, ext_err = probe_http(self.target_url)

        has_real_internal = not self._is_placeholder_url(self.internal_url)
        if has_real_internal and self.internal_url:
            int_ok, int_code, int_ms, int_err = probe_http(self.internal_url)
            if int_ok and ext_ok:
                status = TestStatus.PASSED
                summary = f"İç Ağ: {int_ms:.0f} ms | Dış Ağ: {ext_ms:.0f} ms"
            elif int_ok or ext_ok:
                status = TestStatus.WARNING
                p_int = f"İç Ağ: {int_ms:.0f} ms" if int_ok else "İç Ağ: Hata"
                p_ext = f"Dış Ağ: {ext_ms:.0f} ms" if ext_ok else "Dış Ağ: Hata"
                summary = f"{p_int} | {p_ext}"
            else:
                status = TestStatus.FAILED
                summary = f"Erişim Hatası (İç: {int_err[:20]}, Dış: {ext_err[:20]})"

            return self._create_result(
                status=status,
                start_time=start_time,
                summary=summary,
                details={
                    "http_status": ext_code or int_code,
                    "latency_ms": round(ext_ms if ext_ok else int_ms, 1),
                    "is_online": ext_ok,
                    "internal_url": self.internal_url,
                    "internal_ok": int_ok,
                    "internal_status": int_code,
                    "internal_ms": round(int_ms, 1),
                    "external_url": self.target_url,
                    "external_ok": ext_ok,
                    "external_status": ext_code,
                    "external_ms": round(ext_ms, 1),
                },
            )

        if ext_ok:
            status = TestStatus.PASSED
            summary = f"Dış Ağ ({self.target_url}): {ext_code} OK ({ext_ms:.0f} ms)"
        else:
            status = TestStatus.FAILED
            summary = f"Dış Ağ Erişim Hatası ({ext_err[:36]})"

        return self._create_result(
            status=status,
            start_time=start_time,
            summary=summary,
            details={
                "http_status": ext_code,
                "latency_ms": round(ext_ms, 1),
                "is_online": ext_ok,
                "internal_url": self.internal_url or "",
                "internal_ok": None,
                "internal_status": 0,
                "internal_ms": 0.0,
                "external_url": self.target_url,
                "external_ok": ext_ok,
                "external_status": ext_code,
                "external_ms": round(ext_ms, 1),
            },
        )
