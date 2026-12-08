# Uzman Not Defteri: `net-backend` (Anlık Fotoğraf)

**Sahiplik Sınırı:** `cirak/backend/*`, `cirak/core/*`  
**Bağlı Kontrat:** `docs/API_CONTRACT.md`

## 1. Mevcut Mimari Durum (`v0.4.1` — Dalga 1 + Canlı Saha Birleşik Yaması)

- **Çekirdek Katman (`cirak/core/`):**
  - `models.py`: L1–L7 teşhis sonuçları (`TestResult`, `AutoTestReport`), L1 (`PhysicalLinkInfo`), L2 (`LLDPInfo`), L3 (`DHCPInfo`, `PingResult`, `ARPDevice`), L7 (`DNSResult`, `ExternalResult`) ve `WiFiNetwork` veri sınıfları tanımlı; OPSEC temizliği yapıldı.
  - `signals.py`, `worker.py` & `__init__.py`: `QRunnable` tabanlı `BaseWorker` ve Qt `Signal` kanalları aktif; başsız (headless/CLI) ortamlar için `cirak/core/__init__.py` içine `PySide6` koşullu yükleme koruması eklendi.
- **L1–L7 Teşhis ve Keşif Motorları (`cirak/backend/`):**
  - `network_detector.py` & `physical_link.py`: Sıfır tahmin ilkesiyle hız okunamadığında `1000 Mbps` (veya Wi-Fi'da `144/300 Mbps`) uydurma kaldırıldı (`speed == 0` -> `TestStatus.WARNING` / `"Hız Bilinmiyor"`). CDP/LLDP yokken `vlan_id: 1` ataması kaldırılarak `vlan_id: None` ve `"Bilinmiyor / Etiketsiz"` kullanıldı.
  - `lldp_cdp.py`: Arka plan L2 dinleyicisi, pasif `lldpd`, STP-BPDU VLAN çıkarımı, 802.1X EAPOL algılama ve `PACKET_OUTGOING` öz-yansıma filtresi; `summary` içinde `TenGigabitEthernet`->`Te`, `GigabitEthernet`->`Gi`, `FastEthernet`->`Fa` kısaltması uygulanır; simülasyon verileri jenerikleştirildi.
  - `dhcp.py`: `config.load_user_settings()` üzerinden `approved_dhcp_servers` okur. `_build_dhcp_discover()` gerçek arayüz MAC'ini (`chaddr` + Option 61) kullanır. `discover_dhcp_servers()` doğrudan ham L2 `AF_PACKET` (`ETH_P_ALL=0x0003`) üzerinden RFC 1071 checksum'lı `Ethernet+IPv4+UDP` `DHCPDISCOVER` gönderip `select.select()` ile broadcast/unicast `DHCPOFFER`/`DHCPACK` yakalar (port 68 `bind()` çakışmasından bağımsız); `~1.2 sn` içinde yanıt gelmezse ve atanmış IPv4 varsa `DHCPINFORM` (`Option 53=8`) ile yetkili sunucuyu doğrular (`AF_INET` yalnızca ham soket yetkisi yoksa test yedeği olarak kalır).
  - `speed_test.py` & `iperf_runner.py`: `_measure_lan_wire_capacity` ve sahte `942.5 Mbps` fallback kaldırıldı. `SpeedTestEngine` `self.iperf_server` tanımlıysa 3 sn ICMP ping beklemeden doğrudan `_try_iperf3(self.iperf_server)` koşturur ve çekirdek `sender.mean_rtt`/`rttvar` (µs->ms) veya `TCP/5201` el sıkışma RTT/IPDV jitter değerini kullanır (yerel `gw_ip` ping'iyle DMZ RTT'sini ezmez). ICMP engelli hedeflerde `_measure_tcp_rtt_jitter()` 4 örnekle gerçek RTT/jitter/kayıp ölçer (`round(..., 2)`).
  - `dns_test.py` & `external_test.py`: Varsayılan hedefleri (`dns_target`, `fallback_dns_target`, `external_url`, `internal_campus_url`) `config.load_user_settings()` üzerinden alır.
  - `port_blinker.py`: `ethtool -r` link-flap riski tamamen kaldırıldı. RPi 4 `bcmgenet` uyumu için `on` penceresinde ağ geçidine/hatta zararsız düşük hızlı UDP/9 ACT LED aktivite darbesi (`_emit_activity_pulse`), `off` penceresinde tam sessizlik (destekleyen NIC'lerde `ethtool -p` ile birlikte) uygulanır.
  - `wifi_scanner.py`: 802.1X bağlantısında `connection.autoconnect no`, opsiyonel `domain_suffix_match` (`nmcli` `system-ca-certs yes` + `wpa_cli` `ca_cert` sistem kök sertifika yolu + `domain_suffix_match`), `password-flags 2` (`not-saved`) ve `ps`-güvenli parola iletimi (`/dev/shm` `0600` geçici `passwd-file` sıfırlama + `wpa_cli` `stdin` ve bağlantı sonrası temizlik) uygulandı.
  - `settings_manager.py`: `load()` `config.load_user_settings()` ile uyumlu; `save()` mevcut `settings.json` içindeki saha anahtarlarını silmeden (`password`/`psk` hariç) `0600` ile korur; `apply_network_config()` standart otomatik adlar dışındaki özel `profile_name` değerini ezmez.
  - `snmp_client.py`, `arp_scanner.py`, `arp_conflict.py`, `ping.py`: **RFC 5737 / 2606 / 7042** OPSEC temizliği tamamlandı; `ping.py` hızlı `-i 0.2` (~0.6 sn) + `-i`/`-I`'sız yedek kullanır.

## 2. Güvenlik ve Doğrulama Özeti

- `cirak/backend/*` ve `cirak/core/*` altındaki tüm `subprocess` çağrılarında `shell=False` doğrulandı.
- `pytest` (40/40 başsız backend testi) + `v0.4.1` kapanış doğrulamaları (ham `AF_PACKET` `DHCPDISCOVER`/`DHCPINFORM`, RFC 1071 checksum, DMZ `iPerf3` önceliği, `ping -i 0.2`, kısa port adları) başarıyla geçti.

## 3. Sonraki Adımlar (Dalga 2+ Hazırlığı)

1. **K.A.L.F.A. İstemcisi:** `docs/API_CONTRACT.md` (`schema_version: "0.4"`) uyumlu çevrimdışı kuyruklama (store-and-forward) destekli `cirak/backend/kalfa_client.py` modülü eklenecek.
2. **SNMP MAC/CAM Tablosu Eşleştirme:** Yetkisiz DHCP veya çakışan MAC adresinin bağlı olduğu kenar anahtar portunu (`BRIDGE-MIB` / `Q-BRIDGE-MIB`) sorgulama yeteneği değerlendirilecek.
