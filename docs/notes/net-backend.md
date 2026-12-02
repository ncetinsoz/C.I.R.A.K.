# Uzman Not Defteri: `net-backend` (Anlık Fotoğraf)

**Sahiplik Sınırı:** `cirak/backend/*`, `cirak/core/*`  
**Bağlı Kontrat:** `docs/API_CONTRACT.md`

## 1. Mevcut Mimari Durum (`v0.4.0`)

- **Çekirdek Katman (`cirak/core/`):**
  - `models.py` (158 satır): L1–L7 teşhis sonuçları (`TestResult`, `AutoTestReport`), L1 (`PhysicalLinkInfo`), L2 (`LLDPInfo`), L3 (`DHCPInfo`, `PingResult`, `ARPDevice`), L7 (`DNSResult`, `ExternalResult`) ve `WiFiNetwork` veri sınıfları tanımlı.
  - `signals.py` (38 satır) & `worker.py` (48 satır): Arayüz donmasını önleyen `QRunnable` tabanlı `BaseWorker` ve Qt `Signal` kanalları aktif.
- **L1–L7 Teşhis ve Keşif Motorları (`cirak/backend/`):**
  - `network_detector.py` (802 satır) & `physical_link.py` (103 satır): Aktif arayüz (`eth0`), taşıyıcı (carrier), hız/duplex (`ethtool`/`sysfs`), ağ geçidi ve DNS tespiti.
  - `lldp_cdp.py` (652 satır): Sürekli arka plan dinleyicisi (`ensure_background_listener`), pasif `lldpd` (`-r`) entegrasyonu, IEEE LLDP, özel anahtar komşuluk protokolleri, STP-BPDU VLAN çıkarımı, 802.1X EAPOL algılama ve öz-yansıma (`PACKET_OUTGOING`) filtresi.
  - `autotest.py` (108 satır): L1 fiziksel bağlantı -> L2 anahtar/VLAN -> L3 DHCP -> Ağ geçidi Ping (`ping.py`) -> DNS (`dns_test.py`) -> Dış ağ (`external_test.py`) 6 adımlı sıralı doğrulama zinciri.
  - `dhcp.py` (247 satır): Yetkisiz (Rogue) DHCP sunucu yayını yakalama ve onaylı sunucu beyaz listesiyle karşılaştırma.
  - `arp_scanner.py` (153 satır) & `arp_conflict.py` (278 satır): Alt ağ IP doluluk taraması, OUI üretici çözümleme ve RFC 5227 IP çakışma/probe analizi.
  - `snmp_client.py` (532 satır): Sıfır harici bağımlılıklı saf Python ASN.1 BER SNMPv2c istemcisi (UDP/161); sistem bilgisi, kasa sıcaklığı, CPU yükü ve IF-MIB port durum/hata tablosu okuma.
  - `port_blinker.py` (117 satır): Fiziksel port durum LED'ini kontrollü yakıp söndürme.
  - `speed_test.py` (373 satır) & `iperf_runner.py` (58 satır): Yerel ağ ve dış hedef bant genişliği/gecikme ölçümü.
  - `wifi_scanner.py` (806 satır): `iw` -> `nmcli` -> `iwlist` çoklu arka uçlu 2.4/5 GHz tarama ve WPA2/WPA3-PSK + kurumsal 802.1X (EAP-TTLS/PEAP) bağlantı motoru.
  - `settings_manager.py` (344 satır): Statik/DHCP IPv4, 802.1Q VLAN alt arayüzü (`eth0.<vlan>`), özel MAC atama, RFC 4330 SNTPv4 saat eşitleme ve `~/.config/cirak/settings.json` (`0600`) kalıcılığı.

## 2. Güçlü Yönler ve Güvenlik Kontrolleri

- Alt süreç çağrılarında `shell=False` ve IPv4/CIDR/VLAN/MAC/hostname regex doğrulamaları (`settings_manager.py:113-146`) uygulanmış durumda.
- Tüm modüllerde donanımsız test imkânı sunan `simulate: bool` bayrağı mevcut.

## 3. Bilinen Aksaklıklar ve Açık Öncelikler

1. **OPSEC Veri Arındırma (Kritik — Dalga 1):** Aşağıdaki dosyalarda sabit kodlanmış gerçek kurum IP adresleri, iç alan adları ve gerçek anahtar/cihaz parmak izleri yer alıyor; tamamı harici yapılandırmaya ve `simulate=True` modunda **RFC 5737 / RFC 2606 / RFC 7042** jenerik değerlerine dönüştürülmeli:
   - `settings_manager.py:6,37-40,54,276`
   - `arp_conflict.py:50-56`
   - `snmp_client.py:60-71,510-532` (simülasyon çıktılarındaki gerçek model/IP izleri)
   - `lldp_cdp.py` (simülasyon çıktılarındaki gerçek anahtar model/yazılım dizgileri)
   - `wifi_scanner.py:481,493,500`
   - `speed_test.py:4,52,81,130,134` ve `external_test.py:45,68`
2. **SNMP Topluluk Dizgisi Gizliliği:** `CirakSettings.snmp_community` ve 802.1X kimlik bilgileri loglara veya hata mesajlarına yansıtılmamalı.
3. **K.A.L.F.A. Entegrasyon Hazırlığı:** `docs/API_CONTRACT.md` kesinleştiğinde çevrimdışı kuyruklama (store-and-forward) destekli hafif HTTP istemcisi (`cirak/backend/kalfa_client.py`) eklenecek.
