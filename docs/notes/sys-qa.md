# Uzman Not Defteri: `sys-qa` (Anlık Fotoğraf)

**Sahiplik Sınırı:** `install.sh`, `pyproject.toml`, `requirements.txt`, `.gitignore`, `cirak/__init__.py`, `cirak/app.py`, `cirak/config.py`, `tests/*`

## 1. Mevcut Mimari Durum (`v0.4.1` — Saha Kapanışı Tamamlandı)

- **Uygulama Giriş, Sürüm ve Konfigürasyon:**
  - `cirak/__init__.py` & `pyproject.toml`: Paket sürümü **`0.4.1`** olarak eşitlendi ve doğrulandı.
  - `cirak/app.py` (148 satır): CLI argüman ayrıştırıcı (`--diag` başlıksız terminal L1–L7 teşhisi, `--simulate`, `--fullscreen`, `--no-boot`, `--theme`), `lldpd`/L2 arka plan dinleyici başlatma ve `QApplication` yaşam döngüsü.
  - `cirak/config.py`: Sabit ekran ölçüleri (`800×480`, `40/398/42 px`), arayüz adları (`eth0`, `wlan0`), **RFC 5737** (`192.0.2.0/24`, `198.51.100.0/24`) ve **RFC 2606** (`example.edu`, `example.org`, `ntp.example.org`) sentetik varsayılanları, `COLORS` (`dark`/`light`) paletleri ve saha parametrelerini `~/.config/cirak/settings.json` üzerinden tip doğrulamalı okuyan `load_user_settings()` yardımcısı.
- **Raspberry Pi Cihaz Kurulumu ve En Az Yetki (`install.sh`):**
  - APT paket kümesi yalnızca kodda kullanılan teşhis araçlarına (`ethtool`, `lldpd`, `arp-scan`, `iperf3`, `iproute2`, `iputils-ping`, `iputils-arping`, `wireless-tools`, `iw`, `libcap2-bin`, Qt6 LinuxFB/DRM) daraltıldı; `nmap`, `tcpdump`, `tshark`, `fping`, `bridge-utils`, `vlan` ve `wireshark` grup ataması çıkarıldı.
  - `lldpd` servisi yalnızca pasif dinleme (`DAEMON_ARGS="-c -e -r"`) modunda çalışır.
  - **En Az Yetki (`setcap`):** `python3 -m venv --copies` ve sembolik bağ koruması ile `/usr/bin/python3` ikilisine dokunulması kesin engellendi; `cap_net_raw,cap_net_admin+eip` yalnızca `root:<kullanıcı_grubu>` sahipliğindeki `0750` izinli `.venv/bin/python3` kopyasına verilir; `cirak.service` içine `AmbientCapabilities=CAP_NET_RAW CAP_NET_ADMIN` eklendi.
  - **Sudoers Sertleştirme (`/etc/sudoers.d/cirak-power`):** `(root) NOPASSWD: NOEXEC:` ile kabuk kaçışı kapatıldı; dar kapsamlı alt komutlarla (`!CIRAK_DENY` engelli) sınırlandırılıp `visudo -cf` doğrulamasına bağlandı.
- **Git Sızıntı Koruması (`.gitignore`):**
  - `*.pcap`, `*.pcapng`, `*settings*.json`, `*.pem`, `*.key`, `*.p8`, `local_*` kuralları aktif.
- **Otomatik Test Süiti (`tests/` — 13 dosya, `46/46 PASSED`):**
  - Tüm testler RFC 5737, RFC 2606 ve RFC 7042 (`00:00:5e:00:53:xx`) sentetik verileriyle arındırıldı (`0` OPSEC ifşası).
  - `v0.4.1` ham L2 `AF_PACKET` DHCP, sıfır-tahmin ve GUI cilası tam kapsama alındı:
    - `test_dhcp.py`: Ham L2 `AF_PACKET` (`DHCPDISCOVER` & `DHCPINFORM`) çerçeve üretimi, RFC 1071 IPv4 başlık sağlama toplamı (`checksum == 0`), etiketsiz + 802.1Q VLAN etiketli (`0x8100`) L2 çerçeve ayrıştırma, `PACKET_OUTGOING` eleme, `DHCPDISCOVER` -> `DHCPINFORM` `DHCPACK` yedekleme akışı, `BOOTREQUEST`/`DHCPNAK`/röle (`giaddr`) MAC dürüstlüğü ve çoklu teklif (`has_rogue`/`offers`) yetkisiz DHCP tespiti.
    - `test_speed_test.py` & `test_physical_link.py`: Sıfır-tahmin `0.0 Mbps` (`"Ölçülemedi (iPerf3 Hedefi Yok)"`), `IPerfRunner` `success: False` ve `speed == 0` -> `WARNING`.
    - `test_wifi_scanner.py`, `test_settings.py`, `test_gui_smoke.py`, `test_opsec_and_config.py`: `nmcli` `passwd-file` parola gizliliği, `0600` izin, `800×480` çift tema duman testleri ve `0.4.1` sürüm eşitliği bekçisi.

## 2. Açık Maddeler (Dalga 2 Bekleyen)

1. Dalga 2 K.A.L.F.A. istemcisi (`TelemetryEnvelope` sakla-ve-ilet kuyruğu) eklendiğinde şema doğrulama ve çevrimdışı kuyruk birim testleri eklenecek.
