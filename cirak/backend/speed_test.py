"""
Throughput & Latency Speed Test Engine for Ç.I.R.A.K.
Measures real dual-stream network performance without synthetic throughput estimation:
  1. Internal Network (LAN iPerf3 server or configured internal HTTP payload stream)
  2. External Network (Global CDN Multi-Stream HTTP download)
Zero-estimation policy: If no iPerf3 server or sustained internal payload stream is reachable,
returns 0.0 Mbps and "Ölçülemedi (iPerf3 Hedefi Yok)" while honestly reporting ICMP and HTTP status.
"""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import json
import re
import shutil
import socket
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Optional, Callable
from cirak import config
from cirak.backend.network_detector import NetworkDetector


_MIN_INTERNAL_STREAM_BYTES = 1_048_576  # >= 1 MiB sustained payload required for HTTP Mbps


@dataclass
class SpeedTargetResult:
    target_name: str
    target_url: str
    host: str
    download_mbps: float = 0.0
    latency_ms: float = 0.0
    jitter_ms: float = 0.0
    packet_loss_pct: float = 0.0
    http_status: int = 0
    status_desc: str = "Bekliyor"


@dataclass
class DualSpeedTestReport:
    internal: SpeedTargetResult
    external: SpeedTargetResult
    total_duration_ms: float = 0.0


