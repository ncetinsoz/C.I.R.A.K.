"""
AutoTest View: 10-Second Complete L1-L7 Health Report.
Displays 6 test step cards in 3x2 layout with live status and progress updates.
Supports seamless Dark & Light Industrial themes.
"""

import json
import os
from datetime import datetime
from pathlib import Path
import time
from typing import List, Optional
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
    QSizePolicy,
)
from cirak import config
from cirak.backend.autotest import AutoTestRunner
from cirak.core.models import TestResult, TestStatus, AutoTestReport
from cirak.core.worker import BaseWorker
from cirak.gui.theme import ThemeManager


class AutoTestStepCard(QFrame):
    """Card widget for a single test step in AutoTest."""

    def __init__(self, step_num: int, title: str, parent: QWidget = None):
        super().__init__(parent)
        self.setObjectName("AutoTestStepCard")
        self.step_num = step_num
        self.step_title = title
        self._last_state = "reset"  # "reset", "running", "result"
        self._last_result: Optional[TestResult] = None
        self._init_ui()
        self.reset_card()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(4)

        # Header: Step Title and Status Badge
        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(4)

        self.title_label = QLabel(f"{self.step_num}. {self.step_title}")
        self.title_label.setObjectName("AutoTestStepTitle")
        t_font = QFont("DejaVu Sans", 9, QFont.Bold)
        self.title_label.setFont(t_font)

        self.status_badge = QLabel("BEKLİYOR")
        self.status_badge.setObjectName("AutoTestStepBadge")
        self.status_badge.setTextFormat(Qt.PlainText)
        b_font = QFont("DejaVu Sans Mono", 8, QFont.Bold)
        self.status_badge.setFont(b_font)
        self.status_badge.setAlignment(Qt.AlignCenter)
        self.status_badge.setFixedHeight(20)

        header_layout.addWidget(self.title_label)
        header_layout.addStretch()
        header_layout.addWidget(self.status_badge)

        # Detail lines (PlainText enforced + Ignored horizontal policy + wordWrap for zero clipping)
        self.line1 = QLabel("Henüz test edilmedi")
        self.line1.setObjectName("AutoTestStepLine1")
        self.line1.setTextFormat(Qt.PlainText)
        self.line1.setWordWrap(True)
        self.line1.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        l1_font = QFont("DejaVu Sans Mono", 8, QFont.Bold)
        self.line1.setFont(l1_font)

        self.line2 = QLabel("")
        self.line2.setObjectName("AutoTestStepLine2")
        self.line2.setTextFormat(Qt.PlainText)
        self.line2.setWordWrap(True)
        self.line2.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        l2_font = QFont("DejaVu Sans Mono", 8)
        self.line2.setFont(l2_font)

        layout.addLayout(header_layout)
        layout.addWidget(self.line1)
        layout.addWidget(self.line2)
        layout.addStretch()

    @staticmethod
    def _compact_summary_text(text: str) -> str:
        s = (text or "").strip()
        s = (
            s.replace("TenGigabitEthernet", "Te")
            .replace("GigabitEthernet", "Gi")
            .replace("FastEthernet", "Fa")
        )
        if s.startswith("Sorgu: "):
            s = s[len("Sorgu: "):].strip()
        return s

    def update_theme(self):
        """Re-apply current card state with active theme palette."""
        if self._last_state == "running":
            self.set_running()
        elif self._last_state == "result" and self._last_result is not None:
            self.set_result(self._last_result)
        else:
            self.reset_card()

    def reset_card(self):
        self._last_state = "reset"
        self._last_result = None
        colors = ThemeManager.get_colors()
        self.title_label.setStyleSheet(
            f"background: transparent; border: none; color: {colors['text_primary']}; font-weight: 700;"
        )
        self.setStyleSheet(f"""
            QFrame#AutoTestStepCard {{
                background-color: {colors['card_bg']};
                border: 1.5px solid {colors['card_border']};
                border-radius: 10px;
            }}
            #AutoTestStepCard QLabel {{
                border: none;
                background: transparent;
            }}
        """)
        self.status_badge.setText("BEKLİYOR")
        self.status_badge.setStyleSheet(f"""
            QLabel#AutoTestStepBadge {{
                background-color: transparent;
                color: {colors['text_muted']};
                border: 1px solid {colors['card_border']};
                border-radius: 4px;
                padding: 1px 6px;
            }}
        """)
        self.line1.setText("Henüz test edilmedi")
        self.line1.setStyleSheet(f"background: transparent; border: none; color: {colors['text_secondary']};")
        self.line2.setText("")
        self.line2.setStyleSheet(f"background: transparent; border: none; color: {colors['text_muted']};")

    def set_running(self):
        self._last_state = "running"
        is_dark = ThemeManager.get_current_theme() == config.THEME_DARK
        colors = ThemeManager.get_colors()
        accent = colors["accent_cyan"]
        run_bg = "#083344" if is_dark else "#e0f2fe"
        self.title_label.setStyleSheet(
            f"background: transparent; border: none; color: {colors['text_primary']}; font-weight: 700;"
        )
        self.setStyleSheet(f"""
            QFrame#AutoTestStepCard {{
                background-color: {colors['card_bg']};
                border: 1.5px solid {accent};
                border-radius: 10px;
            }}
            #AutoTestStepCard QLabel {{
                border: none;
                background: transparent;
            }}
        """)
        self.status_badge.setText("TEST EDİLİYOR...")
        self.status_badge.setStyleSheet(f"""
            QLabel#AutoTestStepBadge {{
                background-color: {run_bg};
                color: {accent};
                border: 1px solid {accent};
                border-radius: 4px;
                padding: 1px 6px;
            }}
        """)
        self.line1.setText("Paketler gönderiliyor...")
        self.line1.setStyleSheet(f"background: transparent; border: none; color: {accent};")

    def set_result(self, result: TestResult):
        self._last_state = "result"
        self._last_result = result
        is_dark = ThemeManager.get_current_theme() == config.THEME_DARK
        colors = ThemeManager.get_colors()
        self.title_label.setStyleSheet(
            f"background: transparent; border: none; color: {colors['text_primary']}; font-weight: 700;"
        )

        if result.status == TestStatus.PASSED:
            badge_text = "✓ BAŞARILI"
            border_color = colors["status_success"]
            badge_bg = "#022c22" if is_dark else "#dcfce7"
            badge_style = f"""
                QLabel#AutoTestStepBadge {{
                    background-color: {badge_bg};
                    color: {border_color};
                    border: 1px solid {border_color};
                    border-radius: 4px;
                    padding: 1px 6px;
                }}
            """
            line1_color = colors["text_primary"]
            line2_color = border_color
        elif result.status == TestStatus.WARNING:
            badge_text = "! UYARI"
            border_color = colors["status_warning"]
            badge_bg = "#451a03" if is_dark else "#fef3c7"
            badge_style = f"""
                QLabel#AutoTestStepBadge {{
                    background-color: {badge_bg};
                    color: {border_color};
                    border: 1px solid {border_color};
                    border-radius: 4px;
                    padding: 1px 6px;
                }}
            """
            line1_color = colors["text_primary"]
            line2_color = border_color
        elif result.status == TestStatus.FAILED:
            badge_text = "✗ BAŞARISIZ"
            border_color = colors["status_error"]
            badge_bg = "#450a0a" if is_dark else "#fee2e2"
            badge_style = f"""
                QLabel#AutoTestStepBadge {{
                    background-color: {badge_bg};
                    color: {border_color};
                    border: 1px solid {border_color};
                    border-radius: 4px;
                    padding: 1px 6px;
                }}
            """
            line1_color = border_color
            line2_color = colors["text_secondary"]
        else:
            badge_text = "- ATLANDI"
            border_color = colors["card_border"]
            badge_style = f"""
                QLabel#AutoTestStepBadge {{
                    background-color: transparent;
                    color: {colors['text_muted']};
                    border: 1px solid {border_color};
                    border-radius: 4px;
                    padding: 1px 6px;
                }}
            """
            line1_color = colors["text_muted"]
            line2_color = colors["text_secondary"]

        self.setStyleSheet(f"""
            QFrame#AutoTestStepCard {{
                background-color: {colors['card_bg']};
                border: 1.5px solid {border_color};
                border-radius: 10px;
            }}
            #AutoTestStepCard QLabel {{
                border: none;
                background: transparent;
            }}
        """)
        self.status_badge.setText(badge_text)
        self.status_badge.setStyleSheet(badge_style)

        summary_parts = [self._compact_summary_text(p) for p in result.summary.split("|") if p.strip()]
        self.line1.setText(summary_parts[0] if summary_parts else self._compact_summary_text(result.summary))
        self.line1.setStyleSheet(f"background: transparent; color: {line1_color};")

        if len(summary_parts) > 1:
            self.line2.setText(" | ".join(summary_parts[1:]))
            self.line2.setStyleSheet(f"background: transparent; color: {line2_color};")
        else:
            self.line2.setText(f"Süre: {result.duration_ms:.1f} ms" if result.duration_ms > 0 else "")
            self.line2.setStyleSheet(f"background: transparent; color: {line2_color};")


