"""
İleri Keşif & L2 Güvenlik Analizi View (Advanced Discovery - formerly RogueDHCPView):
Structured 3-Card Diagnostic Dashboard for 800x480 Touchscreen:
1. Top-Left Card: 🛡️ Yetkisiz (Rogue) DHCP Avcısı (L2 DHCP Discover Broadcast Analysis)
2. Top-Right Card: ⚡ IP Çakışması & ARP Probe Tespiti (RFC 5227 ACD & Gratuitous ARP Inspector)
3. Bottom Full-Width Card: 📊 SNMP Switch Port & Sensör Analizi (Touch SNMP Community String + SwitchSNMPDialog Launcher)
Supports both Dark and Light Industrial themes.
"""

from typing import Any, Dict, List, Optional
import time
from PySide6.QtCore import Qt, Signal, QThreadPool
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QFrame,
    QLineEdit,
)
from cirak import config
from cirak.backend.dhcp import DHCPTest
from cirak.backend.arp_conflict import ARPConflictDetector, ARPConflictReport
from cirak.backend.snmp_client import SNMPClient, SNMPSwitchReport
from cirak.backend.network_detector import NetworkDetector
from cirak.backend.lldp_cdp import LLDPCdpTest
from cirak.backend.settings_manager import SettingsManager
from cirak.core.models import TestResult, TestStatus
from cirak.core.worker import BaseWorker
from cirak.gui.theme import ThemeManager
from cirak.gui.views.settings_view import TouchableLineEdit, TouchKeypadDialog


