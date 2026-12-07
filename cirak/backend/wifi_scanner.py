"""
Wi-Fi Environment Scanner & Channel Congestion Diagnostic Engine.
Extracts live 2.4 GHz and 5 GHz AP parameters via Linux 'iw', 'nmcli', and 'iwlist'.
Target Hardware: Raspberry Pi 4 (Cypress/Broadcom BCM43455 on wlan0).
Strictly returns real hardware scan results when simulate=False.
"""

from dataclasses import dataclass
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time
from typing import List, Optional, Dict
from cirak.backend.network_detector import NetworkDetector


_DOMAIN_SUFFIX_RE = re.compile(r"^[a-zA-Z0-9]([a-zA-Z0-9.\-]{0,251}[a-zA-Z0-9])?$")


@dataclass
class WiFiAccessPoint:
    ssid: str
    bssid: str
    signal_dbm: int
    signal_pct: int
    channel: int
    frequency_mhz: int
    band: str      # "2.4 GHz" or "5 GHz"
    security: str  # "WPA2-PSK", "WPA2-Enterprise", "WPA3", "Açık Ağ (Open)"
    is_connected: bool = False


@dataclass
class WiFiScanReport:
    access_points: List[WiFiAccessPoint]
    total_aps: int
    count_24ghz: int
    count_5ghz: int
    best_24ghz_channel: int
    channel_density: Dict[int, int]
    connected_ssid: Optional[str] = None
    connected_ip: Optional[str] = None
    scan_duration_ms: float = 0.0
    status_message: str = ""