class AutoTestView(QWidget):
    """AutoTest main view container."""

    back_requested = Signal()

    def __init__(self, parent: QWidget = None):
        super().__init__(parent)
        self.runner: Optional[AutoTestRunner] = None
        self.last_report: Optional[AutoTestReport] = None
        self._is_running: bool = False
        self._init_ui()
        self.update_theme()

    def auto_start_if_needed(self):
        """Start AutoTest automatically on first visit if no test has run or is currently running."""
        if not self._is_running and self.last_report is None:
            self.start_autotest()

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

        self.title_lbl = QLabel("Otomatik Test (L1–L7 Doğrulama)")
        title_font = QFont("DejaVu Sans", 11, QFont.Bold)
        self.title_lbl.setFont(title_font)

        self.summary_badge = QLabel("HAZIR")
        self.summary_badge.setTextFormat(Qt.PlainText)
        badge_font = QFont("DejaVu Sans Mono", 9, QFont.Bold)
        self.summary_badge.setFont(badge_font)

        self.retest_btn = QPushButton("Yeniden Test Et")
        self.retest_btn.setProperty("class", "PrimaryBtn")
        self.retest_btn.setFixedHeight(30)
        self.retest_btn.setCursor(Qt.PointingHandCursor)
        self.retest_btn.clicked.connect(self.start_autotest)

        header.addWidget(self.back_btn)
        header.addWidget(self.title_lbl)
        header.addStretch()
        header.addWidget(self.summary_badge)
        header.addWidget(self.retest_btn)

        # 2. Progress Bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedHeight(4)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setValue(0)

        # 3. 3x2 Grid of Test Cards
        cards_grid = QGridLayout()
        cards_grid.setSpacing(10)
        cards_grid.setContentsMargins(0, 0, 0, 0)

        self.card_l1 = AutoTestStepCard(1, "Fiziksel Bağlantı")
        self.card_l2 = AutoTestStepCard(2, "Switch & Port")
        self.card_l3 = AutoTestStepCard(3, "DHCP Sunucusu")
        self.card_l4 = AutoTestStepCard(4, "Ağ Geçidi Erişimi")
        self.card_l5 = AutoTestStepCard(5, "DNS Çözümleme")
        self.card_l6 = AutoTestStepCard(6, "Dış Ağ Erişimi")

        self.cards: List[AutoTestStepCard] = [
            self.card_l1, self.card_l2, self.card_l3,
            self.card_l4, self.card_l5, self.card_l6,
        ]

        cards_grid.addWidget(self.card_l1, 0, 0)
        cards_grid.addWidget(self.card_l2, 0, 1)
        cards_grid.addWidget(self.card_l3, 0, 2)
        cards_grid.addWidget(self.card_l4, 1, 0)
        cards_grid.addWidget(self.card_l5, 1, 1)
        cards_grid.addWidget(self.card_l6, 1, 2)

        # 4. Bottom Footer Bar (Report Summary & Save)
        self.footer = QFrame()
        self.footer.setFixedHeight(36)
        f_layout = QHBoxLayout(self.footer)
        f_layout.setContentsMargins(12, 0, 12, 0)

        self.footer_text = QLabel("Tüm L1–L7 katmanlarını gerçek ağ donanımı üzerinden doğrular.")
        self.footer_text.setTextFormat(Qt.PlainText)
        self.footer_text.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        f_font = QFont("DejaVu Sans Mono", 9)
        self.footer_text.setFont(f_font)

        self.save_btn = QPushButton("📄 Raporu Kaydet (JSON)")
        self.save_btn.setFixedHeight(24)
        self.save_btn.clicked.connect(self._save_report)

        f_layout.addWidget(self.footer_text, 1)
        f_layout.addWidget(self.save_btn)

        main_layout.addLayout(header)
        main_layout.addWidget(self.progress_bar)
        main_layout.addLayout(cards_grid)
        main_layout.addWidget(self.footer)

    def update_theme(self):
        """Update AutoTestView and all 6 step cards for Dark and Light mode."""
        is_dark = ThemeManager.get_current_theme() == config.THEME_DARK
        colors = ThemeManager.get_colors()
        self.title_lbl.setStyleSheet(f"background: transparent; color: {colors['accent_cyan']}; font-weight: 800;")
        self.footer.setStyleSheet(f"""
            QFrame {{
                background-color: {colors['card_bg']};
                border: 1px solid {colors['card_border']};
                border-radius: 8px;
            }}
        """)
        self.footer_text.setStyleSheet(f"background: transparent; color: {colors['text_secondary']};")
        self.save_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {colors['accent_cyan']};
                color: {'#020617' if is_dark else '#ffffff'};
                border: none;
                border-radius: 4px;
                padding: 2px 8px;
                font-size: 11px;
                font-weight: 800;
            }}
        """)
        if self.last_report is not None:
            steps = self.last_report.steps
            has_failed = any(s.status == TestStatus.FAILED for s in steps)
            has_warning = any(s.status == TestStatus.WARNING for s in steps)
            total = len(steps) or self.last_report.total_steps_count
            all_passed = (
                self.last_report.overall_passed
                and not has_failed
                and not has_warning
                and self.last_report.passed_count == total
            )
            if has_failed:
                bg = "#450a0a" if is_dark else "#fee2e2"
                fg = colors["status_error"]
            elif all_passed:
                bg = "#022c22" if is_dark else "#dcfce7"
                fg = colors["status_success"]
            else:
                bg = "#451a03" if is_dark else "#fef3c7"
                fg = colors["status_warning"]
            self.summary_badge.setStyleSheet(f"""
                background-color: {bg};
                color: {fg};
                border: 1px solid {fg};
                border-radius: 4px;
                padding: 3px 10px;
            """)
        else:
            self.summary_badge.setStyleSheet(f"""
                background-color: transparent;
                color: {colors['text_secondary']};
                border: 1px solid {colors['card_border']};
                border-radius: 4px;
                padding: 3px 10px;
            """)
        for c in self.cards:
            c.update_theme()

    def start_autotest(self):
        """Execute real network diagnostic suite on background thread safely via Qt Signals."""
        if self._is_running:
            return
        self._is_running = True
        is_dark = ThemeManager.get_current_theme() == config.THEME_DARK
        colors = ThemeManager.get_colors()
        self.retest_btn.setEnabled(False)
        self.save_btn.setText("📄 Raporu Kaydet (JSON)")
        self.summary_badge.setText("TEST BAŞLATILDI...")
        self.summary_badge.setStyleSheet(f"""
            background-color: {'#083344' if is_dark else '#e0f2fe'};
            color: {colors['accent_cyan']};
            border: 1px solid {colors['accent_cyan']};
            border-radius: 4px;
            padding: 3px 10px;
        """)
        self.progress_bar.setValue(0)

        for c in self.cards:
            c.reset_card()

        def _execute_suite():
            self.runner = AutoTestRunner(
                simulate=False,
                on_step_start=lambda idx, name: self._active_worker.signals.step_started.emit(idx, name),
                on_step_done=lambda idx, res: self._active_worker.signals.step_done.emit(idx, res),
            )
            return self.runner.run_all()

        self._active_worker = BaseWorker(_execute_suite)
        self._active_worker.signals.step_started.connect(self._on_step_started, Qt.QueuedConnection)
        self._active_worker.signals.step_done.connect(self._on_step_completed, Qt.QueuedConnection)
        self._active_worker.signals.result.connect(self._on_autotest_finished, Qt.QueuedConnection)
        self._active_worker.signals.error.connect(self._on_autotest_error, Qt.QueuedConnection)
        QThreadPool.globalInstance().start(self._active_worker)

    def _on_step_started(self, idx: int, name: str):
        if 0 <= idx < len(self.cards):
            self.cards[idx].set_running()
            pct = int((idx / 6.0) * 100)
            self.progress_bar.setValue(pct)

    def _on_step_completed(self, idx: int, result: TestResult):
        if 0 <= idx < len(self.cards):
            self.cards[idx].set_result(result)
            pct = int(((idx + 1) / 6.0) * 100)
            self.progress_bar.setValue(pct)

    def _on_autotest_finished(self, report: AutoTestReport):
        self._is_running = False
        self.last_report = report
        self.retest_btn.setEnabled(True)
        self.progress_bar.setValue(100)

        steps = report.steps
        total = len(steps) or report.total_steps_count
        has_failed = any(s.status == TestStatus.FAILED for s in steps)
        has_warning = any(s.status == TestStatus.WARNING for s in steps)
        all_passed = report.overall_passed and not has_failed and not has_warning and report.passed_count == total

        sec = report.total_duration_ms / 1000.0
        self.footer_text.setText(f"Süre: {sec:.1f} saniye • {report.passed_count}/{total} test başarılı.")

        if has_failed:
            self.summary_badge.setText(f"✗ HATA İLE TAMAMLANDI ({report.passed_count}/{total})")
        elif all_passed:
            self.summary_badge.setText(f"✓ TÜM TESTLER GEÇTİ ({report.passed_count}/{total})")
        else:
            self.summary_badge.setText(f"! UYARI İLE TAMAMLANDI ({report.passed_count}/{total})")
        self.update_theme()

    def _on_autotest_error(self, err_tuple):
        self._is_running = False
        self.retest_btn.setEnabled(True)
        self.summary_badge.setText("HATA OLUŞTU")

    def _save_report(self) -> Optional[Path]:
        if not self.last_report:
            return None
        now = datetime.now()
        report_data = {
            "timestamp": now.isoformat(timespec="seconds"),
            "epoch": time.time(),
            "overall_passed": self.last_report.overall_passed,
            "duration_ms": self.last_report.total_duration_ms,
            "steps": [
                {
                    "name": s.name,
                    "status": s.status.value if hasattr(s.status, "value") else str(s.status),
                    "summary": s.summary,
                    "duration_ms": s.duration_ms,
                    "details": s.details,
                }
                for s in self.last_report.steps
            ],
        }
        reports_dir = Path.home() / ".local" / "share" / "cirak" / "reports"
        try:
            reports_dir.mkdir(parents=True, exist_ok=True)
            os.chmod(reports_dir, 0o700)
            stamp = now.strftime("%Y%m%d_%H%M%S_%f")
            out_file = reports_dir / f"autotest_{stamp}.json"
            payload = json.dumps(report_data, indent=2, ensure_ascii=False).encode("utf-8")
            flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
            if hasattr(os, "O_NOFOLLOW"):
                flags |= os.O_NOFOLLOW
            fd = os.open(str(out_file), flags, 0o600)
            try:
                os.write(fd, payload)
                os.fchmod(fd, 0o600)
            finally:
                os.close(fd)
            self.save_btn.setText("✓ Kaydedildi!")
            self.footer_text.setText(f"Güvenli rapor kaydedildi (0600): {out_file.name}")
            return out_file
        except OSError:
            self.save_btn.setText("✗ Kayıt Hatası")
            self.footer_text.setText("Rapor dizinine yazılamadı (~/.local/share/cirak/reports).")
            return None
