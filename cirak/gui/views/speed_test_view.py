"""
Dual-Stream Speed Test View for Ç.I.R.A.K.
Side-by-side comparison of:
  - Internal Network (Campus / LAN Capacity via active iPerf3 endpoint, or honest RTT/reachability telemetry)
  - External Network (Global Internet CDN / Multi-stream HTTP)
Supports seamless Dark and Light Industrial themes within fixed 800x480 layout.
"""

from typing import Optional
from PySide6.QtCore import Qt, Signal, QThreadPool
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QPushButton,
    QFrame,
    QProgressBar,
)
from cirak import config
from cirak.backend.speed_test import SpeedTestEngine, DualSpeedTestReport, SpeedTargetResult
from cirak.core.worker import BaseWorker
from cirak.gui.theme import ThemeManager


class SpeedColumnCard(QFrame):
    """Side card displaying speed metrics for internal or external target."""

    def __init__(
        self,
        title: str,
        subtitle: str,
        accent_color: str,
        is_internal: bool = False,
        parent: QWidget = None,
    ):
        super().__init__(parent)
        self.setObjectName("SpeedColumnCard")
        self.accent_color = accent_color
        self.title_text = title
        self.subtitle_text = subtitle
        self.is_internal = is_internal
        self._last_state = "reset"
        self._last_res: Optional[SpeedTargetResult] = None
        self._init_ui()
        self.reset_card()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(8)

        # Header: Title + Target Subtitle
        header_box = QVBoxLayout()
        header_box.setSpacing(2)

        self.title_label = QLabel(self.title_text)
        self.title_label.setTextFormat(Qt.PlainText)
        t_font = QFont("DejaVu Sans", 11, QFont.Bold)
        self.title_label.setFont(t_font)

        self.sub_label = QLabel(self.subtitle_text)
        self.sub_label.setTextFormat(Qt.PlainText)
        s_font = QFont("DejaVu Sans Mono", 9)
        self.sub_label.setFont(s_font)

        header_box.addWidget(self.title_label)
        header_box.addWidget(self.sub_label)
        layout.addLayout(header_box)

        # Large Digital Speed Value
        self.speed_val_label = QLabel("-- Mbps")
        self.speed_val_label.setTextFormat(Qt.PlainText)
        val_font = QFont("DejaVu Sans Mono", 22, QFont.Bold)
        self.speed_val_label.setFont(val_font)
        self.speed_val_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.speed_val_label)

        # Status badge below speed
        self.quality_badge = QLabel("BEKLİYOR")
        self.quality_badge.setTextFormat(Qt.PlainText)
        b_font = QFont("DejaVu Sans Mono", 9, QFont.Bold)
        self.quality_badge.setFont(b_font)
        self.quality_badge.setAlignment(Qt.AlignCenter)
        self.quality_badge.setFixedHeight(22)
        layout.addWidget(self.quality_badge)

        # Divider
        self.divider = QFrame()
        self.divider.setFrameShape(QFrame.HLine)
        layout.addWidget(self.divider)

        # Metrics Details Grid (2 columns x 2 rows)
        grid = QGridLayout()
        grid.setSpacing(6)
        grid.setContentsMargins(0, 4, 0, 4)

        self.lbl_rtt_t = QLabel("Gecikme (RTT):")
        self.lbl_rtt_v = QLabel("-- ms")
        self.lbl_rtt_v.setTextFormat(Qt.PlainText)

        self.lbl_jit_t = QLabel("Jitter:")
        self.lbl_jit_v = QLabel("-- ms")
        self.lbl_jit_v.setTextFormat(Qt.PlainText)

        self.lbl_loss_t = QLabel("Paket Kaybı:")
        self.lbl_loss_v = QLabel("-- %")
        self.lbl_loss_v.setTextFormat(Qt.PlainText)

        self.lbl_http_t = QLabel("Erişim:")
        self.lbl_http_v = QLabel("--")
        self.lbl_http_v.setTextFormat(Qt.PlainText)

        self._title_labels = [self.lbl_rtt_t, self.lbl_jit_t, self.lbl_loss_t, self.lbl_http_t]
        self._val_labels = [self.lbl_rtt_v, self.lbl_jit_v, self.lbl_loss_v, self.lbl_http_v]

        grid.addWidget(self.lbl_rtt_t, 0, 0)
        grid.addWidget(self.lbl_rtt_v, 0, 1)
        grid.addWidget(self.lbl_jit_t, 0, 2)
        grid.addWidget(self.lbl_jit_v, 0, 3)

        grid.addWidget(self.lbl_loss_t, 1, 0)
        grid.addWidget(self.lbl_loss_v, 1, 1)
        grid.addWidget(self.lbl_http_t, 1, 2)
        grid.addWidget(self.lbl_http_v, 1, 3)

        layout.addLayout(grid)
        layout.addStretch()

    def _apply_common_theme(self):
        colors = ThemeManager.get_colors()
        self.title_label.setStyleSheet(
            f"background: transparent; border: none; color: {self.accent_color}; font-weight: 800;"
        )
        self.sub_label.setStyleSheet(
            f"background: transparent; border: none; color: {colors['text_secondary']};"
        )
        self.divider.setStyleSheet(f"background-color: {colors['card_border']}; max-height: 1px;")
        for tl in self._title_labels:
            tl.setStyleSheet(f"background: transparent; border: none; color: {colors['text_muted']}; font-size: 11px;")
        for vl in self._val_labels:
            vl.setStyleSheet(
                f"background: transparent; border: none; color: {colors['text_primary']}; font-family: monospace; font-weight: bold; font-size: 11px;"
            )
        self.setStyleSheet(f"""
            QFrame#SpeedColumnCard {{
                background-color: {colors['card_bg']};
                border: 1.5px solid {self.accent_color};
                border-radius: 12px;
            }}
            #SpeedColumnCard QLabel {{
                background: transparent;
                border: none;
            }}
        """)

    def update_theme(self):
        if self._last_state == "running":
            self.set_running()
        elif self._last_state == "result" and self._last_res is not None:
            self.update_result(self._last_res)
        else:
            self.reset_card()

    def reset_card(self):
        self._last_state = "reset"
        self._last_res = None
        colors = ThemeManager.get_colors()
        self._apply_common_theme()
        self.sub_label.setText(self.subtitle_text)
        self.speed_val_label.setText("-- Mbps")
        self.speed_val_label.setStyleSheet(
            f"background: transparent; border: none; color: {colors['text_muted']}; font-weight: 900; font-size: 22px;"
        )
        self.quality_badge.setText("BEKLİYOR")
        self.quality_badge.setStyleSheet(f"""
            background-color: transparent;
            color: {colors['text_muted']};
            border: 1px solid {colors['card_border']};
            border-radius: 4px;
            padding: 2px 6px;
        """)
        self.lbl_rtt_v.setText("-- ms")
        self.lbl_jit_v.setText("-- ms")
        self.lbl_loss_v.setText("-- %")
        self.lbl_http_v.setText("--")

    def set_running(self):
        self._last_state = "running"
        is_dark = ThemeManager.get_current_theme() == config.THEME_DARK
        self._apply_common_theme()
        self.speed_val_label.setText("ÖLÇÜLÜYOR...")
        self.speed_val_label.setStyleSheet(
            f"background: transparent; border: none; color: {self.accent_color}; font-weight: 800; font-size: 18px;"
        )
        self.quality_badge.setText("TEST KOŞULUYOR")
        self.quality_badge.setStyleSheet(f"""
            background-color: {'#083344' if is_dark else '#e0f2fe'};
            color: {self.accent_color};
            border: 1px solid {self.accent_color};
            border-radius: 4px;
            padding: 2px 6px;
        """)

    @staticmethod
    def _sanitize_target_display(raw_target: str, fallback: str) -> str:
        if not raw_target:
            return fallback
        cleaned = raw_target.replace("https://", "").replace("http://", "").split("/")[0]
        return (cleaned or raw_target)[:32]

    @staticmethod
    def _fmt_ms(val: float) -> str:
        if 0.0 < val < 1.0:
            return f"{val:.2f} ms"
        if val >= 1.0:
            return f"{val:.1f} ms"
        return "0.00 ms"

    def update_result(self, res: SpeedTargetResult):
        self._last_state = "result"
        self._last_res = res
        is_dark = ThemeManager.get_current_theme() == config.THEME_DARK
        colors = ThemeManager.get_colors()
        self._apply_common_theme()

        raw_target = (
            (res.host or res.target_url)
            if (self.is_internal and res.download_mbps > 0)
            else (res.target_url or res.host)
        )
        target_disp = self._sanitize_target_display(raw_target, self.subtitle_text)
        is_http_ok = res.http_status in (200, 204, 301, 302)
        is_icmp_ok = res.latency_ms > 0.0 or res.packet_loss_pct < 100.0
        is_reachable = is_http_ok or is_icmp_ok

        desc_low = (res.status_desc or "").lower()
        is_honest_unmeasured = res.download_mbps <= 0.0 and (
            self.is_internal
            or any(k in desc_low for k in ("iperf", "ölçülemedi", "hedefi yok", "sunucu yok", "erişilebilir"))
            or is_reachable
        )

        # Populate reachability & RTT/Jitter cells with sub-millisecond precision
        self.lbl_rtt_v.setText(self._fmt_ms(res.latency_ms) if res.latency_ms > 0 else "Ölçülemedi")
        self.lbl_jit_v.setText(self._fmt_ms(res.jitter_ms) if (res.latency_ms > 0 or res.jitter_ms > 0) else "--")
        self.lbl_loss_v.setText(f"%{res.packet_loss_pct:.0f}" if is_icmp_ok else "%100")

        if is_http_ok:
            reach_txt = f"HTTP {res.http_status} Açık"
            reach_col = colors["status_success"]
        elif is_icmp_ok:
            reach_txt = "ICMP Açık"
            reach_col = colors["status_success"]
        elif res.http_status > 0:
            reach_txt = f"HTTP {res.http_status}"
            reach_col = colors["status_warning"]
        else:
            reach_txt = "Yanıt Yok"
            reach_col = colors["text_muted"] if is_honest_unmeasured else colors["status_error"]

        self.lbl_http_v.setText(reach_txt)
        self.lbl_http_v.setStyleSheet(
            f"background: transparent; border: none; color: {reach_col}; font-family: monospace; font-weight: bold; font-size: 11px;"
        )

        if res.download_mbps > 0:
            self.sub_label.setText(f"Hedef: {target_disp}")
            self.speed_val_label.setText(f"{res.download_mbps:.1f} Mbps")
            self.speed_val_label.setStyleSheet(
                f"background: transparent; border: none; color: {self.accent_color}; font-weight: 900; font-size: 22px;"
            )
            if res.download_mbps >= 30.0:
                badge_bg = "#022c22" if is_dark else "#dcfce7"
                badge_fg = colors["status_success"]
            else:
                badge_bg = "#451a03" if is_dark else "#fef3c7"
                badge_fg = colors["status_warning"]
            badge_txt = (res.status_desc or "Ölçüldü")[:36]
        elif is_honest_unmeasured:
            # Honest telemetry when no iPerf3 server exists on LAN (info badge, not red failure!)
            rtt_note = self._fmt_ms(res.latency_ms) if res.latency_ms > 0 else reach_txt
            self.sub_label.setText(f"Hedef: {target_disp} ({rtt_note})"[:44])
            self.speed_val_label.setText("0.0 Mbps • Ölçülemedi")
            self.speed_val_label.setStyleSheet(
                f"background: transparent; border: none; color: {colors['accent_cyan']}; font-weight: 800; font-size: 15px;"
            )
            badge_bg = "#083344" if is_dark else "#e0f2fe"
            badge_fg = colors["accent_cyan"]
            if any(k in desc_low for k in ("iperf", "ölçülemedi")):
                badge_txt = f"ℹ {res.status_desc}"[:38]
            else:
                badge_txt = "ℹ iPerf3 Hedefi Yok / Ölçülemedi"
        else:
            self.sub_label.setText(f"Hedef: {target_disp}")
            self.speed_val_label.setText("0.0 Mbps")
            self.speed_val_label.setStyleSheet(
                f"background: transparent; border: none; color: {colors['status_error']}; font-weight: 900; font-size: 22px;"
            )
            badge_bg = "#450a0a" if is_dark else "#fee2e2"
            badge_fg = colors["status_error"]
            badge_txt = (res.status_desc or "Erişim Yok")[:36]

        self.quality_badge.setText(badge_txt)
        self.quality_badge.setStyleSheet(f"""
            background-color: {badge_bg};
            color: {badge_fg};
            border: 1px solid {badge_fg};
            border-radius: 4px;
            padding: 2px 8px;
        """)