class WiFiScanner:
    """Scans and analyzes real local Wi-Fi spectrum on wlan0."""

    def __init__(self, interface: str = "wlan0", simulate: bool = False):
        self.interface = interface
        self.simulate = simulate

    def scan(self) -> WiFiScanReport:
        """Scan airwaves and return real hardware Wi-Fi inventory."""
        t_start = time.perf_counter()

        if self.simulate:
            time.sleep(0.15)
            return self._get_simulated_report(t_start)

        # 1. Ensure wireless interface is unblocked and UP before scanning
        self._ensure_wlan_up()

        # 2. Multi-backend real hardware scan (iw -> nmcli -> iwlist)
        connected_bssid, connected_ssid = self._get_current_association()

        aps = self._scan_with_iw(connected_bssid)
        if not aps:
            aps = self._scan_with_nmcli()
        if not aps:
            aps = self._scan_with_iwlist(connected_bssid)

        # Sort APs by signal strength (strongest first)
        aps.sort(key=lambda a: a.signal_dbm, reverse=True)

        # Analyze 2.4 GHz & 5 GHz channel density
        density_24: Dict[int, int] = {}
        count_24 = 0
        count_5 = 0

        for ap in aps:
            if connected_ssid and ap.ssid == connected_ssid and not any(x.is_connected for x in aps):
                ap.is_connected = True
            if ap.band == "2.4 GHz":
                count_24 += 1
                density_24[ap.channel] = density_24.get(ap.channel, 0) + 1
            else:
                count_5 += 1

        # Best non-overlapping channel in 2.4GHz (among 1, 6, 11)
        best_chan = min([1, 6, 11], key=lambda c: density_24.get(c, 0))

        for ap in aps:
            if ap.is_connected and not connected_ssid:
                connected_ssid = ap.ssid
                break

        wlan_ip = NetworkDetector.get_ip_address_cidr(self.interface)
        if wlan_ip and "/" in wlan_ip:
            wlan_ip = wlan_ip.split("/")[0]

        status_msg = f"{len(aps)} ağ bulundu" if aps else "Çevrede Wi-Fi ağı bulunamadı veya wlan0 meşgul"

        return WiFiScanReport(
            access_points=aps,
            total_aps=len(aps),
            count_24ghz=count_24,
            count_5ghz=count_5,
            best_24ghz_channel=best_chan,
            channel_density=density_24,
            connected_ssid=connected_ssid,
            connected_ip=wlan_ip,
            scan_duration_ms=(time.perf_counter() - t_start) * 1000.0,
            status_message=status_msg,
        )

    def _ensure_wlan_up(self):
        """Ensure wlan0 is not soft-blocked by rfkill and link is UP."""
        try:
            flags_path = Path(f"/sys/class/net/{self.interface}/flags")
            if flags_path.exists():
                flags = int(flags_path.read_text().strip(), 16)
                if not (flags & 0x1):  # IFF_UP bit not set
                    for prefix in ([], ["sudo", "-n"]):
                        if shutil.which("rfkill"):
                            subprocess.run(
                                prefix + ["rfkill", "unblock", "wifi"],
                                stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL,
                                timeout=1.5,
                                shell=False,
                            )
                        res = subprocess.run(
                            prefix + ["ip", "link", "set", self.interface, "up"],
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL,
                            timeout=1.5,
                            shell=False,
                        )
                        if res.returncode == 0:
                            time.sleep(0.4)
                            break
        except Exception:
            pass

    def _get_current_association(self) -> tuple[str, Optional[str]]:
        """Check currently associated BSSID and SSID on wlan0."""
        bssid = ""
        ssid = None
        if shutil.which("iw"):
            try:
                res = subprocess.run(
                    ["iw", "dev", self.interface, "link"],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                    text=True,
                    timeout=1.5,
                    shell=False,
                )
                if res.returncode == 0 and "Connected to " in res.stdout:
                    for line in res.stdout.splitlines():
                        line = line.strip()
                        if line.startswith("Connected to "):
                            bssid = line.split()[2].lower()
                        elif line.startswith("SSID:"):
                            ssid = line.split(":", 1)[1].strip()
            except Exception:
                pass
        return bssid, ssid

    def _scan_with_iw(self, connected_bssid: str = "") -> List[WiFiAccessPoint]:
        """Scan using Linux nl80211 'iw' utility (tries direct, sudo -n, and cached dump)."""
        if not shutil.which("iw"):
            return []

        commands = [
            ["iw", "dev", self.interface, "scan"],
            ["sudo", "-n", "iw", "dev", self.interface, "scan"],
            ["iw", "dev", self.interface, "scan", "dump"],
        ]

        raw_output = ""
        for cmd in commands:
            try:
                res = subprocess.run(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                    text=True,
                    timeout=7,
                    shell=False,
                )
                if res.returncode == 0 and "BSS " in res.stdout:
                    raw_output = res.stdout
                    break
            except Exception:
                continue

        if not raw_output:
            return []

        aps: List[WiFiAccessPoint] = []
        seen_bssids = set()

        current_bssid = ""
        current_ssid = ""
        current_signal = -85
        current_freq = 2412
        current_chan = 0
        has_privacy = False
        has_rsn = False
        has_wpa = False
        has_8021x = False
        has_sae = False

        def _flush_ap():
            if not current_bssid or current_bssid in seen_bssids:
                return
            seen_bssids.add(current_bssid)
            chan = current_chan if current_chan > 0 else self._freq_to_channel(current_freq)
            band = "5 GHz" if current_freq > 3000 else "2.4 GHz"
            pct = min(max(int(2 * (current_signal + 100)), 0), 100)

            if has_8021x:
                sec = "WPA2-Enterprise (802.1X)"
            elif has_sae:
                sec = "WPA3-SAE"
            elif has_rsn:
                sec = "WPA2-PSK"
            elif has_wpa:
                sec = "WPA-PSK"
            elif has_privacy:
                sec = "WEP / Şifreli"
            else:
                sec = "Açık Ağ (Open)"

            aps.append(WiFiAccessPoint(
                ssid=self._decode_iw_ssid(current_ssid) if current_ssid else "<Gizli Ağ>",
                bssid=current_bssid,
                signal_dbm=current_signal,
                signal_pct=pct,
                channel=chan,
                frequency_mhz=current_freq,
                band=band,
                security=sec,
                is_connected=(current_bssid == connected_bssid and bool(connected_bssid)),
            ))

        for raw_line in raw_output.splitlines():
            line = raw_line.strip()
            if raw_line.startswith("BSS ") and "(" in raw_line:
                _flush_ap()
                current_bssid = line.split()[1].split("(")[0].strip().lower()
                current_ssid = ""
                current_signal = -85
                current_freq = 2412
                current_chan = 0
                has_privacy = False
                has_rsn = False
                has_wpa = False
                has_8021x = False
                has_sae = False
            elif line.startswith("freq:"):
                try:
                    current_freq = int(float(line.split()[1]))
                except Exception:
                    current_freq = 2412
            elif line.startswith("signal:"):
                try:
                    current_signal = int(float(line.split()[1]))
                except Exception:
                    current_signal = -75
            elif line.startswith("SSID:"):
                current_ssid = line.split(":", 1)[1].strip()
            elif line.startswith("DS Parameter set: channel"):
                try:
                    current_chan = int(line.split()[-1])
                except Exception:
                    pass
            elif line.startswith("* primary channel:"):
                try:
                    current_chan = int(line.split()[-1])
                except Exception:
                    pass
            elif line.startswith("capability:") and "Privacy" in line:
                has_privacy = True
            elif line.startswith("RSN:"):
                has_rsn = True
            elif line.startswith("WPA:"):
                has_wpa = True
            elif "Authentication suites:" in line:
                if "802.1X" in line or "IEEE 802.1X" in line:
                    has_8021x = True
                if "SAE" in line:
                    has_sae = True

        _flush_ap()
        return aps

    def _scan_with_nmcli(self) -> List[WiFiAccessPoint]:
        """Scan using NetworkManager nmcli CLI with proper escaped-colon splitting."""
        if not shutil.which("nmcli"):
            return []

        cmd = [
            "nmcli", "-t", "-f",
            "IN-USE,BSSID,SSID,CHAN,FREQ,SIGNAL,SECURITY",
            "device", "wifi", "list", "--rescan", "auto"
        ]
        aps: List[WiFiAccessPoint] = []
        seen_bssids = set()
        try:
            res = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=7,
                shell=False,
            )
            if res.returncode == 0 and res.stdout:
                for line in res.stdout.splitlines():
                    if not line.strip():
                        continue
                    # Split only on unescaped colons (nmcli escapes colons inside BSSID/SSID as \:)
                    parts = re.split(r"(?<!\\):", line.strip())
                    if len(parts) >= 7:
                        in_use = parts[0].strip() == "*"
                        bssid = parts[1].replace("\\:", ":").strip().lower()
                        if not bssid or bssid in seen_bssids:
                            continue
                        seen_bssids.add(bssid)

                        ssid = parts[2].replace("\\:", ":").strip() or "<Gizli Ağ>"
                        chan_str = parts[3].strip()
                        chan = int(chan_str) if chan_str.isdigit() else 1

                        freq_digits = re.findall(r"\d+", parts[4])
                        freq = int(freq_digits[0]) if freq_digits else 2412

                        sig_str = parts[5].strip()
                        signal_pct = int(sig_str) if sig_str.isdigit() else 50
                        sec = parts[6].replace("\\:", ":").strip() or "Açık Ağ (Open)"

                        dbm = int((signal_pct / 2.0) - 100)
                        band = "5 GHz" if freq > 3000 else "2.4 GHz"

                        aps.append(WiFiAccessPoint(
                            ssid=ssid,
                            bssid=bssid,
                            signal_dbm=dbm,
                            signal_pct=signal_pct,
                            channel=chan,
                            frequency_mhz=freq,
                            band=band,
                            security=sec,
                            is_connected=in_use,
                        ))
        except Exception:
            pass

        return aps

    def _scan_with_iwlist(self, connected_bssid: str = "") -> List[WiFiAccessPoint]:
        """Fallback scanner using wireless-tools 'iwlist'."""
        if not shutil.which("iwlist"):
            return []

        raw_out = ""
        for prefix in (["sudo", "-n"], []):
            try:
                res = subprocess.run(
                    prefix + ["iwlist", self.interface, "scan"],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                    text=True,
                    timeout=7,
                    shell=False,
                )
                if res.returncode == 0 and "Cell " in res.stdout:
                    raw_out = res.stdout
                    break
            except Exception:
                continue

        if not raw_out:
            return []

        aps: List[WiFiAccessPoint] = []
        current_bssid = ""
        current_ssid = ""
        current_chan = 1
        current_freq = 2412
        current_sig = -80
        current_sec = "Açık Ağ (Open)"

        def _flush():
            if not current_bssid:
                return
            band = "5 GHz" if current_freq > 3000 else "2.4 GHz"
            pct = min(max(int(2 * (current_sig + 100)), 0), 100)
            aps.append(WiFiAccessPoint(
                ssid=current_ssid or "<Gizli Ağ>",
                bssid=current_bssid,
                signal_dbm=current_sig,
                signal_pct=pct,
                channel=current_chan,
                frequency_mhz=current_freq,
                band=band,
                security=current_sec,
                is_connected=(current_bssid == connected_bssid and bool(connected_bssid)),
            ))

        for line in raw_out.splitlines():
            line = line.strip()
            if line.startswith("Cell ") and "Address:" in line:
                _flush()
                current_bssid = line.split("Address:")[-1].strip().lower()
                current_ssid = ""
                current_chan = 1
                current_freq = 2412
                current_sig = -80
                current_sec = "Açık Ağ (Open)"
            elif line.startswith("ESSID:"):
                current_ssid = line.split(":", 1)[1].strip().strip('"')
            elif line.startswith("Channel:"):
                try:
                    current_chan = int(line.split(":")[1].strip())
                except Exception:
                    pass
            elif line.startswith("Frequency:"):
                try:
                    ghz = float(line.split(":")[1].split()[0])
                    current_freq = int(ghz * 1000)
                except Exception:
                    pass
            elif "Signal level=" in line:
                m = re.search(r"Signal level=(-?\d+)", line)
                if m:
                    current_sig = int(m.group(1))
            elif "Encryption key:on" in line:
                current_sec = "WPA/WPA2"
            elif "WPA2" in line:
                current_sec = "WPA2-PSK"

        _flush()
        return aps

    @staticmethod
    def _decode_iw_ssid(raw_ssid: str) -> str:
        """Decode hex escape sequences (e.g. \\xc3\\x9c) produced by iw scan for UTF-8 SSIDs."""
        if "\\x" not in raw_ssid:
            return raw_ssid
        try:
            b = raw_ssid.encode("latin1").decode("unicode_escape").encode("latin1")
            return b.decode("utf-8", errors="replace")
        except Exception:
            return raw_ssid

    @staticmethod
    def _freq_to_channel(freq: int) -> int:
        if freq == 2484:
            return 14
        if 2412 <= freq <= 2472:
            return (freq - 2412) // 5 + 1
        if 5170 <= freq <= 5825:
            return (freq - 5170) // 5 + 34
        return 1

    def _get_simulated_report(self, t_start: float) -> WiFiScanReport:
        aps = [
            WiFiAccessPoint("Corp-Enterprise", "00:00:5e:00:53:20", -45, 90, 36, 5180, "5 GHz", "WPA2-Enterprise (802.1X)", is_connected=True),
            WiFiAccessPoint("eduroam", "00:00:5e:00:53:21", -48, 88, 36, 5180, "5 GHz", "802.1X EAP"),
            WiFiAccessPoint("Corp-Staff", "00:00:5e:00:53:22", -52, 84, 44, 5220, "5 GHz", "WPA2-Enterprise (802.1X)"),
            WiFiAccessPoint("Guest-Portal", "00:00:5e:00:53:23", -58, 76, 6, 2437, "2.4 GHz", "Açık Ağ (Open)"),
            WiFiAccessPoint("Lab-Test-24G", "00:00:5e:00:53:24", -64, 68, 1, 2412, "2.4 GHz", "WPA2-PSK"),
            WiFiAccessPoint("IoT-Segment", "00:00:5e:00:53:25", -72, 54, 11, 2462, "2.4 GHz", "WPA2-PSK"),
            WiFiAccessPoint("Meeting-5G", "00:00:5e:00:53:26", -81, 38, 149, 5745, "5 GHz", "WPA3-SAE"),
        ]
        return WiFiScanReport(
            access_points=aps,
            total_aps=len(aps),
            count_24ghz=3,
            count_5ghz=4,
            best_24ghz_channel=1,
            channel_density={1: 1, 6: 1, 11: 1},
            connected_ssid="Corp-Enterprise",
            connected_ip="192.0.2.50",
            scan_duration_ms=(time.perf_counter() - t_start) * 1000.0,
            status_message="Simülasyon Modu",
        )

    # =========================================================================
    # Wi-Fi Connection Engine: 802.1X Enterprise (eduroam), WPA2/WPA3-PSK, Open
    # Security: autoconnect=no, optional domain-suffix-match, ps-safe secret passing,
    #           zero plaintext password retention on disk or object attributes.
    # =========================================================================
    def connect_network(
        self,
        ssid: str,
        auth_mode: str = "eap",            # "eap" (802.1X), "psk" (WPA2/WPA3), "open"
        identity: str = "",                # e.g. kullanici@campus.example
        password: str = "",
        eap_method: str = "ttls",          # "ttls" or "peap"
        phase2_auth: str = "pap",          # "pap" or "mschapv2"
        domain_suffix_match: str = "",     # Optional RADIUS TLS domain suffix e.g. radius.campus.example
    ) -> tuple[bool, str]:
        """
        Connect wlan0 to a wireless network using NetworkManager (nmcli) or wpa_supplicant (wpa_cli).
        Never passes passwords via command-line arguments (hidden from 'ps') and never persists
        plaintext passwords after connection.
        """
        clean_ssid = ssid.strip()
        if not clean_ssid:
            return False, "Hata: Geçerli bir Wi-Fi ağ adı (SSID) seçilmedi."

        mode = auth_mode.lower().strip()
        eap = eap_method.lower().strip() if eap_method.lower().strip() in ("ttls", "peap") else "ttls"
        p2 = phase2_auth.lower().strip() if phase2_auth.lower().strip() in ("pap", "mschapv2") else "pap"
        clean_domain = (domain_suffix_match or "").strip()

        if clean_domain and not _DOMAIN_SUFFIX_RE.match(clean_domain):
            return False, f"Hata: Geçersiz sunucu alan adı doğrulama değeri: {clean_domain}"

        if mode == "eap":
            if not identity.strip() or not password:
                return False, "Hata: 802.1X için kurumsal kimlik ve parola zorunludur."
        elif mode == "psk":
            if len(password) < 8:
                return False, "Hata: WPA2/WPA3 ağ parolası en az 8 karakter olmalıdır."

        if self.simulate:
            time.sleep(0.2)
            if mode == "eap":
                dom_note = f" | Domain: {clean_domain}" if clean_domain else ""
                return True, f"✓ {clean_ssid} ağına 802.1X ({eap.upper()}/{p2.upper()}) ile bağlanıldı ({identity.strip()}{dom_note})"
            return True, f"✓ {clean_ssid} kablosuz ağına bağlanıldı."

        self._ensure_wlan_up()

        # 1. Try NetworkManager (nmcli) first (Default on Raspberry Pi OS Bookworm)
        if shutil.which("nmcli"):
            ok, msg = self._connect_via_nmcli(
                clean_ssid, mode, identity.strip(), password, eap, p2, clean_domain
            )
            if ok:
                return True, msg

        # 2. Fallback to wpa_cli / wpa_supplicant via stdin (ps-safe, no save_config)
        if shutil.which("wpa_cli"):
            ok, msg = self._connect_via_wpa_cli(
                clean_ssid, mode, identity.strip(), password, eap, p2, clean_domain
            )
            if ok:
                return True, msg

        return False, f"{clean_ssid} ağına bağlanılamadı (Kimlik bilgilerini veya sinyal gücünü kontrol edin)."

    @staticmethod
    def _write_ephemeral_nm_passwd_file(secret_line: str) -> str:
        """Create a 0600 RAM-backed temporary secret file for nmcli passwd-file."""
        shm_dir = "/dev/shm" if os.path.isdir("/dev/shm") and os.access("/dev/shm", os.W_OK) else tempfile.gettempdir()
        fd, path = tempfile.mkstemp(prefix="cirak_nmsec_", dir=shm_dir, text=True)
        try:
            os.fchmod(fd, 0o600)
            payload = (secret_line + "\n").encode("utf-8")
            os.write(fd, payload)
            os.fsync(fd)
        finally:
            os.close(fd)
        return path

    @staticmethod
    def _shred_and_unlink(path: Optional[str]):
        """Overwrite ephemeral secret file with zeros and unlink immediately."""
        if not path:
            return
        try:
            if os.path.exists(path):
                size = os.path.getsize(path)
                with open(path, "r+b") as f:
                    f.write(b"\x00" * max(size, 64))
                    f.flush()
                    os.fsync(f.fileno())
                os.unlink(path)
        except Exception:
            try:
                os.unlink(path)
            except Exception:
                pass

    def _connect_via_nmcli(
        self,
        ssid: str,
        mode: str,
        identity: str,
        password: str,
        eap: str,
        phase2: str,
        domain_suffix_match: str = "",
    ) -> tuple[bool, str]:
        prof_name = f"cirak-wifi-{re.sub(r'[^a-zA-Z0-9_-]', '_', ssid)[:24]}"
        for prefix in ([], ["sudo", "-n"]):
            secret_file: Optional[str] = None
            try:
                subprocess.run(
                    prefix + ["nmcli", "radio", "wifi", "on"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=3,
                    shell=False,
                )
                for old_name in (prof_name, ssid):
                    subprocess.run(
                        prefix + ["nmcli", "connection", "delete", old_name],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        timeout=3,
                        shell=False,
                    )

                add_cmd = prefix + [
                    "nmcli", "connection", "add",
                    "type", "wifi",
                    "con-name", prof_name,
                    "ifname", self.interface,
                    "ssid", ssid,
                    "connection.autoconnect", "no",
                    "ipv4.method", "auto",
                ]

                if mode == "eap":
                    # password-flags 2 == NM_SETTING_SECRET_FLAG_NOT_SAVED (never written to disk)
                    add_cmd += [
                        "wifi-sec.key-mgmt", "wpa-eap",
                        "802-1x.eap", eap,
                        "802-1x.phase2-auth", phase2,
                        "802-1x.identity", identity,
                        "802-1x.password-flags", "2",
                    ]
                    if domain_suffix_match:
                        add_cmd += [
                            "802-1x.domain-suffix-match", domain_suffix_match,
                            "802-1x.system-ca-certs", "yes",
                        ]
                elif mode == "psk":
                    add_cmd += [
                        "wifi-sec.key-mgmt", "wpa-psk",
                        "wifi-sec.psk-flags", "2",
                    ]

                res_add = subprocess.run(
                    add_cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    timeout=6,
                    shell=False,
                )
                if res_add.returncode != 0:
                    continue

                up_cmd = prefix + ["nmcli", "--wait", "20", "connection", "up", prof_name]
                if mode == "eap":
                    secret_file = self._write_ephemeral_nm_passwd_file(f"802-1x.password:{password}")
                    up_cmd += ["passwd-file", secret_file]
                elif mode == "psk":
                    secret_file = self._write_ephemeral_nm_passwd_file(
                        f"802-11-wireless-security.psk:{password}"
                    )
                    up_cmd += ["passwd-file", secret_file]

                res_up = subprocess.run(
                    up_cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    timeout=23,
                    shell=False,
                )
                self._shred_and_unlink(secret_file)
                secret_file = None

                if res_up.returncode == 0:
                    time.sleep(0.6)
                    ip_cidr = NetworkDetector.get_ip_address_cidr(self.interface) or "DHCP Bekleniyor"
                    return True, f"✓ {ssid} ağına bağlanıldı (IP: {ip_cidr.split('/')[0]})"

                subprocess.run(
                    prefix + ["nmcli", "connection", "delete", prof_name],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=3,
                    shell=False,
                )
            except Exception:
                continue
            finally:
                self._shred_and_unlink(secret_file)

        return False, "NetworkManager (nmcli) bağlantısı başarısız."

    @staticmethod
    def _resolve_system_ca_cert() -> str:
        """Resolve installed system root CA bundle path for wpa_supplicant TLS verification."""
        for candidate in (
            "/etc/ssl/certs/ca-certificates.crt",
            "/etc/pki/tls/certs/ca-bundle.crt",
            "/etc/ssl/cert.pem",
        ):
            if os.path.isfile(candidate):
                return candidate
        return "/etc/ssl/certs/ca-certificates.crt"

    def _connect_via_wpa_cli(
        self,
        ssid: str,
        mode: str,
        identity: str,
        password: str,
        eap: str,
        phase2: str,
        domain_suffix_match: str = "",
    ) -> tuple[bool, str]:
        """
        Configure wpa_supplicant in-memory via interactive stdin so secrets never appear in 'ps' argv,
        and never invoke save_config so credentials are never written to disk.
        """
        esc_ssid = ssid.replace("\\", "\\\\").replace('"', '\\"')
        esc_id = identity.replace("\\", "\\\\").replace('"', '\\"')
        esc_pw = password.replace("\\", "\\\\").replace('"', '\\"')
        esc_dom = domain_suffix_match.replace("\\", "\\\\").replace('"', '\\"')

        for prefix in ([], ["sudo", "-n"]):
            net_id = ""
            try:
                res = subprocess.run(
                    prefix + ["wpa_cli", "-i", self.interface, "add_network"],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                    text=True,
                    timeout=3,
                    shell=False,
                )
                if res.returncode != 0 or not res.stdout.strip().splitlines()[-1].isdigit():
                    continue
                net_id = res.stdout.strip().splitlines()[-1]

                stdin_cmds = [f'set_network {net_id} ssid "{esc_ssid}"']
                if mode == "eap":
                    stdin_cmds.extend([
                        f"set_network {net_id} key_mgmt WPA-EAP",
                        f"set_network {net_id} eap {eap.upper()}",
                        f'set_network {net_id} identity "{esc_id}"',
                        f'set_network {net_id} password "{esc_pw}"',
                        f'set_network {net_id} phase2 "auth={phase2.upper()}"',
                    ])
                    if esc_dom:
                        ca_bundle = self._resolve_system_ca_cert().replace("\\", "\\\\").replace('"', '\\"')
                        stdin_cmds.append(f'set_network {net_id} ca_cert "{ca_bundle}"')
                        stdin_cmds.append(f'set_network {net_id} domain_suffix_match "{esc_dom}"')
                elif mode == "psk":
                    stdin_cmds.append(f'set_network {net_id} psk "{esc_pw}"')
                else:
                    stdin_cmds.append(f"set_network {net_id} key_mgmt NONE")

                stdin_cmds.extend([
                    f"enable_network {net_id}",
                    f"select_network {net_id}",
                    "quit",
                ])

                subprocess.run(
                    prefix + ["wpa_cli", "-i", self.interface],
                    input="\n".join(stdin_cmds) + "\n",
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    text=True,
                    timeout=5,
                    shell=False,
                )
                stdin_cmds.clear()

                # Wait up to 12s for WPA association
                associated = False
                for _ in range(12):
                    time.sleep(1.0)
                    st = subprocess.run(
                        prefix + ["wpa_cli", "-i", self.interface, "status"],
                        stdout=subprocess.PIPE,
                        stderr=subprocess.DEVNULL,
                        text=True,
                        timeout=2,
                        shell=False,
                    )
                    if "wpa_state=COMPLETED" in st.stdout:
                        associated = True
                        break

                if associated:
                    # Scrub plaintext password/psk from wpa_supplicant runtime config after PMK/MSK derivation
                    scrub_field = "password" if mode == "eap" else ("psk" if mode == "psk" else "")
                    if scrub_field:
                        subprocess.run(
                            prefix + ["wpa_cli", "-i", self.interface],
                            input=f'set_network {net_id} {scrub_field} ""\nquit\n',
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL,
                            text=True,
                            timeout=2,
                            shell=False,
                        )
                    if not NetworkDetector.get_ip_address_cidr(self.interface):
                        for dh_cmd in (["dhclient", "-1", self.interface], ["udhcpc", "-i", self.interface, "-n", "-q"]):
                            if shutil.which(dh_cmd[0]):
                                subprocess.run(
                                    prefix + dh_cmd,
                                    stdout=subprocess.DEVNULL,
                                    stderr=subprocess.DEVNULL,
                                    timeout=8,
                                    shell=False,
                                )
                                break
                    ip_cidr = NetworkDetector.get_ip_address_cidr(self.interface) or "Bağlı"
                    return True, f"✓ {ssid} ağına bağlanıldı (IP: {ip_cidr.split('/')[0]})"

                # Association failed: purge transient network entry immediately
                subprocess.run(
                    prefix + ["wpa_cli", "-i", self.interface, "remove_network", net_id],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=2,
                    shell=False,
                )
            except Exception:
                if net_id:
                    try:
                        subprocess.run(
                            prefix + ["wpa_cli", "-i", self.interface, "remove_network", net_id],
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL,
                            timeout=2,
                            shell=False,
                        )
                    except Exception:
                        pass
                continue
        return False, "wpa_supplicant bağlantısı zaman aşımına uğradı."

    def disconnect_network(self) -> tuple[bool, str]:
        """Disconnect wlan0 from current Wi-Fi network and purge temporary profiles."""
        if self.simulate:
            return True, "Kablosuz ağ bağlantısı kesildi."

        for prefix in ([], ["sudo", "-n"]):
            if shutil.which("nmcli"):
                try:
                    res = subprocess.run(
                        prefix + ["nmcli", "device", "disconnect", self.interface],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        timeout=5,
                        shell=False,
                    )
                    # Clean up any temporary cirak-wifi-* profiles
                    ls_res = subprocess.run(
                        prefix + ["nmcli", "-t", "-f", "NAME", "connection", "show"],
                        stdout=subprocess.PIPE,
                        stderr=subprocess.DEVNULL,
                        text=True,
                        timeout=3,
                        shell=False,
                    )
                    if ls_res.returncode == 0 and ls_res.stdout:
                        for cname in ls_res.stdout.splitlines():
                            cname = cname.strip()
                            if cname.startswith("cirak-wifi-"):
                                subprocess.run(
                                    prefix + ["nmcli", "connection", "delete", cname],
                                    stdout=subprocess.DEVNULL,
                                    stderr=subprocess.DEVNULL,
                                    timeout=3,
                                    shell=False,
                                )
                    if res.returncode == 0:
                        return True, "Wi-Fi bağlantısı kesildi."
                except Exception:
                    pass
            if shutil.which("wpa_cli"):
                try:
                    res = subprocess.run(
                        prefix + ["wpa_cli", "-i", self.interface, "disconnect"],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        timeout=4,
                        shell=False,
                    )
                    if res.returncode == 0:
                        return True, "Wi-Fi bağlantısı kesildi."
                except Exception:
                    pass
        return False, "Wi-Fi bağlantısı kesilemedi veya zaten bağlı değil."

    def get_active_ap_telemetry(self) -> Optional[Dict[str, str]]:
        """
        Return rich Access Point telemetry (SSID, BSSID MAC, Vendor OUI, Frequency/Channel,
        Signal dBm, TX Bitrate Mbps) when wlan0 is connected to an AP.
        Never fabricates TX bitrate when kernel/driver does not report it.
        """
        if self.simulate:
            return {
                "ssid": "eduroam",
                "bssid": "00:00:5e:00:53:21",
                "vendor": "IANA Documentation (RFC 7042)",
                "freq_mhz": "5180",
                "channel": "36 (5 GHz)",
                "signal_dbm": "-48",
                "bitrate_mbps": "433",
            }
        if not shutil.which("iw"):
            return None
        try:
            res = subprocess.run(
                ["iw", "dev", self.interface, "link"],
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=1.5,
                shell=False,
            )
            if res.returncode != 0 or "Connected to " not in res.stdout:
                return None

            bssid = ""
            ssid = ""
            freq = 0
            sig = -70
            bitrate = 0
            for ln in res.stdout.splitlines():
                ln = ln.strip()
                if ln.startswith("Connected to "):
                    bssid = ln.split()[2].lower()
                elif ln.startswith("SSID:"):
                    ssid = ln.split(":", 1)[1].strip()
                elif ln.startswith("freq:"):
                    try:
                        freq = int(float(ln.split()[1]))
                    except Exception:
                        pass
                elif ln.startswith("signal:"):
                    try:
                        sig = int(float(ln.split()[1]))
                    except Exception:
                        pass
                elif "bitrate:" in ln:
                    m = re.search(r"(\d+(?:\.\d+)?)\s*MBit/s", ln)
                    if m:
                        bitrate = int(float(m.group(1)))

            if not bssid:
                return None
            chan = self._freq_to_channel(freq) if freq else 1
            band = "5 GHz" if freq > 3000 else "2.4 GHz"
            vendor, is_unauth = NetworkDetector.identify_mac_vendor(bssid)
            return {
                "ssid": ssid or "Wi-Fi AP",
                "bssid": bssid,
                "vendor": vendor,
                "is_unauth": "1" if is_unauth else "0",
                "freq_mhz": str(freq),
                "channel": f"Kanal {chan} ({band})",
                "signal_dbm": str(sig),
                "bitrate_mbps": str(bitrate),
            }
        except Exception:
            return None

