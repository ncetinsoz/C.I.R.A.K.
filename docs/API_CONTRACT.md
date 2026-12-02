# İç Veri Modelleri ve Ç.I.R.A.K. ↔ K.A.L.F.A. API Kontratı

Bu belge; Ç.I.R.A.K. iç katmanları (`net-backend` ↔ `touch-gui`) arasındaki veri yapılarını ve saha el terminali **Ç.I.R.A.K.** ile merkezdeki web tabanlı yarı otonom karar destek sistemi **K.A.L.F.A.** arasındaki haberleşme sözleşmesini tanımlar.

---

## 1. Ç.I.R.A.K. İç Katman Sözleşmesi (`cirak/core/`)

`touch-gui` katmanı ağ donanımına doğrudan erişmez; yalnızca `BaseWorker` (`QRunnable`) ve aşağıdaki sabit veri sınıfları üzerinden `net-backend` ile haberleşir. Geriye dönük uyumluluk gereği mevcut alan adları `sys-qa` ve `touch-gui` bilgilendirilmeden silinemez.

### 1.1 Temel Veri Modelleri (`cirak/core/models.py`)
- **`TestStatus` (Enum):** `PENDING`, `RUNNING`, `PASSED`, `WARNING`, `FAILED`, `SKIPPED`.
- **`TestResult`:** `name: str`, `status: TestStatus`, `duration_ms: float`, `summary: str`, `details: Dict[str, Any]`, `timestamp: float`.
- **`PhysicalLinkInfo` (L1):** `connected: bool`, `speed_mbps: int`, `duplex: str`, `mdix: str`, `carrier: bool`, `rx_bytes: int`, `tx_bytes: int`, `interface: str`, `mac_address: str`.
- **`LLDPInfo` (L2):** `chassis_id`, `system_name`, `system_description`, `software_version`, `port_id`, `port_description`, `vlan_id: Optional[int]`, `vlan_name`, `management_ip`, `protocol` (`CDP` | `LLDP` | `STP-BPDU` | `L2-ARP`), `vendor`, `is_unauthorized_switch: bool`.
- **`DHCPInfo` (L3):** `offered_ip`, `subnet_mask`, `router`, `dns_servers: List[str]`, `domain_name`, `lease_time_sec: int`, `server_id`, `server_mac`, `response_time_ms: float`, `is_rogue: bool`.
- **`PingResult` (L3) & `DNSResult` / `ExternalResult` (L7):** Gecikme (`latency_ms` / `query_time_ms`), paket kaybı (`packet_loss_pct`), HTTP durum kodu (`http_status`) ve erişilebilirlik bayrakları.
- **`AutoTestReport`:** 6 adımlı L1–L7 zincir çıktısı (`overall_passed: bool`, `total_duration_ms: float`, `steps: List[TestResult]`).
- **`ARPDevice` & `WiFiNetwork`:** Alt ağ cihaz taraması (`ip`, `mac`, `vendor`, `response_time_ms`) ve kablosuz erişim noktası özeti (`ssid`, `bssid`, `signal_level_dbm`, `channel`, `security`, `connected`).

### 1.2 Ek Uzman Modeller (`cirak/backend/`)
- **`SNMPSwitchReport` & `SNMPPortInfo` (`snmp_client.py`):** Anahtar kimliği, sıcaklık (`temperature_c`), işlemci yükü (`cpu_load_pct`) ve IF-MIB port tablosu (`admin_status`, `oper_status`, `speed_mbps`, `in_errors`, `out_errors`).
- **`CirakSettings` (`settings_manager.py`):** `~/.config/cirak/settings.json` (`0600`) üzerinde tutulan yerel cihaz profili. **Not:** Parolalar asla bu JSON dosyasına kalıcı düz metin olarak yazılmaz.