class SpeedTestView(QWidget):
    """Speed Test main view with dual-stream visual split layout."""

    back_requested = Signal()

    def __init__(self, parent: QWidget = None):
        super().__init__(parent)
        self.engine: Optional[SpeedTestEngine] = None
        self._summary_state = "idle"  # "idle", "running", "done", "error"
        self._init_ui()
        self.update_theme()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 8, 12, 8)
        main_layout.setSpacing(8)

        # 1. Header Toolbar
        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(10)

        self.back_btn = QPushButton("← Geri")
        self.back_btn.setFixedSize(70, 30)
        self.back_btn.setCursor(Qt.PointingHandCursor)
        self.back_btn.clicked.connect(self.back_requested.emit)

        self.title_lbl = QLabel("Ağ Hız Testi (İç Ağ LAN & Dış Ağ WAN)")
        title_font = QFont("DejaVu Sans", 11, QFont.Bold)
        self.title_lbl.setFont(title_font)

        self.summary_badge = QLabel("HAZIR")
        self.summary_badge.setTextFormat(Qt.PlainText)
        badge_font = QFont("DejaVu Sans Mono", 9, QFont.Bold)
        self.summary_badge.setFont(badge_font)

        self.start_btn = QPushButton("▶ Testi Başlat")
        self.start_btn.setProperty("class", "PrimaryBtn")
        self.start_btn.setFixedHeight(30)
        self.start_btn.setCursor(Qt.PointingHandCursor)
        self.start_btn.clicked.connect(self.start_speed_test)

        header.addWidget(self.back_btn)
        header.addWidget(self.title_lbl)
        header.addStretch()
        header.addWidget(self.summary_badge)
        header.addWidget(self.start_btn)

        # 2. Progress Bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedHeight(4)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setValue(0)

        # 3. Dual Split Cards Layout (Side by side comparison)
        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(12)

        self.internal_card = SpeedColumnCard(
            title="İÇ AĞ (KAMPÜS / LAN)",
            subtitle="Hedef: Yerel Ağ Omurgası / iPerf3",
            accent_color="#10b981",
            is_internal=True,
        )

        self.external_card = SpeedColumnCard(
            title="DIŞ AĞ (İNTERNET / CDN)",
            subtitle="Hedef: Küresel CDN (Cloudflare / HTTP)",
            accent_color="#06b6d4",
            is_internal=False,
        )

        cards_layout.addWidget(self.internal_card)
        cards_layout.addWidget(self.external_card)

        # 4. Bottom Footer Info Bar
        from PySide6.QtWidgets import QSizePolicy
        self.internal_card.sub_label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.external_card.sub_label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)

        self.footer = QFrame()
        self.footer.setFixedHeight(34)
        f_layout = QHBoxLayout(self.footer)
        f_layout.setContentsMargins(12, 0, 12, 0)

        self.footer_label = QLabel(
            "İç ağ: Yalnızca aktif iPerf3 (TCP/5201) varsa kapasiteyi; yoksa gecikme ve erişimi raporlar."
        )
        self.footer_label.setTextFormat(Qt.PlainText)
        self.footer_label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        f_font = QFont("DejaVu Sans Mono", 8)
        self.footer_label.setFont(f_font)

        f_layout.addWidget(self.footer_label, 1)

        main_layout.addLayout(header)
        main_layout.addWidget(self.progress_bar)
        main_layout.addLayout(cards_layout)
        main_layout.addWidget(self.footer)

    def update_theme(self):
        is_dark = ThemeManager.get_current_theme() == config.THEME_DARK
        colors = ThemeManager.get_colors()
        self.internal_card.accent_color = colors["status_success"]
        self.external_card.accent_color = colors["accent_cyan"]
        self.title_lbl.setStyleSheet(f"background: transparent; color: {colors['status_success']}; font-weight: 800;")
        self.progress_bar.setStyleSheet(f"""
            QProgressBar {{
                background-color: {colors['card_bg']};
                border: 1px solid {colors['card_border']};
                border-radius: 2px;
            }}
            QProgressBar::chunk {{
                background-color: {colors['status_success']};
                border-radius: 2px;
            }}
        """)
        self.footer.setStyleSheet(f"""
            QFrame {{
                background-color: {colors['card_bg']};
                border: 1px solid {colors['card_border']};
                border-radius: 8px;
            }}
        """)
        self.footer_label.setStyleSheet(f"background: transparent; color: {colors['text_secondary']};")

        if self._summary_state == "running":
            s_bg = "#022c22" if is_dark else "#dcfce7"
            s_fg = colors["status_success"]
        elif self._summary_state == "done":
            s_bg = "#022c22" if is_dark else "#dcfce7"
            s_fg = colors["status_success"]
        elif self._summary_state == "error":
            s_bg = "#450a0a" if is_dark else "#fee2e2"
            s_fg = colors["status_error"]
        else:
            s_bg = "transparent"
            s_fg = colors["text_secondary"]

        border_col = s_fg if self._summary_state != "idle" else colors["card_border"]
        self.summary_badge.setStyleSheet(f"""
            background-color: {s_bg};
            color: {s_fg};
            border: 1px solid {border_col};
            border-radius: 4px;
            padding: 3px 10px;
        """)
        self.internal_card.update_theme()
        self.external_card.update_theme()

    def start_speed_test(self):
        """Execute non-blocking background speed measurement."""
        self.start_btn.setEnabled(False)
        self._summary_state = "running"
        self.summary_badge.setText("TEST EDİLİYOR...")
        self.progress_bar.setValue(10)
        self.internal_card.set_running()
        self.external_card.set_running()
        self.update_theme()

        self.engine = SpeedTestEngine(simulate=False)

        def worker_task():
            def on_prog(msg: str, pct: int):
                self._active_worker.signals.progress.emit(pct)
            return self.engine.run_test(on_progress=on_prog)

        self._active_worker = BaseWorker(worker_task)
        self._active_worker.signals.progress.connect(self.progress_bar.setValue, Qt.QueuedConnection)
        self._active_worker.signals.result.connect(self._on_test_finished, Qt.QueuedConnection)
        self._active_worker.signals.error.connect(self._on_test_error, Qt.QueuedConnection)
        QThreadPool.globalInstance().start(self._active_worker)

    def _on_test_finished(self, report: DualSpeedTestReport):
        self.progress_bar.setValue(100)
        self.start_btn.setEnabled(True)
        self._summary_state = "done"
        self.summary_badge.setText("TAMAMLANDI")

        self.internal_card.update_result(report.internal)
        self.external_card.update_result(report.external)

        if report.internal.download_mbps <= 0.0:
            rtt_part = f"RTT: {report.internal.latency_ms:.1f} ms" if report.internal.latency_ms > 0 else "ICMP yanıtı yok"
            self.footer_label.setText(
                f"ℹ İç ağda iPerf3 hedefi yok; yapay tahmin yerine gerçek erişim ({rtt_part}) raporlandı."
            )
        else:
            self.footer_label.setText(
                f"✓ İç ağ ({report.internal.download_mbps:.1f} Mbps) ve dış ağ ({report.external.download_mbps:.1f} Mbps) ölçümü tamamlandı."
            )
        self.update_theme()

    def _on_test_error(self, err_tuple):
        self.start_btn.setEnabled(True)
        self._summary_state = "error"
        self.summary_badge.setText("HATA")
        self.update_theme()
