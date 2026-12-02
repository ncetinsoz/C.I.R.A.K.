# Uzman Not Defteri: `net-backend` (Anlık Fotoğraf)

**Sahiplik Sınırı:** `cirak/backend/*`, `cirak/core/*`  
**Bağlı Kontrat:** `docs/API_CONTRACT.md`

## 1. Mevcut Mimari Durum (`v0.4.1` — Dalga 1 Tamamlandı)

- **Çekirdek Katman (`cirak/core/`):**
  - `models.py`: L1–L7 teşhis sonuçları (`TestResult`, `AutoTestReport`), L1 (`PhysicalLinkInfo`), L2 (`LLDPInfo`), L3 (`DHCPInfo`, `PingResult`, `ARPDevice`), L7 (`DNSResult`, `ExternalResult`) ve `WiFiNetwork` veri sınıfları tanımlı; OPSEC temizliği yapıldı.
  - `signals.py`, `worker.py` & `__init__.py`: `QRunnable` tabanlı `BaseWorker` ve Qt `Signal` kanalları aktif; başsız (headless/CLI) ortamlar için `cirak/core/__init__.py` içine `PySide6` koşullu yükleme koruması eklendi.
- **L1–L7 Teşhis ve Keşif Motorları (`cirak/backend/`):**
  - `network_detector.py` & `physical_link.py`: Sıfır tahmin ilkesiyle hız okunamadığında `1000 Mbps` (veya Wi-Fi'da `144/300 Mbps`) uydurma kaldırıldı (`speed == 0` -> `TestStatus.WARNING` / `"Hız Bilinmiyor"`). CDP/LLDP yokken `vlan_id: 1` ataması kaldırılarak `vlan_id: None` ve `"Bilinmiyor / Etiketsiz"` kullanıldı.
  - `lldp_cdp.py`: Arka plan L2 dinleyicisi, pasif `lldpd`, STP-BPDU VLAN çıkarımı, 802.1X EAPOL algılama ve `PACKET_OUTGOING` öz-yansıma filtresi; simülasyon verileri jenerikleştirildi.
  - `dhcp.py`: `run()` içinde `details["is_rogue"] = has_rogue`, `details["offers"]` (tüm tekliflerin sözlük listesi) ve `details["rogue_servers"]` döndürülür. Aktif `DHCPOFFER` alınamadığında arayüzde IP olsa bile yanıltıcı `PASSED` ("Ağ Temiz") üretilmez (`TestStatus.WARNING`, `dhcp_responded: False`, `is_rogue: None`). `_parse_dhcp_offer()` istemcinin `chaddr` değerini `server_mac` olarak yazmaz; `BOOTREQUEST` yansımalarını eler, sunucu MAC adresini L2 Ethernet çerçevesinden (`AF_PACKET`) veya ARP/komşu tablosundan (`/proc/net/arp`, `ip neigh`) çözer, çözülemezse `"Bilinmiyor"` döner.
  - `speed_test.py` & `iperf_runner.py`: Ağ geçidine UDP yükü basan ve `link_speed * 0.941 * rtt_factor` ile hız uyduran `_measure_lan_wire_capacity` tamamen kaldırıldı; `IPerfRunner` hata durumunda sahte `942.5 Mbps` yerine `success: False, throughput_mbps: 0.0` döndürür. İç ağ hız testi yalnızca gerçek `iPerf3` sunucusu (`TCP/5201`) veya yapılandırılmış iç hedeften gerçek veri akışı (`>= 1 MiB`) ölçülebildiğinde Mbps üretir; aksi halde `0.0` ve `"Ölçülemedi (iPerf3 Hedefi Yok)"` dönerken gerçek ICMP gecikme/kayıp ve HTTP durum kodunu dürüstçe raporlar.
  - `port_blinker.py`: Kampüs anahtarlarında `link-flap errdisable` riskine yol açan `ethtool -r` kaldırıldı; yalnızca zararsız `ethtool -p` (PHY LED) kullanılır.
  - `wifi_scanner.py`: 802.1X bağlantısında `connection.autoconnect no`, opsiyonel `domain_suffix_match` (`802-1x.domain-suffix-match` + `802-1x.system-ca-certs yes` / `wpa_cli` `domain_suffix_match`), `password-flags 2` (`not-saved`) ve `ps` çıktısında görünmeyen parola iletimi (`/dev/shm` `0600` geçici `passwd-file` sıfırlama + `wpa_cli` `stdin` ve bağlantı sonrası parola temizliği) uygulandı.
  - `snmp_client.py`, `arp_scanner.py`, `arp_conflict.py`, `ping.py`, `dns_test.py`, `external_test.py`, `settings_manager.py`: Tüm kurumsal IP/alan adı/e-posta ve spesifik anahtar/yazılım parmak izleri **RFC 5737 / RFC 2606 / RFC 7042** sentetik değerlerine dönüştürüldü; `SNMPClient` hata mesajlarından topluluk dizgisi sızıntısı kaldırıldı ve `CirakSettings` parola kaydetmeme koruması pekiştirildi.

## 2. Güvenlik ve Doğrulama Özeti

- Python AST denetimi ile `cirak/backend/*` ve `cirak/core/*` altındaki tüm `subprocess.run` / `subprocess.Popen` çağrılarında `shell=False` %100 doğrulandı.
- Birim doğrulamalarıyla sıfır-tahmin hız/link/VLAN davranışı, çoklu teklif Rogue DHCP tespiti, L2/ARP `server_mac` çözümleme, `ethtool -p` izolasyonu ve `ps`-güvenli 802.1X parola akışı test edildi.

## 3. Sonraki Adımlar (Dalga 2+ Hazırlığı)

1. **K.A.L.F.A. İstemcisi:** `docs/API_CONTRACT.md` kesinleştiğinde çevrimdışı kuyruklama (store-and-forward) destekli `cirak/backend/kalfa_client.py` modülü eklenecek.
2. **SNMP MAC/CAM Tablosu Eşleştirme:** Yetkisiz DHCP veya çakışan MAC adresinin bağlı olduğu kenar anahtar portunu (`BRIDGE-MIB` / `Q-BRIDGE-MIB`) sorgulama yeteneği değerlendirilecek.
