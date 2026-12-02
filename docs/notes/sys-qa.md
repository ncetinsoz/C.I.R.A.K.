# Uzman Not Defteri: `sys-qa` (Anlık Fotoğraf)

**Sahiplik Sınırı:** `install.sh`, `pyproject.toml`, `requirements.txt`, `.gitignore`, `cirak/__init__.py`, `cirak/app.py`, `cirak/config.py`, `tests/*`

## 1. Mevcut Mimari Durum (`v0.4.0`)

- **Uygulama Giriş ve Konfigürasyon:**
  - `cirak/__init__.py`: Paket sürümü `0.4.0`.
  - `cirak/app.py` (148 satır): CLI argüman ayrıştırıcı (`--diag` başlıksız terminal L1–L7 teşhisi, `--simulate`, `--fullscreen`, `--no-boot`, `--theme`), `lldpd`/L2 arka plan dinleyici başlatma ve `QApplication` yaşam döngüsü.
  - `cirak/config.py` (100 satır): Sabit ekran ölçüleri (`800×480`, `40/398/42 px`), arayüz adları (`eth0`, `wlan0`), `~/.config/cirak/settings.json` yolu, onaylı DHCP listesi ve `COLORS` (`dark`/`light`) palet sözlüğü.
- **Raspberry Pi Cihaz Kurulumu (`install.sh` — 284 satır):**
  - Raspberry Pi OS Lite 64-bit (Bookworm) için APT paketleri (`ethtool`, `lldpd`, `arp-scan`, `iperf3`, `fping`, `nmap`, `tcpdump`, `tshark`, `iw`, Qt6 LinuxFB/DRM kütüphaneleri).
  - `lldpd` servisini yalnızca pasif dinleme (`DAEMON_ARGS="-c -e -r"`) modunda yapılandırır (ağa cihaz paketi basmaz).
  - En az yetki (Least Privilege): Python ve ağ ikililerine `cap_net_raw,cap_net_admin+eip` tanımlar; `/etc/sudoers.d/cirak-power` ile yalnızca belirli ikililere şifresiz izin verir.
  - `/usr/local/bin/cirak` başlatıcısı, `getty@tty1` çakışmasını önleyen `cirak.service` (`QT_QPA_PLATFORM=linuxfb`, `evdevtouch`), `cmdline.txt` sessiz açılış ve Plymouth splash ekranını kurar.
- **Paketleme ve Otomatik Test Süiti (`tests/` — 12 dosya):**
  - `pyproject.toml` & `requirements.txt`: `PySide6>=6.6.0`, `scapy>=2.5.0`, `netifaces>=0.11.0`, `pytest>=8.0.0`.
  - Test modülleri: `test_arp_scanner.py`, `test_autotest.py`, `test_dhcp.py`, `test_dns.py`, `test_external.py`, `test_gui_smoke.py`, `test_lldp_cdp.py`, `test_physical_link.py`, `test_ping.py`, `test_settings.py`, `test_speed_test.py`, `test_wifi_scanner.py`.

## 2. Bilinen Aksaklıklar ve Açık Öncelikler

1. **OPSEC Konfigürasyon ve Test Temizliği (Kritik — Dalga 1):**
   - `cirak/config.py:39-52` içindeki gerçek kurum alan adları, NTP sunucusu ve gerçek kampüs DHCP sunucu IP'leri koddan çıkarılmalı; kodda RFC 5737/2606 sentetik varsayılanları bırakılıp saha değerleri `~/.config/cirak/settings.json` üzerinden okunmalı.
   - `tests/test_settings.py`, `tests/test_wifi_scanner.py`, `tests/test_lldp_cdp.py`, `tests/test_arp_scanner.py`, `tests/test_dhcp.py` ve `tests/test_ping.py` içindeki gerçek kurum IP'leri, e-posta kalıpları ve spesifik anahtar/yazılım dizgileri sentetik test verileriyle değiştirilmeli.
2. **Sürüm ve `.gitignore` Senkronizasyonu:**
   - `pyproject.toml:7` içindeki `version = "0.1.0"` değeri `0.4.0` ile eşitlenmeli.
   - `.gitignore` dosyasına saha yakalama ve kimlik sızıntısını önleyecek kurallar (`*.pcap`, `*.pcapng`, `*settings*.json`, `*.pem`, `*.key`, `*.p8`, `local_config*`) eklenmeli.
3. **Sudoers Sertleştirme İncelemesi:** `sec-audit` ile koordineli olarak `install.sh:171-175` içindeki NOPASSWD komut kümesinin en dar kapsamda tutulması değerlendirilecek.
