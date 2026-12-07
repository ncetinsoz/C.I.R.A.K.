"""
Layer 3: DHCP Negotiation & Rogue DHCP Hunter.
Measures DHCP response time, extracts IP lease configuration,
and detects unauthorized / rogue DHCP servers (rogue modems/routers) on the LAN.
"""

from dataclasses import asdict
from pathlib import Path
import random
import re
import socket
import struct
import subprocess
import time
from typing import Dict, List, Optional
from cirak.backend.base import BaseTest
from cirak.backend.network_detector import NetworkDetector
from cirak.core.models import TestResult, TestStatus, DHCPInfo
from cirak import config


_VALID_MAC_RE = re.compile(r"^[0-9a-f]{2}(:[0-9a-f]{2}){5}$")


class DHCPTest(BaseTest):
    """Executes DHCP Discover / Offer transaction and detects rogue servers."""

    def __init__(
        self,
        interface: Optional[str] = None,
        timeout_sec: float = 2.5,
        approved_servers: Optional[List[str]] = None,
        simulate: bool = False,
    ):
        iface = interface or NetworkDetector.get_active_interface()
        super().__init__(name="3. DHCP Sunucusu", interface=iface, simulate=simulate)
        self.timeout_sec = timeout_sec
        user_cfg = config.load_user_settings()
        default_approved = user_cfg.get("approved_dhcp_servers", config.APPROVED_DHCP_SERVERS)
        self.approved_servers = (
            list(approved_servers)
            if approved_servers is not None
            else list(default_approved)
        )

    def run(self) -> TestResult:
        """Execute DHCP query and return real network lease and rogue server details."""
        start_time = time.time()

        if self.simulate:
            primary = self._get_simulated_authorized_offer()
            offer_dict = asdict(primary)
            return self._create_result(
                status=TestStatus.PASSED,
                start_time=start_time,
                summary=f"IP: {primary.offered_ip} | Sunucu: {primary.server_id} ({primary.response_time_ms:.1f} ms)",
                details={
                    **offer_dict,
                    "is_rogue": False,
                    "offers_count": 1,
                    "offers": [offer_dict],
                    "dhcp_responded": True,
                },
            )

        # 1. Try active broadcast DHCPDISCOVER
        offers = self.discover_dhcp_servers()
        if offers:
            primary = offers[0]
            has_rogue = any(o.is_rogue for o in offers)
            offers_list = [asdict(o) for o in offers]
            status = TestStatus.WARNING if has_rogue else TestStatus.PASSED
            summary = f"IP: {primary.offered_ip} | Sunucu: {primary.server_id} ({primary.response_time_ms:.1f} ms)"
            if has_rogue:
                rogue_ips = ", ".join(sorted({o.server_id for o in offers if o.is_rogue and o.server_id}))
                summary += f" [UYARI: Yetkisiz DHCP ({rogue_ips})!]"
            return self._create_result(
                status=status,
                start_time=start_time,
                summary=summary,
                details={
                    "offered_ip": primary.offered_ip,
                    "server_id": primary.server_id,
                    "server_mac": primary.server_mac,
                    "router": primary.router,
                    "subnet_mask": primary.subnet_mask,
                    "dns_servers": primary.dns_servers,
                    "response_time_ms": primary.response_time_ms,
                    "is_rogue": has_rogue,
                    "offers_count": len(offers),
                    "offers": offers_list,
                    "rogue_servers": [o.server_id for o in offers if o.is_rogue],
                    "dhcp_responded": True,
                },
            )

        # 2. Active DHCP got NO response -> never claim "Ağ Temiz" / PASSED!
        real_ip = NetworkDetector.get_ip_address_cidr(self.interface)
        if real_ip:
            gw_info = NetworkDetector.get_default_gateway()
            gw_ip = gw_info["gateway"] if gw_info else "Bilinmiyor"
            return self._create_result(
                status=TestStatus.WARNING,
                start_time=start_time,
                summary=f"Aktif DHCP Yanıtı Alınamadı | Mevcut IP: {real_ip} (Yetkisiz DHCP Doğrulanamadı)",
                details={
                    "offered_ip": real_ip,
                    "server_id": "",
                    "server_mac": "Bilinmiyor",
                    "gateway": gw_ip,
                    "interface": self.interface,
                    "dhcp_responded": False,
                    "is_rogue": None,
                    "offers_count": 0,
                    "offers": [],
                },
            )

        # 3. No IP and no DHCP response
        return self._create_result(
            status=TestStatus.FAILED,
            start_time=start_time,
            summary="DHCP Yanıtı Yok (IP Alınamadı — Yetkisiz DHCP Doğrulanamadı)",
            details={
                "error": "No DHCPOFFER and no assigned IPv4 on interface",
                "dhcp_responded": False,
                "is_rogue": None,
                "offers_count": 0,
                "offers": [],
            },
        )

    def _get_simulated_authorized_offer(self) -> DHCPInfo:
        return DHCPInfo(
            offered_ip="198.51.100.88",
            subnet_mask="255.255.255.0",
            router="198.51.100.1",
            dns_servers=["198.51.100.10", "198.51.100.11"],
            domain_name="intranet.campus.example",
            lease_time_sec=86400,
            server_id="198.51.100.1",
            server_mac="00:00:5e:00:53:10",
            response_time_ms=124.0,
            is_rogue=False,
        )

    def _get_simulated_rogue_offer(self) -> DHCPInfo:
        return DHCPInfo(
            offered_ip="203.0.113.105",
            subnet_mask="255.255.255.0",
            router="203.0.113.1",
            dns_servers=["203.0.113.1"],
            domain_name="lan.invalid",
            lease_time_sec=3600,
            server_id="203.0.113.1",
            server_mac="00:00:5e:00:53:99",
            response_time_ms=18.0,
            is_rogue=True,
        )

    def discover_dhcp_servers(self) -> List[DHCPInfo]:
        """Broadcast DHCPDISCOVER and collect all DHCPOFFER packets (UDP 68 + AF_PACKET L2 fallback)."""
        offers: List[DHCPInfo] = []
        seen_servers = set()
        sock = None
        l2_sock = None
        l2_mac_by_ip: Dict[str, str] = {}

        def _record_offer(raw_payload: bytes, sender_ip: str, l2_mac: Optional[str], rtt_ms: float):
            if len(raw_payload) < 8 or struct.unpack("!I", raw_payload[4:8])[0] != xid:
                return
            parsed = self._parse_dhcp_offer(raw_payload, rtt_ms, l2_src_mac=l2_mac)
            if not parsed:
                return
            if parsed.server_mac == "Bilinmiyor" and parsed.server_id:
                arp_mac = NetworkDetector.get_gateway_mac(parsed.server_id)
                if self._is_valid_unicast_mac(arp_mac):
                    parsed.server_mac = arp_mac.lower()

            if self.approved_servers and parsed.server_id not in self.approved_servers:
                parsed.is_rogue = True

            dedup_key = (parsed.server_id, parsed.offered_ip)
            if dedup_key not in seen_servers:
                seen_servers.add(dedup_key)
                offers.append(parsed)

        try:
            # Optional L2 raw socket to capture Ethernet source MAC and unicast DHCPOFFERs off the wire
            try:
                l2_sock = socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.htons(0x0800))
                l2_sock.bind((self.interface, 0))
                l2_sock.setblocking(False)
            except Exception:
                l2_sock = None

            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.setsockopt(socket.SOL_SOCKET, getattr(socket, "SO_REUSEPORT", 15), 1)

            try:
                # SO_BINDTODEVICE (requires CAP_NET_RAW)
                sock.setsockopt(socket.SOL_SOCKET, 25, self.interface.encode())
            except Exception:
                pass

            sock.bind(("", 68))
            sock.settimeout(self.timeout_sec)

            xid = random.randint(1, 0xFFFFFFFF)
            packet = self._build_dhcp_discover(xid)
            t_send = time.time()
            sock.sendto(packet, ("255.255.255.255", 67))

            deadline = time.time() + self.timeout_sec
            while time.time() < deadline:
                if self.is_cancelled:
                    break
                rem = max(0.05, deadline - time.time())
                sock.settimeout(min(0.25, rem) if l2_sock else rem)
                try:
                    data, addr = sock.recvfrom(2048)
                except socket.timeout:
                    data, addr = None, None

                rtt = (time.time() - t_send) * 1000.0
                l2_frames = self._drain_l2_dhcp_frames(l2_sock, l2_mac_by_ip)

                if data is not None:
                    sender_ip = addr[0] if isinstance(addr, tuple) and addr else ""
                    _record_offer(data, sender_ip, l2_mac_by_ip.get(sender_ip), rtt)

                for src_ip, src_mac, udp_payload in l2_frames:
                    _record_offer(udp_payload, src_ip, src_mac, rtt)

                if data is None and not l2_sock:
                    break
        except Exception:
            pass
        finally:
            for s in (sock, l2_sock):
                if s:
                    try:
                        s.close()
                    except Exception:
                        pass

        return offers

    @classmethod
    def _drain_l2_dhcp_frames(
        cls,
        l2_sock: Optional[socket.socket],
        out_map: Dict[str, str],
    ) -> List[tuple]:
        """Extract (src_ip, src_mac, udp_payload) for incoming UDP 67->68 frames from AF_PACKET."""
        captured: List[tuple] = []
        if not l2_sock:
            return captured
        local_macs = NetworkDetector.get_local_mac_addresses()
        for _ in range(32):
            try:
                frame, addr = l2_sock.recvfrom(2048)
            except BlockingIOError:
                break
            except Exception:
                break
            if isinstance(addr, tuple) and len(addr) >= 3 and addr[2] == 4:
                continue
            if len(frame) < 42:
                continue
            src_mac = ":".join(f"{b:02x}" for b in frame[6:12]).lower()
            if src_mac in local_macs or not cls._is_valid_unicast_mac(src_mac):
                continue
            eth_type = struct.unpack("!H", frame[12:14])[0]
            ip_off = 14
            if eth_type == 0x8100 and len(frame) >= 46:
                eth_type = struct.unpack("!H", frame[16:18])[0]
                ip_off = 18
            if eth_type != 0x0800 or len(frame) < ip_off + 28:
                continue
            ihl = (frame[ip_off] & 0x0F) * 4
            proto = frame[ip_off + 9]
            if proto != 17 or len(frame) < ip_off + ihl + 8:
                continue
            src_ip = socket.inet_ntoa(frame[ip_off + 12: ip_off + 16])
            src_port, dst_port, udp_len = struct.unpack("!HHH", frame[ip_off + ihl: ip_off + ihl + 6])
            if src_port == 67 and dst_port == 68:
                out_map[src_ip] = src_mac
                payload_start = ip_off + ihl + 8
                payload_end = ip_off + ihl + max(8, udp_len)
                udp_payload = frame[payload_start:payload_end]
                if len(udp_payload) >= 240:
                    captured.append((src_ip, src_mac, udp_payload))
        return captured

    @classmethod
    def _drain_l2_dhcp_macs(cls, l2_sock: Optional[socket.socket], out_map: Dict[str, str]):
        """Backward-compatible helper populating {src_ip: src_mac} from AF_PACKET."""
        cls._drain_l2_dhcp_frames(l2_sock, out_map)

    @staticmethod
    def _is_valid_unicast_mac(mac: Optional[str]) -> bool:
        if not mac:
            return False
        m = mac.strip().lower()
        if not _VALID_MAC_RE.match(m) or m in ("00:00:00:00:00:00", "ff:ff:ff:ff:ff:ff"):
            return False
        first_octet = int(m.split(":")[0], 16)
        return (first_octet & 0x01) == 0

    @classmethod
    def _lookup_arp_mac(cls, target_ip: str) -> str:
        """Resolve server IP's MAC address from kernel ARP / neighbor table without fabricating values."""
        if not target_ip:
            return "Bilinmiyor"
        arp_file = Path("/proc/net/arp")
        if arp_file.exists():
            try:
                for line in arp_file.read_text().splitlines()[1:]:
                    parts = line.split()
                    if len(parts) >= 4 and parts[0] == target_ip:
                        mac = parts[3].strip().lower()
                        if cls._is_valid_unicast_mac(mac):
                            return mac
            except Exception:
                pass

        try:
            res = subprocess.run(
                ["ip", "neigh", "show", target_ip],
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=0.5,
                shell=False,
            )
            if res.returncode == 0 and "lladdr" in res.stdout:
                tokens = res.stdout.split()
                idx = tokens.index("lladdr")
                if idx + 1 < len(tokens):
                    mac = tokens[idx + 1].strip().lower()
                    if cls._is_valid_unicast_mac(mac):
                        return mac
        except Exception:
            pass

        return "Bilinmiyor"

    def _get_interface_mac_bytes(self) -> bytes:
        """Return active interface's 6-byte hardware MAC, or locally-administered unicast fallback."""
        mac_str = NetworkDetector.get_mac_address(self.interface)
        if self._is_valid_unicast_mac(mac_str):
            return bytes(int(part, 16) for part in mac_str.strip().split(":"))
        first_byte = (random.randint(0x00, 0xFF) & 0xFE) | 0x02
        return bytes([first_byte] + [random.randint(0x00, 0xFF) for _ in range(5)])

    def _build_dhcp_discover(self, xid: int) -> bytes:
        op = 1
        htype = 1
        hlen = 6
        hops = 0
        secs = 0
        flags = 0x8000
        ciaddr = b"\x00" * 4
        yiaddr = b"\x00" * 4
        siaddr = b"\x00" * 4
        giaddr = b"\x00" * 4
        mac_bytes = self._get_interface_mac_bytes()
        chaddr = mac_bytes + (b"\x00" * 10)
        sname = b"\x00" * 64
        file_ = b"\x00" * 128
        cookie = b"\x63\x82\x53\x63"

        options = (
            b"\x35\x01\x01"                  # Option 53: DHCPDISCOVER
            b"\x3d\x07\x01" + mac_bytes +    # Option 61: Client-Identifier (Ethernet + real MAC)
            b"\x37\x04\x01\x03\x06\x0f"      # Option 55: Parameter Request List
            b"\xff"                          # End Option
        )

        header = struct.pack(
            "!BBBBIHH4s4s4s4s16s64s128s4s",
            op, htype, hlen, hops, xid, secs, flags,
            ciaddr, yiaddr, siaddr, giaddr, chaddr, sname, file_, cookie,
        )
        return header + options

    def _parse_dhcp_offer(
        self,
        data: bytes,
        rtt_ms: float,
        l2_src_mac: Optional[str] = None,
    ) -> Optional[DHCPInfo]:
        """
        Parse BOOTP/DHCP reply.
        Never copies client 'chaddr' into server_mac; resolves true server MAC via L2 frame or ARP table,
        returning "Bilinmiyor" if unresolvable.
        """
        if len(data) < 240:
            return None

        # Reject BOOTREQUEST (op == 1) so looped-back DHCPDISCOVER is never misparsed
        if data[0] == 1:
            return None

        magic_cookie = data[236:240]
        if magic_cookie != b"\x63\x82\x53\x63":
            return None

        yiaddr = socket.inet_ntoa(data[16:20])
        giaddr = socket.inet_ntoa(data[24:28])

        info = DHCPInfo(
            offered_ip=yiaddr,
            server_mac="Bilinmiyor",
            response_time_ms=round(rtt_ms, 1),
        )

        msg_type: Optional[int] = None
        offset = 240
        while offset < len(data):
            opt_type = data[offset]
            if opt_type == 255:
                break
            if opt_type == 0:
                offset += 1
                continue

            if offset + 1 >= len(data):
                break
            opt_len = data[offset + 1]
            opt_data = data[offset + 2: offset + 2 + opt_len]
            offset += 2 + opt_len

            if opt_type == 1 and opt_len == 4:
                info.subnet_mask = socket.inet_ntoa(opt_data)
            elif opt_type == 3 and opt_len >= 4:
                info.router = socket.inet_ntoa(opt_data[:4])
            elif opt_type == 6 and opt_len >= 4:
                info.dns_servers = [
                    socket.inet_ntoa(opt_data[i:i + 4])
                    for i in range(0, opt_len - (opt_len % 4), 4)
                ]
            elif opt_type == 15:
                info.domain_name = opt_data.decode("utf-8", errors="ignore")
            elif opt_type == 51 and opt_len == 4:
                info.lease_time_sec = struct.unpack("!I", opt_data)[0]
            elif opt_type == 53 and opt_len == 1:
                msg_type = opt_data[0]
            elif opt_type == 54 and opt_len == 4:
                info.server_id = socket.inet_ntoa(opt_data)

        if msg_type is not None and msg_type not in (2, 5):
            return None

        if not info.server_id:
            return None

        if giaddr == "0.0.0.0" and self._is_valid_unicast_mac(l2_src_mac):
            info.server_mac = l2_src_mac.strip().lower()
        else:
            info.server_mac = self._lookup_arp_mac(info.server_id)

        return info
