# Uzman Not Defteri: `sys-qa` (Anlık Fotoğraf)

**Sahiplik Sınırı:** `install.sh`, `pyproject.toml`, `requirements.txt`, `.gitignore`, `cirak/__init__.py`, `cirak/app.py`, `cirak/config.py`, `tests/*`

## 1. Mevcut Mimari Durum (`v0.4.0` — Dalga 1 Tamamlandı)

- **Uygulama Giriş ve Konfigürasyon:**
  - `cirak/__init__.py` & `pyproject.toml`: Paket sürümü `0.4.0` olarak eşitlendi.
  - `cirak/app.py` (148 satır): CLI argüman ayrıştırıcı (`--diag` başlıksız terminal L1–L7 teşhisi, `--simulate`, `--fullscreen`, `--no-boot`, `--theme`), `lldpd`/L2 arka plan dinleyici başlatma ve `QApplication` yaşam döngüsü.
  - `cirak/config.py`: Sabit ekran ölçüleri (`800×480`, `40/398/42 px`), arayüz adları (`eth0`, `wlan0`), **RFC 5737** (`192.0.2.0/24`, `198.51.100.0/24`) ve **RFC 2606** (`example.edu`, `example.org`, `ntp.example.org`) sentetik varsayılanları, `COLORS` (`dark`/`light`) paletleri ve saha parametrelerini `~/.config/cirak/settings.json` üzerinden tip doğrulamalı okuyan `load_user_settings()` yardımcısı.
- **Raspberry Pi Cihaz Kurulumu ve En Az Yetki (`install.sh`):**
  - APT paket kümesi yalnızca kodda kullanılan teşhis araçlarına (`ethtool`, `lldpd`, `arp-scan`, `iperf3`, `iproute2`, `iputils-ping`, `iputils-arping`, `wireless-tools`, `iw`, `libcap2-bin`, Qt6 LinuxFB/DRM) daraltıldı; saldırı aracı algısı yaratabilecek/kullanılmayan `nmap`, `tcpdump`, `tshark`, `fping`, `bridge-utils`, `vlan` paketleri ve `wireshark` grup ataması çıkarıldı.
  - `lldpd` servisi yalnızca pasif dinleme (`DAEMON_ARGS="-c -e -r"`) modunda çalışır.
  - **En Az Yetki (`setcap`):** `python3 -m venv --copies` ve sembolik bağ koruması ile `/usr/bin/python3` ikilisine dokunulması kesin engellendi; `cap_net_raw,cap_net_admin+eip` yalnızca `root:<kullanıcı_grubu>` sahipliğindeki `0750` izinli `.venv/bin/python3` kopyasına verilir; sistem ikililerine (`ip`, `iw`, `arp-scan`, `ethtool`) global `setcap` kaldırılıp `cirak.service` içine `AmbientCapabilities=CAP_NET_RAW CAP_NET_ADMIN` eklendi.
  - **Sudoers Sertleştirme (`/etc/sudoers.d/cirak-power`):** `(root) NOPASSWD: NOEXEC:` ile kabuk kaçışı kapatıldı; `timedatectl set-ntp true`, `rfkill unblock wifi`, `iw dev wlan0 scan` ve dar kapsamlı arayüz `ip` alt komutlarıyla (`!CIRAK_DENY` ile `ip netns`, `-batch`, `-force` engelli) sınırlandırılıp `visudo -cf` doğrulamasına bağlandı.
- **Git Sızıntı Koruması (`.gitignore`):**
  - `*.pcap`, `*.pcapng`, `*settings*.json`, `*.pem`, `*.key`, `*.p8`, `local_*` kuralları aktif.
- **Otomatik Test Süiti (`tests/` — 13 dosya, `44/44 PASSED`):**
  - Tüm testler RFC 5737, RFC 2606 ve RFC 7042 (`00:00:5e:00:53:xx`) sentetik verileriyle arındırıldı; hiçbir gerçek kurum IP'si, alan adı, e-posta veya spesifik anahtar/IOS dizgisi kalmadı.
  - `net-backend` sıfır-tahmin ve güvenlik sözleşmeleriyle tam uyumlu gerçek birim testleri (`simulate=False`):
    - `test_dhcp.py`: XID doğrulamalı ikili DHCPOFFER ayrıştırma, `server_mac="Bilinmiyor"` dürüstlüğü, çoklu teklifte (`has_rogue`/`offers`) yetkisiz DHCP `WARNING` tespiti ve yanıtsız durumda `WARNING`/`FAILED`.
    - `test_speed_test.py`: `SpeedTestEngine` için `0.0 Mbps` + `"Ölçülemedi (iPerf3 Hedefi Yok)"` ve `IPerfRunner` için `success: False` doğrulaması.
    - `test_physical_link.py`: `speed == 0` durumunda `WARNING` (`"Hız Bilinmiyor"`) ve kopuk arayüzde `FAILED`.
    - `test_wifi_scanner.py`: `iw` tarama ayrıştırma, `nmcli` `passwd-file` ile `argv`/`ps` parola gizliliği, `autoconnect no`, SNMPv2c BER çözümü (`reachable=False` zaman aşımı) ve RFC 5227 çift MAC/ARP çakışması.
    - `test_settings.py`, `test_arp_scanner.py`, `test_dns.py`, `test_external.py`, `test_lldp_cdp.py`, `test_ping.py`, `test_autotest.py`, `test_opsec_and_config.py`: Girdi doğrulama, `0600` izin, parola alanı filtreleme ve RFC 5737/2606 bekçisi.

## 2. Açık Maddeler (Dalga 2 Bekleyen)

1. `touch-gui` Dalga 1 arayüz değişiklikleri (`Qt.PlainText`, `rogue_dhcp_view` dürüst durum gösterimi) birleştiğinde GUI duman testleri genişletilecek.
2. `sec-audit` çapraz denetiminden gelebilecek olası ek sistem sertleştirme bulguları kapatılacak.
