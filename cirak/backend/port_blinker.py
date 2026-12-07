"""
Switch Port LED Flasher / Blinker tool with adjustable cadence.
Prevents Cisco IOS 'errdisable detect cause link-flap' port shutdowns
by avoiding link renegotiation and using non-disruptive PHY LED identification
plus RPi 4 (bcmgenet) compatible rhythmic ACT LED activity pulses.
"""

import socket
import subprocess
import threading
import time
from typing import Optional, Callable
from cirak.backend.network_detector import NetworkDetector


class PortBlinker:
    """Controls physical switch port LED blinking with configurable safe cadence (zero link-flap)."""

    def __init__(self, interface: str = "eth0", simulate: bool = False):
        self.interface = interface
        self.simulate = simulate
        self.interval_sec: float = 3.0  # Safe default cadence (no link-flap)
        self._is_blinking = False
        self._thread: Optional[threading.Thread] = None
        self._tick_callback: Optional[Callable[[bool], None]] = None

    def set_interval(self, seconds: float):
        """Set blink period in seconds (clamped between 1.0s and 6.0s)."""
        self.interval_sec = max(1.0, min(6.0, float(seconds)))

    def start_blink(
        self,
        duration_sec: int = 30,
        interval_sec: Optional[float] = None,
        on_tick: Optional[Callable[[bool], None]] = None
    ) -> bool:
        """Start blinking for the specified duration and cadence."""
        if interval_sec is not None:
            self.set_interval(interval_sec)

        if self._is_blinking:
            return True

        self._is_blinking = True
        self._tick_callback = on_tick

        self._thread = threading.Thread(
            target=self._blink_worker,
            args=(duration_sec,),
            daemon=True
        )
        self._thread.start()
        return True

    def stop_blink(self):
        """Stop blinking immediately."""
        self._is_blinking = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1.5)

    @property
    def is_blinking(self) -> bool:
        return self._is_blinking

    def _emit_activity_pulse(self, target_ip: str, window_sec: float):
        """
        Emit a harmless, low-rate packet burst during the ON window so switch ACT LEDs
        flash visibly on platforms whose NIC driver (e.g., RPi 4 bcmgenet) does not implement ethtool -p.
        """
        sock = None
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            try:
                sock.setsockopt(socket.SOL_SOCKET, 25, self.interface.encode())
            except Exception:
                pass
            payload = b"CIRAK-LED-PULSE" * 4  # 60 bytes
            end_t = time.time() + min(window_sec, 0.8)
            sent = 0
            while self._is_blinking and time.time() < end_t and sent < 10:
                sock.sendto(payload, (target_ip, 9))
                sent += 1
                time.sleep(0.035)
        except Exception:
            pass
        finally:
            if sock:
                try:
                    sock.close()
                except Exception:
                    pass

    def _blink_worker(self, duration_sec: int):
        """Worker thread executing non-disruptive PHY LED + ACT LED rhythmic pulses."""
        safe_duration = max(1, int(duration_sec))
        start = time.time()

        gw_info = None if self.simulate else NetworkDetector.get_default_gateway()
        pulse_target = (gw_info or {}).get("gateway") or "255.255.255.255"

        # Non-disruptive hardware PHY LED identify via ethtool -p (on NICs that support it)
        proc = None
        if not self.simulate:
            try:
                proc = subprocess.Popen(
                    ["ethtool", "-p", self.interface, str(safe_duration)],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    shell=False,
                )
            except Exception:
                proc = None

        led_state = False
        while self._is_blinking and (time.time() - start) < safe_duration:
            led_state = not led_state
            if self._tick_callback:
                try:
                    self._tick_callback(led_state)
                except Exception:
                    pass

            step_sleep = max(0.25, self.interval_sec / 2.0)
            phase_start = time.time()

            # ON window: emit harmless low-rate ACT LED pulse; OFF window: complete silence
            if not self.simulate and led_state:
                self._emit_activity_pulse(pulse_target, step_sleep * 0.65)

            while self._is_blinking and (time.time() - phase_start) < step_sleep:
                time.sleep(0.1)

        if proc and proc.poll() is None:
            try:
                proc.terminate()
            except Exception:
                pass

        self._is_blinking = False
        if self._tick_callback:
            try:
                self._tick_callback(False)
            except Exception:
                pass