class SpeedTestEngine:
    """Executes real bandwidth throughput and latency diagnostics for LAN and WAN."""

    def __init__(
        self,
        internal_url: Optional[str] = None,
        external_url: Optional[str] = None,
        external_fallback_url: Optional[str] = None,
        interface: Optional[str] = None,
        simulate: bool = False,
        iperf_server: Optional[str] = None,
    ):
        user_cfg = config.load_user_settings()
        cfg_internal = str(user_cfg.get("internal_campus_url") or config.INTERNAL_CAMPUS_URL)
        cfg_external = str(user_cfg.get("external_url") or config.DEFAULT_EXTERNAL_URL)

        self.internal_url = internal_url if internal_url is not None else cfg_internal
        if external_url is not None:
            self.external_url = external_url
        elif cfg_external != config.DEFAULT_EXTERNAL_URL:
            self.external_url = cfg_external
        else:
            self.external_url = "https://speed.cloudflare.com/__down?bytes=10000000"
        self.external_fallback_url = (
            external_fallback_url if external_fallback_url is not None else cfg_external
        )
        self.interface = interface or NetworkDetector.get_active_interface()
        self.simulate = simulate
        if iperf_server is not None:
            self.iperf_server = iperf_server.strip() or None
        else:
            self.iperf_server = self._load_configured_iperf_server(user_cfg)
        self._is_cancelled = False

    @staticmethod
    def _load_configured_iperf_server(user_cfg: dict) -> Optional[str]:
        val = user_cfg.get("iperf_server")
        if isinstance(val, str) and val.strip():
            return val.strip()
        if config.SETTINGS_FILE.is_file():
            try:
                raw = json.loads(config.SETTINGS_FILE.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    f_val = raw.get("iperf_server")
                    if isinstance(f_val, str) and f_val.strip():
                        return f_val.strip()
            except Exception:
                pass
        return None

    def cancel(self):
        self._is_cancelled = True

    def run_test(
        self,
        on_progress: Optional[Callable[[str, int], None]] = None
    ) -> DualSpeedTestReport:
        """Run sequential dual-stream test: internal LAN first, then external WAN CDN."""
        self._is_cancelled = False
        t_start = time.perf_counter()

        if self.simulate:
            time.sleep(0.3)
            internal = SpeedTargetResult(
                target_name="İç Ağ (Kampüs LAN)",
                target_url=self.internal_url,
                host="iperf.campus.example",
                download_mbps=884.6,
                latency_ms=0.6,
                jitter_ms=0.1,
                packet_loss_pct=0.0,
                http_status=200,
                status_desc="Mükemmel (Gigabit Hat Hızı - Simülasyon)",
            )
            external = SpeedTargetResult(
                target_name="Dış Ağ (İnternet / CDN)",
                target_url=self.external_url,
                host="speed.cloudflare.com",
                download_mbps=342.8,
                latency_ms=13.4,
                jitter_ms=0.9,
                packet_loss_pct=0.0,
                http_status=200,
                status_desc="Mükemmel (Yüksek Hız - Simülasyon)",
            )
            return DualSpeedTestReport(
                internal=internal,
                external=external,
                total_duration_ms=(time.perf_counter() - t_start) * 1000.0,
            )

        if on_progress:
            on_progress("İç Ağ (Yerel / Kampüs) ölçülüyor...", 25)
        internal = self._measure_internal_campus()

        if self._is_cancelled:
            return DualSpeedTestReport(
                internal=internal,
                external=SpeedTargetResult("Dış Ağ", self.external_url, "none"),
            )

        if on_progress:
            on_progress("Dış Ağ (İnternet CDN) ölçülüyor...", 65)
        external = self._measure_external_cdn()

        if on_progress:
            on_progress("Tamamlandı", 100)

        total_ms = (time.perf_counter() - t_start) * 1000.0
        return DualSpeedTestReport(internal=internal, external=external, total_duration_ms=total_ms)

    @staticmethod
    def _is_placeholder_host(host: str) -> bool:
        h = (host or "").strip().lower().rstrip(".")
        if not h or h in ("example", "invalid", "example.edu", "example.org", "example.com", "example.net"):
            return True
        return h.endswith(
            (".example", ".invalid", ".test", ".example.edu", ".example.org", ".example.com", ".example.net")
        )

    def _measure_internal_campus(self) -> SpeedTargetResult:
        """
        Measure real Internal LAN throughput strictly via:
          1. Reachable iPerf3 server (explicit iperf_server, internal target host, or LAN gateway on TCP 5201)
          2. Sustained real payload stream (>= 1 MiB) from configured internal_url
        Otherwise returns 0.0 Mbps and "Ölçülemedi (iPerf3 Hedefi Yok)" while reporting real ICMP & HTTP status.
        """
        parsed_url = urllib.parse.urlparse(
            self.internal_url if "://" in self.internal_url else f"http://{self.internal_url}"
        )
        host = parsed_url.hostname or ""
        is_placeholder = self._is_placeholder_host(host)

        gw_info = NetworkDetector.get_default_gateway()
        gw_ip = gw_info["gateway"] if gw_info else None

        # 1. Honest ICMP latency, jitter, and packet loss measurement
        if not is_placeholder and host:
            latency, jitter, loss = self._ping_host(host)
        elif gw_ip:
            latency, jitter, loss = self._ping_host(gw_ip)
        else:
            latency, jitter, loss = 0.0, 0.0, 100.0

        display_host = self.iperf_server or (host if not is_placeholder else (gw_ip or host or "lan"))

        # 2. Try real iPerf3 measurement against configured iPerf3 target, internal host, or gateway
        iperf_candidates = []
        for cand in (self.iperf_server, None if is_placeholder else host, gw_ip):
            if cand and cand not in iperf_candidates:
                iperf_candidates.append(cand)

        iperf_mbps = 0.0
        iperf_used_host = ""
        for cand in iperf_candidates:
            measured = self._try_iperf3(cand)
            if measured > 0.0:
                iperf_mbps = measured
                iperf_used_host = cand
                break

        if iperf_mbps > 0.0:
            http_code = self._probe_http_status(self.internal_url) if not is_placeholder else 0
            return SpeedTargetResult(
                target_name="İç Ağ (Kampüs LAN)",
                target_url=self.internal_url,
                host=iperf_used_host or display_host,
                download_mbps=round(iperf_mbps, 1),
                latency_ms=round(latency, 1),
                jitter_ms=round(jitter, 1),
                packet_loss_pct=round(loss, 1),
                http_status=http_code,
                status_desc=self._rate_quality(iperf_mbps, http_code),
            )

        # 3. Check configured internal HTTP endpoint for real sustained data stream vs ordinary small webpage
        http_mbps = 0.0
        status_code = 0
        total_bytes = 0
        if not is_placeholder and self.internal_url:
            http_mbps, status_code, total_bytes = self._multi_stream_http_detailed(
                self.internal_url, streams=4, duration_sec=2.0
            )

        if total_bytes >= _MIN_INTERNAL_STREAM_BYTES and http_mbps > 0.0:
            return SpeedTargetResult(
                target_name="İç Ağ (Kampüs LAN)",
                target_url=self.internal_url,
                host=display_host,
                download_mbps=round(http_mbps, 1),
                latency_ms=round(latency, 1),
                jitter_ms=round(jitter, 1),
                packet_loss_pct=round(loss, 1),
                http_status=status_code,
                status_desc=self._rate_quality(http_mbps, status_code),
            )

        # 4. No iPerf3 server and no sustained internal stream -> strictly 0.0 Mbps (Zero Estimation)
        return SpeedTargetResult(
            target_name="İç Ağ (Kampüs LAN)",
            target_url=self.internal_url,
            host=display_host,
            download_mbps=0.0,
            latency_ms=round(latency, 1),
            jitter_ms=round(jitter, 1),
            packet_loss_pct=round(loss, 1),
            http_status=status_code,
            status_desc="Ölçülemedi (iPerf3 Hedefi Yok)",
        )

    def _measure_external_cdn(self) -> SpeedTargetResult:
        """Measure external WAN throughput using parallel multi-stream HTTP download."""
        parsed = urllib.parse.urlparse(self.external_url)
        host = parsed.hostname or "speed.cloudflare.com"
        latency, jitter, loss = self._ping_host(host)

        mbps, status_code, total_bytes = self._multi_stream_http_detailed(
            self.external_url, streams=4, duration_sec=3.2
        )
        if total_bytes < 65_536:
            mbps = 0.0

        if mbps == 0.0 and self.external_fallback_url and status_code == 0:
            _, status_code = self._probe_http_status(self.external_fallback_url), 0
            status_code = self._probe_http_status(self.external_fallback_url)

        return SpeedTargetResult(
            target_name="Dış Ağ (İnternet / CDN)",
            target_url=self.external_url,
            host=host,
            download_mbps=round(mbps, 1),
            latency_ms=round(latency, 1),
            jitter_ms=round(jitter, 1),
            packet_loss_pct=round(loss, 1),
            http_status=status_code,
            status_desc=self._rate_quality(mbps, status_code),
        )

    def _probe_http_status(self, url: str) -> int:
        """Perform a lightweight HTTP reachability check and return the real HTTP status code (0 on failure)."""
        if not url:
            return 0
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "CIRAK-Analyzer/0.4",
                "Cache-Control": "no-cache",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=2.0) as resp:
                return int(resp.getcode() or 0)
        except urllib.error.HTTPError as exc:
            return int(exc.code or 0)
        except Exception:
            return 0

    def _multi_stream_http(self, url: str, streams: int = 4, duration_sec: float = 3.0) -> tuple[float, int]:
        """Execute parallel HTTP download streams and return (mbps, status_code)."""
        mbps, status_code, _ = self._multi_stream_http_detailed(url, streams=streams, duration_sec=duration_sec)
        return mbps, status_code

    def _multi_stream_http_detailed(
        self, url: str, streams: int = 4, duration_sec: float = 3.0
    ) -> tuple[float, int, int]:
        """
        Execute parallel HTTP download streams.
        Excludes DNS and TCP/TLS connection setup time so only true payload transfer rate is measured.
        Returns (mbps, http_status_code, total_bytes_read).
        """
        chunk_size = 256 * 1024
        results = []

        def _single_stream() -> tuple[int, float, int]:
            req = urllib.request.Request(
                url,
                headers={
                    "User-Agent": "CIRAK-Analyzer/0.4",
                    "Accept-Encoding": "identity",
                    "Cache-Control": "no-cache",
                }
            )
            stream_bytes = 0
            code = 0
            try:
                with urllib.request.urlopen(req, timeout=duration_sec + 2.0) as resp:
                    code = int(resp.getcode() or 0)
                    t_data_start = time.perf_counter()
                    while not self._is_cancelled:
                        chunk = resp.read(chunk_size)
                        if not chunk:
                            break
                        stream_bytes += len(chunk)
                        if (time.perf_counter() - t_data_start) >= duration_sec:
                            break
                    dt = time.perf_counter() - t_data_start
                    if stream_bytes > 0 and dt > 0.0:
                        return stream_bytes, dt, code
            except urllib.error.HTTPError as exc:
                code = int(exc.code or 0)
            except Exception:
                pass
            return stream_bytes, 0.0, code

        with ThreadPoolExecutor(max_workers=streams) as pool:
            futs = [pool.submit(_single_stream) for _ in range(streams)]
            for f in futs:
                results.append(f.result())

        total_bytes = sum(r[0] for r in results)
        max_dt = max((r[1] for r in results), default=0.0)
        status_code = next((r[2] for r in results if r[2] > 0), 0)

        if total_bytes > 0 and max_dt >= 0.05:
            mbps = (total_bytes * 8.0) / (max_dt * 1_000_000.0)
            return mbps, status_code, total_bytes
        return 0.0, status_code, total_bytes

    def _try_iperf3(self, host: str) -> float:
        """If iperf3 is installed and TCP port 5201 is open on target host, run native iperf3 test."""
        if not host or not shutil.which("iperf3"):
            return 0.0
        try:
            with socket.create_connection((host, 5201), timeout=0.5):
                pass
            res = subprocess.run(
                ["iperf3", "-c", host, "-t", "2", "-P", "4", "-J"],
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=4.5,
                shell=False,
            )
            if res.returncode == 0 and res.stdout:
                data = json.loads(res.stdout)
                if "error" not in data:
                    bps = data.get("end", {}).get("sum_received", {}).get("bits_per_second", 0.0)
                    if bps and bps > 0:
                        return float(bps) / 1_000_000.0
        except Exception:
            pass
        return 0.0

    @staticmethod
    def _rate_quality(mbps: float, status_code: int) -> str:
        if mbps >= 500.0:
            return "Mükemmel (Gigabit Hat Hızı)"
        elif mbps >= 80.0:
            return "Mükemmel (Yüksek Hız)"
        elif mbps >= 30.0:
            return "İyi (Stabil Erişim)"
        elif mbps > 0.0:
            return "Orta / Sınırlı Hız"
        elif status_code in (200, 204, 301, 302):
            return "HTTP Erişilebilir (Hız Ölçülemedi)"
        return "Erişim Hatası"

    def _ping_host(self, host: str) -> tuple[float, float, float]:
        """Ping host 3 times and return (avg_rtt, jitter, loss_pct)."""
        if not host:
            return 0.0, 0.0, 100.0
        cmd = ["ping"]
        if self.interface and self.interface != "lo":
            cmd += ["-I", self.interface]
        cmd += ["-c", "3", "-W", "1", host]

        try:
            res = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=3.5,
                shell=False,
            )
            output = res.stdout

            loss_match = re.search(r"(\d+(?:\.\d+)?)%\s*packet loss", output)
            loss_pct = float(loss_match.group(1)) if loss_match else 100.0

            rtt_match = re.search(r"rtt min/avg/max/mdev = [\d\.]+/([\d\.]+)/[\d\.]+/([\d\.]+)", output)
            if rtt_match:
                avg_rtt = float(rtt_match.group(1))
                jitter = float(rtt_match.group(2))
                return avg_rtt, jitter, loss_pct
        except Exception:
            pass
        return 0.0, 0.0, 100.0
