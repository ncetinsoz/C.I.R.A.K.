"""
Throughput and Bandwidth diagnostic tool (wraps iperf3).
Measures TCP/UDP throughput, jitter, and packet loss against gateway or campus test server.
"""

import json
import shutil
import subprocess
from typing import Dict, Any


class IPerfRunner:
    """Executes iperf3 network performance benchmarks."""

    def __init__(self, server_ip: str = "192.0.2.1", duration_sec: int = 5, simulate: bool = False):
        self.server_ip = (server_ip or "").strip()
        self.duration_sec = max(1, int(duration_sec))
        self.simulate = simulate

    def run_test(self) -> Dict[str, Any]:
        """Run iperf3 client in JSON mode. Never fabricates throughput on failure."""
        if self.simulate:
            return {
                "success": True,
                "throughput_mbps": 942.5,
                "jitter_ms": 0.42,
                "packet_loss_pct": 0.0,
                "server": self.server_ip or "192.0.2.1",
                "duration_sec": self.duration_sec,
                "summary": "942.5 Mbps | Jitter: 0.42 ms | Kayıp: %0 (Simülasyon)",
            }

        if not self.server_ip:
            return {
                "success": False,
                "throughput_mbps": 0.0,
                "jitter_ms": 0.0,
                "packet_loss_pct": 0.0,
                "server": "",
                "duration_sec": self.duration_sec,
                "error": "Geçerli iPerf3 sunucu adresi belirtilmedi",
                "summary": "Ölçülemedi (iPerf3 Hedefi Yok)",
            }

        if not shutil.which("iperf3"):
            return {
                "success": False,
                "throughput_mbps": 0.0,
                "jitter_ms": 0.0,
                "packet_loss_pct": 0.0,
                "server": self.server_ip,
                "duration_sec": self.duration_sec,
                "error": "iperf3 ikili dosyası bulunamadı",
                "summary": "Ölçülemedi (iperf3 Kurulu Değil)",
            }

        cmd = ["iperf3", "-c", self.server_ip, "-t", str(self.duration_sec), "-J"]
        err_detail = "iPerf3 sunucusuna erişilemedi"
        try:
            res = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=self.duration_sec + 5,
                shell=False,
            )
            if res.stdout:
                data = json.loads(res.stdout)
                if "error" in data:
                    err_detail = str(data["error"])
                elif res.returncode == 0:
                    end_node = data.get("end", {})
                    recv_node = end_node.get("sum_received") or end_node.get("sum") or {}
                    bps = float(recv_node.get("bits_per_second", 0.0) or 0.0)
                    if bps > 0.0:
                        mbps = bps / 1_000_000.0
                        jitter = float(recv_node.get("jitter_ms", 0.0) or 0.0)
                        loss = float(recv_node.get("lost_percent", 0.0) or 0.0)
                        return {
                            "success": True,
                            "throughput_mbps": round(mbps, 2),
                            "jitter_ms": round(jitter, 2),
                            "packet_loss_pct": round(loss, 2),
                            "server": self.server_ip,
                            "duration_sec": self.duration_sec,
                            "summary": f"{mbps:.1f} Mbps",
                        }
            if res.stderr and res.stderr.strip():
                err_detail = res.stderr.strip().splitlines()[0][:120]
        except subprocess.TimeoutExpired:
            err_detail = "iPerf3 bağlantısı zaman aşımına uğradı"
        except Exception as exc:
            err_detail = f"{type(exc).__name__}: {exc}"

        return {
            "success": False,
            "throughput_mbps": 0.0,
            "jitter_ms": 0.0,
            "packet_loss_pct": 0.0,
            "server": self.server_ip,
            "duration_sec": self.duration_sec,
            "error": err_detail,
            "summary": f"Ölçülemedi ({err_detail})",
        }
