# Uzman Not Defteri: `sec-audit` (Anlık Fotoğraf)

**Sahiplik Sınırı:** `docs/SECURITY_POLICY.md` *(ve tüm depoda salt-okunur OPSEC / güvenlik çapraz denetimi)*

## 1. Politika ve Doğrulanan Katmanlar (`v0.4.0` -> `v0.4.1` Dalga 1)

- **Politika Standardı:** `docs/SECURITY_POLICY.md` oluşturuldu; Sıfır İfşa (OPSEC), zorunlu **RFC 5737 / 2606 / 7042** sentetik veri uzayı, 802.1X EAP / SNMP kimlik güvenliği, izole `.venv` `setcap` + `NOEXEC` `sudoers` sınırları ve kampüs ağına zarar vermeme (`lldpd -r`, yalnızca `ethtool -p`, flood/link-flap yasağı) kuralları yürürlüğe alındı.
- **Doğrulanan ve Temizlenen Katmanlar (Dalga 1 Onaylı):**
  - `net-backend` (`cirak/backend/*`, `cirak/core/*`): Kurumsal IP/alan adı/cihaz izleri tamamen temizlendi. Tahmini hız/paket-treni hesaplamaları (`speed_test.py`, `iperf_runner.py`), sahte link/VLAN varsayımları ve yanıtsız DHCP'de sahte temiz sonucu (`dhcp.py`: `dhcp_responded`, `is_rogue: Optional[bool]`, `offers[]`, L2/ARP sunucu MAC) kaldırıldı. `port_blinker.py` içinden `ethtool -r` çıkarılarak yalnızca `ethtool -p` bırakıldı; `wifi_scanner.py` içinde `/dev/shm` `0600` parola dosyası sıfırlama (`_shred_and_unlink`), `password-flags=2`, `autoconnect=no` ve `wpa_cli` `stdin` koruması doğrulandı.
  - `sys-qa` (`cirak/config.py`, `install.sh`, `.gitignore`, `tests/*`): RFC 5737/2606/7042 uyumu (`test_opsec_and_config.py`), `--copies` `.venv/bin/python3` (`0750`, `root:<grup>`) `setcap`, `visudo -cf` doğrulamalı `NOEXEC` + `!CIRAK_DENY` dar `sudoers` ve `.gitignore` (`*.pcap*`, `*settings*.json`, `*.pem`, `*.key`, `*.p8`, `local_*`) doğrulandı.
  - `kalfa-dss` (`docs/API_CONTRACT.md`): TLS 1.3, `0600` `Bearer` jetonu, gizli alanlara `400 Bad Request` reddi ve HMAC-SHA256 `export_redacted` OPSEC kuralları doğrulandı.

## 2. Dalga 1 Kapanışı İçin Bekleyen Açık Bulgular

1. **BLOKLAYICI-GUI-01 (`touch-gui` — Arayüz OPSEC İfşaları):**
   - `cirak/gui/dialogs/snmp_switch_dialog.py:59` ve `cirak/gui/views/rogue_dhcp_view.py:61,118-120`: Sabit kodlanmış kurumsal genel IP ve gerçek ağ geçidi MAC adresleri temizlenmeli.
   - `cirak/gui/views/settings_view.py:6,196,198,202,792`: Kurumsal SNMP topluluk ön ayarları, kurumsal e-posta uzantıları ve kurumsal NTP ön ayarları kaldırılmalı.
   - `cirak/gui/dialogs/wifi_connect_dialog.py:2-8,115,162,205,215,245,264,279,382`, `cirak/gui/views/speed_test_view.py:4,292-293`, `cirak/gui/views/main_menu.py:68` ve `cirak/gui/views/discovery_view.py:654`: Kuruma özgü kısaltma, iç sistem adı, hızlı SSID butonları, kurumsal alan adı referansları ve `192.168.1.` varsayılanı RFC 5737/2606 uyumlu jenerik değerlerle değiştirilmeli.
2. **BLOKLAYICI-GUI-02 (`touch-gui` — `Qt.PlainText`, Dürüst Durum ve Dosya Güvenliği):**
   - Ağdan gelen metinleri gösteren `QLabel` bileşenlerinde (`discovery_view.py`, `rogue_dhcp_view.py`, `snmp_switch_dialog.py`, `autotest_view.py`, `bottom_bar.py`, `wifi_view.py`) `Qt.PlainText` zorlanmalı.
   - `rogue_dhcp_view.py:431-457` `dhcp_responded=False` / `is_rogue=None` durumunda `"✓ AĞ TEMİZ"` göstermemeli ve `rogue_dhcp_view.py:517` SNMP `community` dizgisini ekrana açık yazmamalı; `speed_test_view.py:313` üzerindeki `"paket-treni"` ifadesi kaldırılmalı; `wifi_connect_dialog.py:223,416` `domain_suffix_match` alanını iletmeli; `autotest_view.py:470` `/tmp` rapor yolu kullanıcı dizinine (`0700`/`0600`) taşınmalı.
3. **BLOKLAYICI-DOC-01 (`thesis-doc` — Dokümantasyon OPSEC ve Kapsam Ayrımı):**
   - `docs/cirak_ui_prototype.html:236-592` ve `docs/cirak_gui_tasarim_rehberi.md:56-57` içindeki anahtar modeli, kat/kabin adlandırması, `10.20.x.x` ve `.edu.tr` örnekleri RFC 5737/2606/7042 sentetik değerleriyle değiştirilmeli; `README.md:28,33,60,66` `v0.4.x` / K.A.L.F.A. ayrımı ve `ethtool -p` davranışıyla uyumlu güncellenmeli.
4. **DÜŞÜK-İYİLEŞTİRME (`net-backend` & `kalfa-dss` — Dalga 2 Öncesi İnce Ayar):**
   - `cirak/backend/wifi_scanner.py:750`: `_connect_via_wpa_cli` yedek yolunda `domain_suffix_match` verildiğinde `ca_cert` sistem kök sertifika yolu da eklenmeli.
   - `docs/API_CONTRACT.md:44,108,142,153,188,280`: Dokümantasyon MAC örnekleri resmi RFC 7042 tekil yayın bloğu (`00:00:5e:00:53:xx`) ile hizalanmalı.