### 1.3 Qt Sinyal Kanalları (`cirak/core/signals.py`)
- **`NetworkSignals`:** `link_changed(bool, int, str)`, `ip_changed(str, str)`, `wifi_status_changed(bool, str, int)`, `quick_info_updated(str, str)`.
- **`AutoTestSignals`:** `step_started(int, str)`, `step_completed(int, TestResult)`, `progress_updated(int)`, `test_finished(AutoTestReport)`.
- **`DiscoverySignals` & `RogueSignals`:** `lldp_received(LLDPInfo)`, `arp_scan_finished(list)`, `rogue_alert(DHCPInfo)`, `scan_finished(list)`.

---

## 2. Ç.I.R.A.K. ↔ K.A.L.F.A. REST/JSON Entegrasyon Taslağı (`v0.x` Ön Sözleşme)

> **Durum:** K.A.L.F.A. henüz tasarım aşamasındadır. Aşağıdaki uç noktalar `kalfa-dss` ve `net-backend` rollerinin senkronize çalışması için temel sözleşme taslağıdır.

### 2.1 Güvenlik ve OPSEC İlkeleri
- **Aktarım Güvenliği:** Tüm haberleşme `HTTPS (TLS 1.3)` üzerinden yürütülür; cihaz doğrulaması harici `~/.config/cirak/kalfa_token` (`0600`) içindeki `Bearer` anahtarıyla yapılır.
- **Çevrimdışı Dayanıklılık (Store-and-Forward):** Saha noktasında ağ kesikse Ç.I.R.A.K. raporu yerel kuyruğa alır; yönetim ağı (Wi-Fi veya sağlıklı Ethernet) erişilebilir olduğunda K.A.L.F.A.'ya iletir.
- **OPSEC Kuralı:** Dokümantasyon ve şema örneklerinde yalnızca **RFC 5737** (`192.0.2.x`, `198.51.100.x`), **RFC 2606** (`kalfa.example.edu`) ve **RFC 7042** (`00:53:00:aa:bb:cc`) sentetik değerleri kullanılır.

### 2.2 Planlanan Uç Noktalar (`/api/v1/...`)

| Yöntem & Yol | Yön | Amaç |
| :--- | :--- | :--- |
| `GET /api/v1/health` | Ç.I.R.A.K. -> K.A.L.F.A. | Sunucu erişilebilirlik ve sürüm uyumluluk kontrolü |
| `GET /api/v1/policies/active` | K.A.L.F.A. -> Ç.I.R.A.K. | Onaylı DHCP sunucu listesi (whitelist), hedef DNS/NTP ve eşik politikalarını indirme |
| `POST /api/v1/diagnostics/autotest` | Ç.I.R.A.K. -> K.A.L.F.A. | 6 adımlı L1–L7 saha teşhis raporunu (`AutoTestReport`) merkeze kaydetme |
| `POST /api/v1/incidents/rogue-dhcp` | Ç.I.R.A.K. -> K.A.L.F.A. | Tespit edilen yetkisiz DHCP sunucusu + ilişkili anahtar/port bilgisini karar destek kuyruğuna iletme |
| `POST /api/v1/incidents/{id}/verify` | Ç.I.R.A.K. -> K.A.L.F.A. | Saha müdahalesi sonrası hattın normale döndüğünü doğrulama (MTTR kapanış kaydı) |

### 2.3 Örnek Gövde Şeması (`POST /api/v1/incidents/rogue-dhcp`)
```json
{
  "terminal_id": "CIRAK-UNIT-01",
  "captured_at": "2026-12-01T12:00:00Z",
  "interface": "eth0",
  "rogue_offer": {
    "server_ip": "198.51.100.254",
    "server_mac": "00:53:00:de:ad:01",
    "offered_ip": "198.51.100.45",
    "lease_time_sec": 3600
  },
  "uplink_context": {
    "switch_name": "SW-ACCESS-SAMPLE",
    "port_id": "Gi0/12",
    "vlan_id": 100,
    "protocol": "LLDP"
  }
}
```