class RogueDHCPView(QWidget):
    """İleri Keşif (Advanced Discovery: Rogue DHCP + IP Conflict/ARP Probe + SNMP Switch Inspector) view."""

    back_requested = Signal()

    def __init__(self, parent: QWidget = None):
        super().__init__(parent)
        self.settings_mgr = SettingsManager(simulate=False)
        self.dhcp_test = DHCPTest(simulate=False)
        self.arp_detector = ARPConflictDetector(simulate=False)
        self._dhcp_state = "idle"  # "idle", "clean", "rogue", "unmeasured"
        self._arp_state = "idle"   # "idle", "clean", "conflict", "unmeasured"
        self._last_is_rogue = False
        self._last_has_conflict = False
        self._dhcp_worker: Optional[BaseWorker] = None
        self._arp_worker: Optional[BaseWorker] = None
        self._snmp_worker: Optional[BaseWorker] = None
        self._init_ui()
        self.update_theme()

    def _detect_default_switch_ip(self) -> str:
        iface = NetworkDetector.get_active_interface()
        cached = LLDPCdpTest.get_cached_discovery(iface, max_age_sec=300.0)
        if cached and cached.get("management_ip"):
            ip = str(cached.get("management_ip")).strip()
            if "." in ip and not ip.startswith("-"):
                return ip
        gw = NetworkDetector.get_default_gateway()
        if gw and gw.get("gateway"):
            return gw["gateway"]
        return "192.0.2.1"

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 8, 12, 8)
        main_layout.setSpacing(8)

        # =========================================================
        # 1. Header Bar
        # =========================================================
        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(8)

        self.back_btn = QPushButton("← Geri")
        self.back_btn.setFixedSize(70, 30)
        self.back_btn.setCursor(Qt.PointingHandCursor)
        self.back_btn.clicked.connect(self.back_requested.emit)

        self.title_lbl = QLabel("İleri Keşif (Yetkisiz DHCP • IP Çakışması • SNMP Switch)")
        t_font = QFont("DejaVu Sans", 11, QFont.Bold)
        self.title_lbl.setFont(t_font)

        self.btn_run_all = QPushButton("⚡ Tüm L2 Güvenlik Testlerini Başlat")
        self.btn_run_all.setProperty("class", "PrimaryBtn")
        self.btn_run_all.setFixedHeight(30)
        self.btn_run_all.setCursor(Qt.PointingHandCursor)
        self.btn_run_all.clicked.connect(self._run_all_l2_scans)

        header.addWidget(self.back_btn)
        header.addWidget(self.title_lbl)
        header.addStretch()
        header.addWidget(self.btn_run_all)
        main_layout.addLayout(header)

        # =========================================================
        # 2. Top Row: 2 Side-by-Side Cards (Rogue DHCP & IP Conflict / ARP Probe)
        # =========================================================
        top_row = QHBoxLayout()
        top_row.setSpacing(10)

        # --- Card 1: Yetkisiz (Rogue) DHCP Avcısı ---
        self.rogue_card = QFrame()
        self.rogue_card.setObjectName("RogueStatusCard")
        l_rogue = QVBoxLayout(self.rogue_card)
        l_rogue.setContentsMargins(12, 8, 12, 8)
        l_rogue.setSpacing(4)

        r_hdr = QHBoxLayout()
        self.lbl_r1 = QLabel("🛡️ YETKİSİZ (ROGUE) DHCP AVCISI")
        self.badge_rogue = QLabel("HAZIR")
        self.badge_rogue.setTextFormat(Qt.PlainText)
        self.badge_rogue.setFont(QFont("DejaVu Sans Mono", 8, QFont.Bold))
        r_hdr.addWidget(self.lbl_r1)
        r_hdr.addStretch()
        r_hdr.addWidget(self.badge_rogue)

        gw = NetworkDetector.get_default_gateway()
        gw_ip = gw["gateway"] if (gw and gw.get("gateway")) else "Algılanmadı"
        gw_mac = (NetworkDetector.get_gateway_mac(gw_ip) if (gw and gw.get("gateway")) else None) or "--"
        real_ip = NetworkDetector.get_ip_address_cidr() or "Atanmadı"

        self.rogue_details = QLabel(
            f"Varsayılan Geçit: {gw_ip} ({gw_mac})\n"
            f"Atanan IP       : {real_ip}\n"
            f"Durum           : L2 DHCP Discover analizine hazır."
        )
        self.rogue_details.setTextFormat(Qt.PlainText)
        self.rogue_details.setWordWrap(True)

        self.scan_btn = QPushButton("🔍 Yetkisiz DHCP Taraması Başlat")
        self.scan_btn.setFixedHeight(27)
        self.scan_btn.setCursor(Qt.PointingHandCursor)
        self.scan_btn.clicked.connect(self._run_scan)

        l_rogue.addLayout(r_hdr)
        l_rogue.addWidget(self.rogue_details)
        l_rogue.addStretch()
        l_rogue.addWidget(self.scan_btn)

        # --- Card 2: IP Çakışması & ARP Probe Tespiti (RFC 5227) ---
        self.arp_card = QFrame()
        self.arp_card.setObjectName("ArpConflictCard")
        l_arp = QVBoxLayout(self.arp_card)
        l_arp.setContentsMargins(12, 8, 12, 8)
        l_arp.setSpacing(4)

        a_hdr = QHBoxLayout()
        self.lbl_arp_title = QLabel("⚡ IP ÇAKIŞMASI & ARP PROBE")
        self.badge_arp = QLabel("HAZIR")
        self.badge_arp.setTextFormat(Qt.PlainText)
        self.badge_arp.setFont(QFont("DejaVu Sans Mono", 8, QFont.Bold))
        a_hdr.addWidget(self.lbl_arp_title)
        a_hdr.addStretch()
        a_hdr.addWidget(self.badge_arp)

        iface = NetworkDetector.get_active_interface()
        local_mac = NetworkDetector.get_mac_address(iface) or "--"

        self.arp_details = QLabel(
            f"Yerel IP/MAC : {real_ip.split('/')[0]} ({local_mac})\n"
            f"ARP Probe    : RFC 5227 (0.0.0.0 -> Hedef IP)\n"
            f"Durum        : Çift IP ve ARP sahteciliği kontrolüne hazır."
        )
        self.arp_details.setTextFormat(Qt.PlainText)
        self.arp_details.setWordWrap(True)

        self.btn_arp_conflict = QPushButton("⚡ IP Çakışması ve ARP Probe Testi")
        self.btn_arp_conflict.setFixedHeight(27)
        self.btn_arp_conflict.setCursor(Qt.PointingHandCursor)
        self.btn_arp_conflict.clicked.connect(self._run_arp_conflict_scan)

        l_arp.addLayout(a_hdr)
        l_arp.addWidget(self.arp_details)
        l_arp.addStretch()
        l_arp.addWidget(self.btn_arp_conflict)

        top_row.addWidget(self.rogue_card, 1)
        top_row.addWidget(self.arp_card, 1)
        main_layout.addLayout(top_row, 3)

        # =========================================================
        # 3. Bottom Full-Width Card: SNMP Switch Port & Sensör Analizi
        # =========================================================
        self.snmp_card = QFrame()
        self.snmp_card.setObjectName("SnmpInspectorCard")
        l_snmp = QVBoxLayout(self.snmp_card)
        l_snmp.setContentsMargins(12, 8, 12, 8)
        l_snmp.setSpacing(6)

        s_hdr = QHBoxLayout()
        self.lbl_snmp_title = QLabel("📊 SNMP ANAHTARLAMA PORT & SENSÖR ANALİZİ (IF-MIB)")
        self.badge_snmp = QLabel("SNMPv2c UDP/161")
        self.badge_snmp.setTextFormat(Qt.PlainText)
        self.badge_snmp.setFont(QFont("DejaVu Sans Mono", 8, QFont.Bold))
        s_hdr.addWidget(self.lbl_snmp_title)
        s_hdr.addStretch()
        s_hdr.addWidget(self.badge_snmp)
        l_snmp.addLayout(s_hdr)

        # Touch Input Row: Switch IP + Masked SNMP Community + Action Buttons
        settings = self.settings_mgr.settings
        ctrl_row = QHBoxLayout()
        ctrl_row.setSpacing(6)

        self.lbl_sw_ip = QLabel("Switch IP:")
        self.inp_sw_ip = TouchableLineEdit(self._detect_default_switch_ip())
        self.inp_sw_ip.setFixedWidth(116)
        self.inp_sw_ip.setFixedHeight(28)
        self.inp_sw_ip.tapped.connect(lambda: self._open_keypad(self.inp_sw_ip, "Switch Yönetim IP Adresi", "ip"))

        self.lbl_comm = QLabel("Topluluk:")
        self.inp_comm = TouchableLineEdit(settings.snmp_community or "public")
        self.inp_comm.setEchoMode(QLineEdit.Password)
        self.inp_comm.setFixedWidth(92)
        self.inp_comm.setFixedHeight(28)
        self.inp_comm.tapped.connect(lambda: self._open_keypad(self.inp_comm, "SNMP Topluluk Değeri", "snmp"))

        self.btn_toggle_comm = QPushButton("Göster")
        self.btn_toggle_comm.setFixedSize(50, 28)
        self.btn_toggle_comm.setCursor(Qt.PointingHandCursor)
        self.btn_toggle_comm.clicked.connect(self._toggle_comm_visibility)

        self.btn_snmp_quick = QPushButton("⚡ Hızlı Sorgu")
        self.btn_snmp_quick.setFixedHeight(28)
        self.btn_snmp_quick.setCursor(Qt.PointingHandCursor)
        self.btn_snmp_quick.clicked.connect(self._run_quick_snmp)

        self.btn_snmp_modal = QPushButton("📊 Port ve Sıcaklık Tablosu")
        self.btn_snmp_modal.setProperty("class", "PrimaryBtn")
        self.btn_snmp_modal.setFixedHeight(28)
        self.btn_snmp_modal.setCursor(Qt.PointingHandCursor)
        self.btn_snmp_modal.clicked.connect(self._open_snmp_dialog)

        ctrl_row.addWidget(self.lbl_sw_ip)
        ctrl_row.addWidget(self.inp_sw_ip)
        ctrl_row.addWidget(self.lbl_comm)
        ctrl_row.addWidget(self.inp_comm)
        ctrl_row.addWidget(self.btn_toggle_comm)
        ctrl_row.addWidget(self.btn_snmp_quick)
        ctrl_row.addWidget(self.btn_snmp_modal, 1)
        l_snmp.addLayout(ctrl_row)

        self.lbl_snmp_summary = QLabel(
            "💡 İpucu: Switch IP veya gizli SNMP topluluk alanına dokunarak ekran klavyesiyle değer girebilir, "
            "port durumlarını (UP / DOWN / Admin-Down) ve kasa sıcaklığını (°C) inceleyebilirsiniz."
        )
        self.lbl_snmp_summary.setTextFormat(Qt.PlainText)
        self.lbl_snmp_summary.setWordWrap(True)
        l_snmp.addWidget(self.lbl_snmp_summary)

        main_layout.addWidget(self.snmp_card, 2)

    def _toggle_comm_visibility(self):
        if self.inp_comm.echoMode() == QLineEdit.Password:
            self.inp_comm.setEchoMode(QLineEdit.Normal)
            self.btn_toggle_comm.setText("Gizle")
        else:
            self.inp_comm.setEchoMode(QLineEdit.Password)
            self.btn_toggle_comm.setText("Göster")

    def _open_keypad(self, target_input: TouchableLineEdit, title: str, mode: str):
        dlg = TouchKeypadDialog(title=title, initial_value=target_input.text(), mode=mode, parent=self.window())
        if dlg.exec():
            val = dlg.result_text.strip()
            if val:
                target_input.setText(val)
                if target_input is self.inp_comm:
                    self.settings_mgr.settings.snmp_community = val
                    self.settings_mgr.save()

    def _open_snmp_dialog(self):
        from cirak.gui.dialogs.snmp_switch_dialog import SwitchSNMPDialog
        ip = self.inp_sw_ip.text().strip()
        comm = self.inp_comm.text().strip() or "public"
        if self.settings_mgr.settings.snmp_community != comm:
            self.settings_mgr.settings.snmp_community = comm
            self.settings_mgr.save()
        dlg = SwitchSNMPDialog(initial_ip=ip, initial_community=comm, parent=self.window())
        dlg.exec()

    def update_theme(self):
        """Apply Dark or Light theme palette to all 3 Advanced Discovery cards with 1:1 state parity."""
        is_dark = ThemeManager.get_current_theme() == config.THEME_DARK
        colors = ThemeManager.get_colors()
        card_bg = colors["card_bg"]
        text_pri = colors["text_primary"]
        text_sec = colors["text_secondary"]

        self.title_lbl.setStyleSheet(
            f"background: transparent; font-size: 12px; font-weight: 800; color: {colors['accent_amber']};"
        )

        # Card 1: Rogue DHCP (idle / clean / rogue / unmeasured)
        if self._dhcp_state == "rogue" or self._last_is_rogue:
            r_bg = "#450a0a" if is_dark else "#fee2e2"
            r_border = colors["status_error"]
            r_fg = colors["status_error"]
            r_badge_bg = "#450a0a" if is_dark else "#fee2e2"
            r_detail_fg = colors["status_error"]
        elif self._dhcp_state == "clean":
            r_bg = card_bg
            r_border = colors["status_success"]
            r_fg = colors["status_success"]
            r_badge_bg = "#022c22" if is_dark else "#dcfce7"
            r_detail_fg = text_pri
        elif self._dhcp_state == "unmeasured":
            r_bg = card_bg
            r_border = colors["status_warning"]
            r_fg = colors["status_warning"]
            r_badge_bg = "#451a03" if is_dark else "#fef3c7"
            r_detail_fg = colors["status_warning"]
        else:
            r_bg = card_bg
            r_border = colors["accent_amber"]
            r_fg = colors["accent_amber"]
            r_badge_bg = "#451a03" if is_dark else "#fef3c7"
            r_detail_fg = text_pri

        self.rogue_card.setStyleSheet(f"""
            QFrame#RogueStatusCard {{
                background-color: {r_bg};
                border: 1.5px solid {r_border};
                border-radius: 10px;
            }}
            QFrame#RogueStatusCard QLabel {{
                background: transparent;
                border: none;
            }}
        """)
        self.lbl_r1.setStyleSheet(f"color: {r_fg}; font-weight: 900; font-size: 11px;")
        self.badge_rogue.setStyleSheet(f"""
            background-color: {r_badge_bg};
            color: {r_fg};
            border: 1px solid {r_fg};
            border-radius: 4px;
            padding: 1px 6px;
        """)
        self.rogue_details.setStyleSheet(
            f"font-family: 'DejaVu Sans Mono', monospace; font-size: 10px; color: {r_detail_fg};"
        )
        self.scan_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {'#451a03' if is_dark else '#fef3c7'};
                color: {colors['accent_amber']};
                border: 1px solid {colors['accent_amber']};
                border-radius: 6px;
                font-size: 10px;
                font-weight: 800;
            }}
        """)

        # Card 2: ARP Conflict & Probe
        if self._arp_state == "conflict" or self._last_has_conflict:
            a_bg = "#450a0a" if is_dark else "#fee2e2"
            a_border = colors["status_error"]
            a_fg = colors["status_error"]
            a_badge_bg = "#450a0a" if is_dark else "#fee2e2"
            a_detail_fg = colors["status_error"]
        elif self._arp_state == "clean":
            a_bg = card_bg
            a_border = colors["status_success"]
            a_fg = colors["status_success"]
            a_badge_bg = "#022c22" if is_dark else "#dcfce7"
            a_detail_fg = text_pri
        elif self._arp_state == "unmeasured":
            a_bg = card_bg
            a_border = colors["status_warning"]
            a_fg = colors["status_warning"]
            a_badge_bg = "#451a03" if is_dark else "#fef3c7"
            a_detail_fg = colors["status_warning"]
        else:
            a_bg = card_bg
            a_border = colors["accent_cyan"]
            a_fg = colors["accent_cyan"]
            a_badge_bg = "#083344" if is_dark else "#e0f2fe"
            a_detail_fg = text_pri

        self.arp_card.setStyleSheet(f"""
            QFrame#ArpConflictCard {{
                background-color: {a_bg};
                border: 1.5px solid {a_border};
                border-radius: 10px;
            }}
            QFrame#ArpConflictCard QLabel {{
                background: transparent;
                border: none;
            }}
        """)
        self.lbl_arp_title.setStyleSheet(f"color: {a_fg}; font-weight: 900; font-size: 11px;")
        self.badge_arp.setStyleSheet(f"""
            background-color: {a_badge_bg};
            color: {a_fg};
            border: 1px solid {a_fg};
            border-radius: 4px;
            padding: 1px 6px;
        """)
        self.arp_details.setStyleSheet(
            f"font-family: 'DejaVu Sans Mono', monospace; font-size: 10px; color: {a_detail_fg};"
        )
        self.btn_arp_conflict.setStyleSheet(f"""
            QPushButton {{
                background-color: {'#083344' if is_dark else '#e0f2fe'};
                color: {colors['accent_cyan']};
                border: 1px solid {colors['accent_cyan']};
                border-radius: 6px;
                font-size: 10px;
                font-weight: 800;
            }}
        """)

        # Card 3: SNMP Switch Port & Sensor Inspector
        self.snmp_card.setStyleSheet(f"""
            QFrame#SnmpInspectorCard {{
                background-color: {card_bg};
                border: 1.5px solid {colors['accent_indigo']};
                border-radius: 10px;
            }}
            QFrame#SnmpInspectorCard QLabel {{
                background: transparent;
                border: none;
            }}
        """)
        self.lbl_snmp_title.setStyleSheet(f"color: {colors['accent_indigo']}; font-weight: 900; font-size: 11px;")
        self.badge_snmp.setStyleSheet(f"""
            background-color: {'#1e1b4b' if is_dark else '#e0e7ff'};
            color: {colors['accent_indigo']};
            border: 1px solid {colors['accent_indigo']};
            border-radius: 4px;
            padding: 1px 6px;
        """)
        for lbl in [self.lbl_sw_ip, self.lbl_comm]:
            lbl.setStyleSheet(f"color: {text_sec}; font-size: 10px; font-weight: 800;")

        inp_style = f"""
            QLineEdit {{
                background-color: {'#090d16' if is_dark else '#ffffff'};
                color: {text_pri};
                border: 1.5px solid {colors['accent_indigo']};
                border-radius: 6px;
                padding: 2px 6px;
                font-family: "DejaVu Sans Mono", monospace;
                font-size: 11px;
                font-weight: 800;
            }}
        """
        self.inp_sw_ip.setStyleSheet(inp_style)
        self.inp_comm.setStyleSheet(inp_style)
        self.btn_toggle_comm.setStyleSheet(
            f"font-size: 10px; font-weight: 800; padding: 1px 4px; color: {colors['accent_indigo']}; border: 1px solid {colors['accent_indigo']}; border-radius: 5px;"
        )
        self.btn_snmp_quick.setStyleSheet(f"""
            QPushButton {{
                background-color: {'#1e1b4b' if is_dark else '#e0e7ff'};
                color: {colors['accent_indigo']};
                border: 1px solid {colors['accent_indigo']};
                border-radius: 6px;
                padding: 2px 8px;
                font-size: 10px;
                font-weight: 800;
            }}
        """)
        self.lbl_snmp_summary.setStyleSheet(
            f"font-family: 'DejaVu Sans Mono', monospace; font-size: 10px; color: {text_sec};"
        )

    def _run_all_l2_scans(self):
        self._run_scan()
        self._run_arp_conflict_scan()

    def _run_scan(self):
        """Run Rogue DHCP L2 scan on background worker thread."""
        self.scan_btn.setText("DHCP Taranıyor...")
        self.scan_btn.setEnabled(False)
        self.badge_rogue.setText("DİNLENİYOR")

        self._dhcp_worker = BaseWorker(self.dhcp_test.run)
        self._dhcp_worker.signals.result.connect(self._on_dhcp_finished, Qt.QueuedConnection)
        self._dhcp_worker.signals.error.connect(self._on_dhcp_error, Qt.QueuedConnection)
        QThreadPool.globalInstance().start(self._dhcp_worker)

    @staticmethod
    def _normalize_offer(item: Any) -> Dict[str, Any]:
        if isinstance(item, dict):
            return dict(item)
        if isinstance(item, str):
            return {
                "offered_ip": "",
                "server_id": item,
                "server_mac": "--",
                "router": "",
                "response_time_ms": 0.0,
                "is_rogue": True,
            }
        return {
            "offered_ip": getattr(item, "offered_ip", ""),
            "server_id": getattr(item, "server_id", ""),
            "server_mac": getattr(item, "server_mac", ""),
            "router": getattr(item, "router", ""),
            "response_time_ms": getattr(item, "response_time_ms", 0.0),
            "is_rogue": bool(getattr(item, "is_rogue", False)),
        }

    def _on_dhcp_finished(self, res):
        self.scan_btn.setText("🔍 Yetkisiz DHCP Taraması Başlat")
        self.scan_btn.setEnabled(True)

        status = getattr(res, "status", None)
        details = getattr(res, "details", None) or {}
        raw_offers = details.get("offers") or []
        offers: List[Dict[str, Any]] = [self._normalize_offer(o) for o in raw_offers]
        explicit_rogues = [
            self._normalize_offer(r)
            for r in (details.get("rogue_offers") or details.get("rogue_servers") or [])
        ]

        offers_count = details.get("offers_count")
        dhcp_responded = details.get("dhcp_responded")
        passive_fallback_only = (
            not offers
            and offers_count is None
            and "interface" in details
            and "response_time_ms" not in details
        )
        no_measurement = (
            dhcp_responded is False
            or ("is_rogue" in details and details.get("is_rogue") is None)
            or status in (TestStatus.FAILED, TestStatus.SKIPPED)
            or bool(details.get("error"))
            or offers_count == 0
            or passive_fallback_only
            or (not offers and not explicit_rogues and not details.get("server_id") and not details.get("offered_ip"))
        )

        if no_measurement:
            self._last_is_rogue = False
            self._dhcp_state = "unmeasured"
            self.badge_rogue.setText("YANIT YOK / ÖLÇÜLEMEDİ")
            reason = str(details.get("error") or "DHCPOFFER yanıtı alınamadı (port/izin veya hat kısıtı).")
            self.rogue_details.setText(
                f"⚠ Durum : YANIT YOK / ÖLÇÜLEMEDİ\n"
                f"Detay   : {reason[:58]}\n"
                f"Sonuç   : Aktif teklif alınmadan ağ temiz kabul edilemez."
            )
            self.update_theme()
            return

        if not offers and (details.get("server_id") or details.get("offered_ip")):
            offers = [
                {
                    "offered_ip": details.get("offered_ip", ""),
                    "server_id": details.get("server_id", ""),
                    "server_mac": details.get("server_mac", ""),
                    "router": details.get("router", ""),
                    "response_time_ms": details.get("response_time_ms", 0.0),
                    "is_rogue": bool(details.get("is_rogue") or details.get("has_rogue")),
                }
            ]

        rogue_list: List[Dict[str, Any]] = [o for o in offers if o.get("is_rogue")]
        for er in explicit_rogues:
            if not any(r.get("server_id") == er.get("server_id") and r.get("server_mac") == er.get("server_mac") for r in rogue_list):
                rogue_list.append(er)

        # If multiple distinct DHCP servers respond and none were pre-marked via whitelist,
        # identify non-gateway / conflicting servers as unauthorized offers.
        distinct_ids = [oid for oid in dict.fromkeys(o.get("server_id") for o in offers) if oid]
        if not rogue_list and len(distinct_ids) > 1:
            gw = NetworkDetector.get_default_gateway()
            gw_ip = gw.get("gateway") if gw else None
            if gw_ip and any(o.get("server_id") == gw_ip or o.get("router") == gw_ip for o in offers):
                rogue_list = [o for o in offers if o.get("server_id") != gw_ip and o.get("router") != gw_ip]
            else:
                rogue_list = offers[1:]

        auth_list = [o for o in offers if o not in rogue_list]
        has_rogue = bool(rogue_list) or bool(details.get("is_rogue")) or bool(details.get("has_rogue"))

        if has_rogue:
            self._last_is_rogue = True
            self._dhcp_state = "rogue"
            self.badge_rogue.setText("🚨 YETKİSİZ DHCP!")
            display_rogues = rogue_list if rogue_list else offers[:1]
            lines = []
            for r in display_rogues[:2]:
                r_ip = r.get("server_id") or "Bilinmiyor"
                r_mac = r.get("server_mac") or "--"
                off_ip = r.get("offered_ip") or "--"
                lines.append(f"🚨 Yetkisiz: {r_ip} ({r_mac}) → {off_ip}")
            if len(display_rogues) > 2:
                lines[-1] += f" (+{len(display_rogues) - 2})"

            total_cnt = offers_count or len(offers) or len(display_rogues)
            if auth_list:
                auth_ids = ", ".join(str(a.get("server_id") or "?") for a in auth_list[:2])
                lines.append(f"Toplam {total_cnt} teklif (Yetkili: {auth_ids}) • Portu inceleyin!")
            else:
                lines.append(f"Toplam {total_cnt} teklif • Ağda yetkisiz DHCP sunucusu aktif!")
            self.rogue_details.setText("\n".join(lines))
            self.update_theme()
        else:
            self._last_is_rogue = False
            self._dhcp_state = "clean"
            self.badge_rogue.setText("✓ AĞ TEMİZ")
            primary = auth_list[0] if auth_list else {}
            srv_ip = primary.get("server_id") or details.get("server_id") or "Doğrulandı"
            srv_mac = primary.get("server_mac") or details.get("server_mac") or "--"
            off_ip = primary.get("offered_ip") or details.get("offered_ip") or "--"
            total_cnt = offers_count or len(offers) or 1
            self.rogue_details.setText(
                f"✓ Yetkili Sunucu: {srv_ip} ({srv_mac})\n"
                f"Teklif Edilen IP: {off_ip} ({total_cnt} yanıt doğrulandı)\n"
                f"Sonuç           : Yetkisiz (Rogue) DHCP sunucusuna rastlanmadı."
            )
            self.update_theme()

    def _on_dhcp_error(self, _err):
        self.scan_btn.setText("🔍 Yetkisiz DHCP Taraması Başlat")
        self.scan_btn.setEnabled(True)
        self._last_is_rogue = False
        self._dhcp_state = "unmeasured"
        self.badge_rogue.setText("YANIT YOK / ÖLÇÜLEMEDİ")
        self.rogue_details.setText(
            "⚠ Durum : YANIT YOK / ÖLÇÜLEMEDİ\n"
            "Detay   : DHCP soket sorgusu tamamlanamadı.\n"
            "Sonuç   : Ölçüm yapılamadığı için ağ temiz kabul edilmedi."
        )
        self.update_theme()

    def _run_arp_conflict_scan(self):
        """Run RFC 5227 Duplicate IP & Active ARP Probe scan on background worker thread."""
        self.btn_arp_conflict.setText("ARP Probe Gönderiliyor...")
        self.btn_arp_conflict.setEnabled(False)
        self.badge_arp.setText("TARANIYOR")

        self._arp_worker = BaseWorker(self.arp_detector.run_scan)
        self._arp_worker.signals.result.connect(self._on_arp_finished, Qt.QueuedConnection)
        self._arp_worker.signals.error.connect(self._on_arp_error, Qt.QueuedConnection)
        QThreadPool.globalInstance().start(self._arp_worker)

    def _on_arp_finished(self, rep: ARPConflictReport):
        self.btn_arp_conflict.setText("⚡ IP Çakışması ve ARP Probe Testi")
        self.btn_arp_conflict.setEnabled(True)

        if rep.has_conflict and rep.conflicts:
            self._last_has_conflict = True
            self._arp_state = "conflict"
            self.badge_arp.setText("🚨 ÇAKIŞMA!")
            self.arp_details.setText("🚨 " + "\n".join(rep.conflicts[:2]))
            self.update_theme()
        elif not rep.local_ip or rep.local_ip in ("--", "0.0.0.0", "Yok"):
            self._last_has_conflict = False
            self._arp_state = "unmeasured"
            self.badge_arp.setText("YANIT YOK / ÖLÇÜLEMEDİ")
            self.arp_details.setText(
                "⚠ Aktif arayüzde atanmış IPv4 adresi bulunamadı.\n"
                "RFC 5227 ARP çakışma kontrolü için geçerli IP gereklidir."
            )
            self.update_theme()
        else:
            self._last_has_conflict = False
            self._arp_state = "clean"
            self.badge_arp.setText("✓ ÇAKIŞMA YOK")
            nodes_str = "\n".join(rep.verified_nodes[:2]) if rep.verified_nodes else f"✓ Yerel IP: {rep.local_ip} | Geçit: {rep.gateway_ip}"
            self.arp_details.setText(
                f"{nodes_str}\n"
                f"ARP Tablosu: {rep.active_arp_entries} komşu | Probe: {rep.arp_probes_captured} paket ({rep.duration_ms:.0f} ms)"
            )
            self.update_theme()

    def _on_arp_error(self, _err):
        self.btn_arp_conflict.setText("⚡ IP Çakışması ve ARP Probe Testi")
        self.btn_arp_conflict.setEnabled(True)
        self._last_has_conflict = False
        self._arp_state = "unmeasured"
        self.badge_arp.setText("ÖLÇÜLEMEDİ")
        self.arp_details.setText("⚠ ARP çakışma taraması sırasında hata oluştu (ölçülemedi).")
        self.update_theme()

    def _run_quick_snmp(self):
        """Run quick inline SNMP summary check without leaking community string on screen."""
        ip = self.inp_sw_ip.text().strip()
        comm = self.inp_comm.text().strip() or "public"
        if self.settings_mgr.settings.snmp_community != comm:
            self.settings_mgr.settings.snmp_community = comm
            self.settings_mgr.save()

        self.btn_snmp_quick.setEnabled(False)
        self.btn_snmp_quick.setText("Sorgulanıyor...")
        self.lbl_snmp_summary.setText(f"⏳ {ip} adresine SNMPv2c (UDP/161) sorgusu gönderiliyor...")

        def _task():
            client = SNMPClient(target_ip=ip, community=comm, timeout_sec=1.5, simulate=False)
            return client.query_switch()

        self._snmp_worker = BaseWorker(_task)
        self._snmp_worker.signals.result.connect(self._on_quick_snmp_done, Qt.QueuedConnection)
        self._snmp_worker.signals.error.connect(self._on_quick_snmp_err, Qt.QueuedConnection)
        QThreadPool.globalInstance().start(self._snmp_worker)

    def _on_quick_snmp_done(self, rep: SNMPSwitchReport):
        colors = ThemeManager.get_colors()
        self.btn_snmp_quick.setEnabled(True)
        self.btn_snmp_quick.setText("⚡ Hızlı Sorgu")

        if rep.reachable:
            temp_txt = f"{rep.temperature_c}°C" if rep.temperature_c is not None else "Sensör Yok"
            cpu_txt = f"%{rep.cpu_load_pct}" if rep.cpu_load_pct is not None else "--"
            self.badge_snmp.setText(f"✓ {rep.sys_name[:18]}")
            self.lbl_snmp_summary.setText(
                f"✓ Switch: {rep.sys_name} | Sıcaklık: {temp_txt} | CPU: {cpu_txt} | "
                f"Portlar: {rep.up_ports} AÇIK (UP), {rep.down_ports} BOŞTA (DOWN), {rep.admin_down_ports} KAPALI (Admin-Down)"
            )
            self.lbl_snmp_summary.setStyleSheet(
                f"font-family: 'DejaVu Sans Mono', monospace; font-size: 10px; color: {colors['status_success']}; font-weight: bold;"
            )
        else:
            self.badge_snmp.setText("YANIT YOK")
            self.lbl_snmp_summary.setText(f"⚠ {rep.error_message}")
            self.lbl_snmp_summary.setStyleSheet(
                f"font-family: 'DejaVu Sans Mono', monospace; font-size: 10px; color: {colors['status_warning']}; font-weight: bold;"
            )

    def _on_quick_snmp_err(self, _err):
        self.btn_snmp_quick.setEnabled(True)
        self.btn_snmp_quick.setText("⚡ Hızlı Sorgu")
        self.badge_snmp.setText("YANIT YOK")
