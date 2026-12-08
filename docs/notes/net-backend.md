# Uzman Not Defteri: `net-backend` (Anlık Fotoğraf)

**Sahiplik Sınırı:** `cirak/backend/*`, `cirak/core/*`  
**Bağlı Kontrat:** `docs/API_CONTRACT.md`

## 1. Mevcut Mimari Durum (`v0.4.1` — Dalga 1 + Canlı Saha Birleşik Yaması)

- **Çekirdek Katman (`cirak/core/`):**
  - `models.py`: L1–L7 teşhis sonuçları (`TestResult`, `AutoTestReport`), L1 (`PhysicalLinkInfo`), L2 (`LLDPInfo`), L3 (`DHCPInfo`, `PingResult`, `ARPDevice`), L7 (`DNSResult`, `ExternalResult`) ve `WiFiNetwork` veri sınıfları tanımlı; OPSEC temizliği yapıldı.
  - `signals.py`, `worker.py` & `__init__.py`: `QRunnable` tabanlı `BaseWorker` ve Qt `Signal` kanalları aktif; başsız (headless/CLI) ortamlar için `cirak/core/__init__.py` içine `PySide6` koşullu yükleme koruması eklendi.
- **L1–L7 Teşhis ve Keşif Motorları (`cirak/backend/`):**
  - `network_detector.py` & `physical_link.py`: Sıfır tahmin ilkesiyle hız okunamadığında `1000 Mbps` (veya Wi-Fi'da `144/300 Mbps`) uydurma kaldırıldı (`speed == 0` -> `TestStatus.WARNING` / `"Hız Bilinmiyor"`). CDP/LLDP yokken `vlan_id: 1` ataması kaldırılarak `vlan_id: None` ve `"Bilinmiyor / Etiketsiz"` kullanıldı.
  - `lldp_cdp.py`: Arka plan L2 dinleyicisi, pasif `lldpd`, STP-BPDU VLAN çıkarımı, 802.1X EAPOL algılama ve `PACKET_OUTGOING` öz-yansıma filtresi; simülasyon verileri jenerikleştirildi.
  - `dhcp.py`: `config.load_user_settings()` üzerinden `approved_dhcp_servers` okur. `_build_dhcp_discover()` arayüzün gerçek donanım MAC adresini (`chaddr` + Option 61 `Client-Identifier`) kullanarak kurumsal *DHCP Snooping (`verify mac-address`)* ve MAC rezervasyonlu (`known-clients`) sunucularla tam uyum sağlar. `discover_dhcp_servers()` hem UDP/68 hem `AF_PACKET` (`l2_sock`) üzerinden unicast/broadcast `DHCPOFFER` çerçevelerini `xid` eşleşmesiyle doğrudan ayrıştırıp tekilleştirir. `run()` içinde `details["is_rogue"] = has_rogue`, `details["offers"]` ve `details["rogue_servers"]` döndürülür; yanıt yoksa `TestStatus.WARNING`, `dhcp_responded: False`, `is_rogue: None` üretilir.
  - `speed_test.py` & `iperf_runner.py`: `_measure_lan_wire_capacity` ve sahte `942.5 Mbps` fallback kaldırıldı. `SpeedTestEngine` `config.load_user_settings()` üzerinden `internal_campus_url`, `external_url` ve `iperf_server` okur; yalnızca gerçek `iPerf3` veya `>= 1 MiB` akış ölçülebildiğinde Mbps döndürür (aksi halde `0.0` ve `"Ölçülemedi (iPerf3 Hedefi Yok)"`). `_ping_host()` `LC_ALL=C` + `-I` düşüş yedeği kullanır; iç ağda `iperf_server` gecikme hedefi olarak önceliklendirilir, `_try_iperf3()` çekirdek `sender.mean_rtt`/`rttvar` (µs->ms) değerlerini çıkarır, ICMP engelliyse `_measure_tcp_rtt_jitter()` 4 ardışık TCP el sıkışmasıyla gerçek RTT/IPDV Jitter/kayıp ölçer (`round(..., 2)` hassasiyeti).
  - `dns_test.py` & `external_test.py`: Varsayılan hedefleri (`dns_target`, `fallback_dns_target`, `external_url`, `internal_campus_url`) `config.load_user_settings()` üzerinden alır.
  - `port_blinker.py`: `ethtool -r` link-flap riski tamamen kaldırıldı. RPi 4 `bcmgenet` uyumu için `on` penceresinde ağ geçidine/hatta zararsız düşük hızlı UDP/9 ACT LED aktivite darbesi (`_emit_activity_pulse`), `off` penceresinde tam sessizlik (destekleyen NIC'lerde `ethtool -p` ile birlikte) uygulanır.
  - `wifi_scanner.py`: 802.1X bağlantısında `connection.autoconnect no`, opsiyonel `domain_suffix_match` (`nmcli` `system-ca-certs yes` + `wpa_cli` `ca_cert` sistem kök sertifika yolu + `domain_suffix_match`), `password-flags 2` (`not-saved`) ve `ps`-güvenli parola iletimi (`/dev/shm` `0600` geçici `passwd-file` sıfırlama + `wpa_cli` `stdin` ve bağlantı sonrası temizlik) uygulandı.
  - `settings_manager.py`: `load()` `config.load_user_settings()` ile uyumlu; `save()` mevcut `settings.json` içindeki saha anahtarlarını silmeden (`password`/`psk` hariç) `0600` ile korur; `apply_network_config()` standart otomatik adlar dışındaki özel `profile_name` değerini ezmez.
  - `snmp_client.py`, `arp_scanner.py`, `arp_conflict.py`, `ping.py`: **RFC 5737 / 2606 / 7042** OPSEC temizliği tamamlandı; `SNMPClient` hata mesajlarından topluluk dizgisi sızıntısı kaldırıldı.

## 2. Güvenlik ve Doğrulama Özeti

- `cirak/backend/*` ve `cirak/core/*` altındaki tüm `subprocess` çağrılarında `shell=False` doğrulandı.
- `pytest` (40/40 başsız backend testi) + `speed_test.py` `LC_ALL=C`/`-I` yedek, çekirdek `mean_rtt`/`rttvar`, TCP el sıkışma RTT/IPDV jitter ve `round(..., 2)` doğrulamaları başarıyla geçti.

## 3. Sonraki Adımlar (Dalga 2+ Hazırlığı)

1. **K.A.L.F.A. İstemcisi:** `docs/API_CONTRACT.md` (`schema_version: "0.4"`) uyumlu çevrimdışı kuyruklama (store-and-forward) destekli `cirak/backend/kalfa_client.py` modülü eklenecek.
2. **SNMP MAC/CAM Tablosu Eşleştirme:** Yetkisiz DHCP veya çakışan MAC adresinin bağlı olduğu kenar anahtar portunu (`BRIDGE-MIB` / `Q-BRIDGE-MIB`) sorgulama yeteneği değerlendirilecek.
