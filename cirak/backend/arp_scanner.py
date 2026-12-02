"""
Subnet IP Occupancy & Fast ARP Sweep tool.
Discovers active hosts, MAC addresses, and vendor identification on the local LAN.
"""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import socket
import subprocess
import time
from typing import List, Optional, Callable
from cirak.core.models import ARPDevice


class ARPScanner:
    """Fast subnet scanner discovering active IP and MAC addresses."""

    def __init__(self, interface: str = "eth0", simulate: bool = False):
        self.interface = interface
        self.simulate = simulate
        self._is_cancelled = False

    def cancel(self):
        self._is_cancelled = True

    def scan_subnet(
        self,
        subnet_prefix: str = "192.0.2.",
        start_host: int = 1,
        end_host: int = 254,
        max_workers: int = 30,
        on_host_found: Optional[Callable[[ARPDevice], None]] = None
    ) -> List[ARPDevice]:
        """Sweep subnet IP range and collect responsive devices."""
        self._is_cancelled = False

        if self.simulate:
            return self._get_simulated_devices(on_host_found)

        # 1. High-Performance Hardware Path: Try raw L2 arp-scan if binary is available
        arp_devices = self._scan_with_arp_scan(subnet_prefix, on_host_found)
        if arp_devices:
            return arp_devices

        # 2. Resilient Fallback: ThreadPool ping sweep
        devices: List[ARPDevice] = []

        def ping_host(host_num: int) -> Optional[ARPDevice]:
            if self._is_cancelled:
                return None
            ip = f"{subnet_prefix}{host_num}"
            try:
                cmd = ["ping"]
                if self.interface and self.interface != "lo":
                    cmd += ["-I", self.interface]
                cmd += ["-c", "1", "-W", "1", ip]

                res = subprocess.run(
                    cmd,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=1.5,
                    shell=False,
                )
                if res.returncode == 0:
                    mac = self._lookup_mac_in_arp(ip)
                    vendor = self._guess_vendor(mac)
                    dev = ARPDevice(ip=ip, mac=mac, vendor=vendor, response_time_ms=1.2)
                    if on_host_found:
                        on_host_found(dev)
                    return dev
            except Exception:
                pass
            return None

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = [executor.submit(ping_host, h) for h in range(start_host, end_host + 1)]
            for f in futures:
                res = f.result()
                if res:
                    devices.append(res)

        return devices

    def _scan_with_arp_scan(
        self,
        subnet_prefix: str,
        on_host_found: Optional[Callable[[ARPDevice], None]] = None
    ) -> List[ARPDevice]:
        """Execute ultra-fast L2 broadcast sweep via Linux arp-scan utility."""
        import shutil
        if not shutil.which("arp-scan"):
            return []

        target = f"{subnet_prefix}0/24"
        cmd = ["arp-scan", "-q"]
        if self.interface and self.interface != "lo":
            cmd += ["-I", self.interface]
        cmd += [target]

        devices: List[ARPDevice] = []
        try:
            res = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=5,
                shell=False,
            )
            if res.returncode == 0 and res.stdout:
                ip_pattern = re.compile(r"^(\d+\.\d+\.\d+\.\d+)\s+([0-9a-fA-F:]{17})\s+(.*)$")
                for line in res.stdout.splitlines():
                    match = ip_pattern.match(line.strip())
                    if match:
                        ip, mac, vendor = match.group(1), match.group(2).lower(), match.group(3).strip()
                        if not vendor:
                            vendor = self._guess_vendor(mac)
                        dev = ARPDevice(ip=ip, mac=mac, vendor=vendor, response_time_ms=0.8)
                        devices.append(dev)
                        if on_host_found:
                            on_host_found(dev)
        except Exception:
            pass

        return devices

    def _lookup_mac_in_arp(self, ip: str) -> str:
        try:
            arp_file = Path("/proc/net/arp")
            if arp_file.exists():
                for line in arp_file.read_text().splitlines()[1:]:
                    parts = line.split()
                    if len(parts) >= 4 and parts[0] == ip:
                        return parts[3]
        except Exception:
            pass
        return "00:00:00:00:00:00"

    def _guess_vendor(self, mac: str) -> str:
        prefix = mac.lower().replace(":", "")[:6]
        vendors = {
            "00005e": "IANA Documentation (RFC 7042)",
            "005056": "VMware",
            "000c29": "VMware",
            "b827eb": "Raspberry Pi Foundation",
            "dca632": "Raspberry Pi Foundation",
            "001ebd": "Cisco Systems",
            "c4ad34": "TP-Link Technologies",
            "3c846a": "Apple",
        }
        return vendors.get(prefix, "Genel Ağ Cihazı")

    def _get_simulated_devices(self, on_host_found: Optional[Callable[[ARPDevice], None]] = None) -> List[ARPDevice]:
        simulated = [
            ARPDevice(ip="192.0.2.1", mac="00:00:5e:00:53:01", vendor="Core Gateway", response_time_ms=0.8),
            ARPDevice(ip="192.0.2.10", mac="00:00:5e:00:53:10", vendor="Directory / DNS Server", response_time_ms=1.4),
            ARPDevice(ip="192.0.2.45", mac="00:00:5e:00:53:45", vendor="Ç.I.R.A.K. Analyzer", response_time_ms=0.2),
            ARPDevice(ip="192.0.2.88", mac="00:00:5e:00:53:88", vendor="Client Workstation", response_time_ms=3.1),
            ARPDevice(ip="192.0.2.105", mac="00:00:5e:00:53:69", vendor="Unmanaged Router (Şüpheli)", response_time_ms=1.8),
            ARPDevice(ip="192.0.2.254", mac="00:00:5e:00:53:fe", vendor="Managed Access Switch", response_time_ms=0.9),
        ]
        if on_host_found:
            for d in simulated:
                on_host_found(d)
        return simulated
