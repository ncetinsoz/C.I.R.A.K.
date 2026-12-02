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

## 2. Ç.I.R.A.K. ↔ K.A.L.F.A. REST/JSON Entegrasyon Sözleşmesi (`v0.x` Faz 0 Mimari Tasarımı)

> **Durum:** Faz 0 mimari sözleşmesidir (`schema_version: "0.4"`). `kalfa-dss` (merkez) ve `net-backend` (saha istemcisi) modülleri bu şemayı referans alır.

### 2.1 Aktarım Güvenliği, Akademik Dürüstlük ve OPSEC Veri Maskeleme Kuralları

1. **Aktarım ve Tekillik (Idempotency):** Tüm haberleşme `HTTPS (TLS 1.3)` üzerinden yürütülür. Cihaz kimlik doğrulaması git dışı `~/.config/cirak/kalfa_token` (`0600`) dosyasından okunan `Bearer` anahtarıyla sağlanır. Her gönderim, mükerrer kaydı önlemek amacıyla istemci tarafından üretilen tekil `submission_id` (`UUIDv4`) ve gerçek yakalama zamanını gösteren `captured_at` (`ISO-8601 UTC`) alanlarını içerir.
2. **Çevrimdışı Dayanıklılık (Sakla ve İlet):** Arızalı saha noktasında yönetim ağına erişilemiyorsa Ç.I.R.A.K. JSON zarfını yerel kısıtlı kuyruğa (`0600`) kaydeder; bağlantı kurulduğunda `captured_at` zaman damgasını koruyarak iletir. Böylece Ortalama Arıza Çözüm Süresi (`MTTR`) başlangıç anı (`t_detect`) saha gecikmesinden etkilenmez.
3. **Sıfır Tahmin / Null Dürüstlüğü:** Ölçülemeyen hiçbir parametre (fiziksel hız, VLAN kimliği, sıcaklık, yanıt alınamayan DHCP/SNMP sorgusu) tahmini değer veya yapay `0` ile doldurulmaz; JSON gövdesinde açıkça `null` ve durum alanında `"UNKNOWN"` / `"SKIPPED"` olarak taşınır.
4. **OPSEC Sıfır-İfşa ve Kademeli Maskeleme Politikası:**
   - **Sıfır Gizli Bilgi Taşıma:** 802.1X EAP parolaları, Wi-Fi PSK anahtarları, SNMP `community` / kimlik dizgileri ve yerel oturum jetonları hiçbir JSON şemasında yer almaz. K.A.L.F.A. giriş doğrulayıcısı beklenmeyen kimlik/parola alanı içeren istekleri `400 Bad Request` ile reddeder.
   - **Merkezden Politika İndirme:** Kurumsal onaylı DHCP sunucu listesi, iç/dış DNS hedefleri ve eşik değerleri kaynak kodda sabitlenmez; çalışma zamanında `GET /api/v1/policies/active` uç noktasından çekilir.
   - **Dışa Aktarım Anonimleştirme (`export_redacted`):** K.A.L.F.A. üzerinden akademik tez veri seti, CSV/JSON raporu veya ekran paylaşımı üretilirken IPv4 adresleri deterministik HMAC-SHA256 eşlemesiyle **RFC 5737** (`192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24`) bloklarına, alan adları **RFC 2606** (`*.example.edu`) uzayına, MAC adresleri **RFC 7042** (`00:53:00:xx:xx:xx`) dokümantasyon önekine, cihaz ve port adları ise üretici/kabin izi taşımayan sentetik etiketlere (`SW-ACCESS-01`, `PORT-12`) dönüştürülür.

### 2.2 Uç Nokta Sözleşmesi (`/api/v1/...`)

| Yöntem & Yol | Yön | Amaç ve Karar Destek Etkisi |
| :--- | :--- | :--- |
| `GET /api/v1/health` | Ç.I.R.A.K. -> K.A.L.F.A. | Sunucu erişilebilirliği, `schema_version` uyumu ve UTC saat farkı kontrolü |
| `GET /api/v1/policies/active` | K.A.L.F.A. -> Ç.I.R.A.K. | Onaylı DHCP beyaz listesi, test hedefleri ve alarm eşiklerini sahaya dağıtma |
| `POST /api/v1/diagnostics/autotest` | Ç.I.R.A.K. -> K.A.L.F.A. | L1–L7 otomatik teşhis zincirini kaydetme; hata/uyarı varsa KDS olayı tetikleme |
| `POST /api/v1/incidents/rogue-dhcp` | Ç.I.R.A.K. -> K.A.L.F.A. | Yetkisiz DHCP sunucu tekliflerini (`offers[]`) ve L2 bağlamını `P1` olay olarak açma |
| `POST /api/v1/incidents/arp-conflict` | Ç.I.R.A.K. -> K.A.L.F.A. | RFC 5227 IPv4/ARP çakışması bulgusunu (`P1`/`P2`) karar destek kuyruğuna iletme |
| `POST /api/v1/telemetry/snmp-summary` | Ç.I.R.A.K. -> K.A.L.F.A. | Kenar anahtar sensör (`temperature_c`, `cpu_load_pct`) ve port hata özetini kaydetme |
| `POST /api/v1/incidents/{id}/decision` | Yönetici -> K.A.L.F.A. | Yarı otonom aksiyon önerisini onaylama/uyarlama (*İnsan Döngüde* — `t_ack` kaydı) |
| `POST /api/v1/incidents/{id}/verify` | Ç.I.R.A.K. -> K.A.L.F.A. | Saha müdahalesi sonrası doğrulama testiyle olayı kapatma ve `MTTR` hesaplama |

### 2.3 Ortak Saha Zarfı (`TelemetryEnvelope`)

Ç.I.R.A.K.'tan gönderilen tüm `POST` gövdeleri aşağıdaki ortak üstveri alanlarını içerir (ölçülemeyen `uplink_context` alt alanları `null` gönderilir):

```json
{
  "schema_version": "0.4",
  "submission_id": "550e8400-e29b-41d4-a716-446655440000",
  "terminal_id": "CIRAK-UNIT-01",
  "captured_at": "2026-12-02T09:30:00Z",
  "interface": "eth0",
  "uplink_context": {
    "protocol": "LLDP",
    "switch_label": "SW-ACCESS-SAMPLE",
    "management_ip": "192.0.2.10",
    "port_id": "PORT-12",
    "vlan_id": 100,
    "is_unauthorized_switch": false
  }
}
```

### 2.4 L1–L7 Otomatik Teşhis Şeması (`POST /api/v1/diagnostics/autotest`)

```json
{
  "schema_version": "0.4",
  "submission_id": "6fa459ea-ee8a-3ca4-894e-db77e160355e",
  "terminal_id": "CIRAK-UNIT-01",
  "captured_at": "2026-12-02T09:31:00Z",
  "interface": "eth0",
  "uplink_context": {
    "protocol": "LLDP",
    "switch_label": "SW-ACCESS-SAMPLE",
    "management_ip": "192.0.2.10",
    "port_id": "PORT-12",
    "vlan_id": 100,
    "is_unauthorized_switch": false
  },
  "overall_status": "WARNING",
  "total_duration_ms": 4610.2,
  "steps": {
    "l1_physical": { "status": "PASSED", "carrier": true, "speed_mbps": 100, "duplex": "FULL" },
    "l2_discovery": { "status": "PASSED", "protocol": "LLDP", "vlan_id": 100, "is_unauthorized_switch": false },
    "l3_dhcp": {
      "status": "PASSED",
      "dhcp_responded": true,
      "offered_ip": "192.0.2.45",
      "server_id": "192.0.2.1",
      "server_mac": "00:53:00:00:00:01",
      "is_rogue": false
    },
    "l3_gateway_ping": { "status": "PASSED", "target_ip": "192.0.2.1", "latency_ms": 1.8, "packet_loss_pct": 0.0 },
    "l7_dns": { "status": "PASSED", "internal_query_ms": 4.2, "external_query_ms": 18.5 },
    "l7_reachability": {
      "status": "WARNING",
      "internal_reachable": true,
      "internal_http_status": 200,
      "external_reachable": false,
      "external_http_status": null
    },
    "throughput": { "status": "SKIPPED", "measured_mbps": null }
  }
}
```

### 2.5 Yetkisiz DHCP Olay Şeması (`POST /api/v1/incidents/rogue-dhcp`)

Hem meşru hem yetkisiz teklifler (`offers[]`) birlikte iletilerek K.A.L.F.A.'nın yanıt süresi yarışını (`response_time_ms`) analiz etmesi sağlanır:

```json
{
  "schema_version": "0.4",
  "submission_id": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
  "terminal_id": "CIRAK-UNIT-01",
  "captured_at": "2026-12-02T09:35:00Z",
  "interface": "eth0",
  "policy_version": "pol-2026-01",
  "dhcp_responded": true,
  "has_rogue": true,
  "offers": [
    {
      "server_ip": "198.51.100.254",
      "server_mac": "00:53:00:de:ad:01",
      "mac_source": "L2-FRAME",
      "offered_ip": "198.51.100.45",
      "router": "198.51.100.254",
      "dns_servers": ["198.51.100.254"],
      "lease_time_sec": 3600,
      "response_time_ms": 4.1,
      "is_trusted": false
    },
    {
      "server_ip": "192.0.2.1",
      "server_mac": "00:53:00:00:00:01",
      "mac_source": "L2-FRAME",
      "offered_ip": "192.0.2.45",
      "router": "192.0.2.1",
      "dns_servers": ["192.0.2.53"],
      "lease_time_sec": 28800,
      "response_time_ms": 19.6,
      "is_trusted": true
    }
  ],
  "uplink_context": {
    "protocol": "LLDP",
    "switch_label": "SW-ACCESS-SAMPLE",
    "management_ip": "192.0.2.10",
    "port_id": "PORT-12",
    "vlan_id": 100,
    "is_unauthorized_switch": false
  }
}
```

### 2.6 ARP / IPv4 Adres Çakışması Şeması (`POST /api/v1/incidents/arp-conflict`)

```json
{
  "schema_version": "0.4",
  "submission_id": "9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d",
  "terminal_id": "CIRAK-UNIT-01",
  "captured_at": "2026-12-02T09:38:00Z",
  "interface": "eth0",
  "conflict_type": "DUPLICATE_IP",
  "conflicting_ip": "192.0.2.45",
  "is_gateway_ip": false,
  "probe_count": 3,
  "observed_macs": [
    { "mac": "00:53:00:aa:11:01", "oui_class": "ENDPOINT", "response_time_ms": 1.2 },
    { "mac": "00:53:00:bb:22:02", "oui_class": "SOHO_ROUTER", "response_time_ms": 0.7 }
  ],
  "uplink_context": {
    "protocol": "LLDP",
    "switch_label": "SW-ACCESS-SAMPLE",
    "management_ip": "192.0.2.10",
    "port_id": "PORT-12",
    "vlan_id": 100,
    "is_unauthorized_switch": false
  }
}
```

### 2.7 SNMP Port ve Sensör Özeti Şeması (`POST /api/v1/telemetry/snmp-summary`)

> **OPSEC Notu:** SNMP `community` dizgisi veya kimlik doğrulama bilgisi bu şemaya kesinlikle dahil edilmez; desteklenmeyen sensör OID değerleri `null` gönderilir.

```json
{
  "schema_version": "0.4",
  "submission_id": "1b9d6bcd-bbfd-4b2d-9b5d-ab8dfbbd4bed",
  "terminal_id": "CIRAK-UNIT-01",
  "captured_at": "2026-12-02T09:40:00Z",
  "interface": "eth0",
  "target_switch_ip": "192.0.2.10",
  "switch_label": "SW-ACCESS-SAMPLE",
  "sensors": {
    "temperature_c": 41.5,
    "cpu_load_pct": 16.0
  },
  "ports": [
    {
      "if_index": 12,
      "port_id": "PORT-12",
      "admin_status": "UP",
      "oper_status": "UP",
      "speed_mbps": 1000,
      "in_errors": 142,
      "out_errors": 0,
      "error_rate_pct": 1.42,
      "learned_mac_count": 3
    }
  ]
}
```

### 2.8 Müdahale Sonrası Doğrulama ve MTTR Kapanış Şeması (`POST /api/v1/incidents/{id}/verify`)

**İstek Gövdesi (Ç.I.R.A.K. -> K.A.L.F.A.):**
```json
{
  "schema_version": "0.4",
  "submission_id": "c9bf9e57-1685-4c89-bafb-ff5af830be8a",
  "terminal_id": "CIRAK-UNIT-01",
  "captured_at": "2026-12-02T09:47:10Z",
  "action_taken_code": "ROGUE_DEVICE_REMOVED",
  "verification_autotest_submission_id": "6fa459ea-ee8a-3ca4-894e-db77e160355e",
  "post_check": {
    "overall_status": "PASSED",
    "rogue_cleared": true,
    "arp_conflict_cleared": true,
    "link_speed_mbps": 1000
  },
  "operator_note": "İzinsiz yönlendirici porttan ayrıldı, L1-L7 doğrulama testi hatasız geçti."
}
```

**Yanıt Gövdesi (`200 OK` — K.A.L.F.A. MTTR Hesaplaması):**
```json
{
  "incident_id": "INC-2026-0042",
  "status": "VERIFIED_CLOSED",
  "mttr_metrics": {
    "t_detect": "2026-12-02T09:35:00Z",
    "t_ack": "2026-12-02T09:36:20Z",
    "t_verify": "2026-12-02T09:47:10Z",
    "mtta_sec": 80,
    "mttr_total_sec": 730
  }
}
```

### 2.9 Aktif Saha Politikası Yanıt Şeması (`GET /api/v1/policies/active`)

Kurumsal ağ adreslerinin açık kaynak kodda sabitlenmesini önlemek amacıyla Ç.I.R.A.K. bu profili çalışma zamanında çeker ve `~/.config/cirak/` (`0600`) altında önbelleğe alır:

```json
{
  "policy_version": "pol-2026-01",
  "updated_at": "2026-12-02T08:00:00Z",
  "trusted_dhcp_servers": [
    { "server_ip": "192.0.2.1", "server_mac": "00:53:00:00:00:01" }
  ],
  "targets": {
    "internal_dns_host": "intranet.example.edu",
    "external_dns_host": "example.edu",
    "internal_http_url": "https://intranet.example.edu/healthz",
    "external_http_url": "https://example.edu"
  },
  "thresholds": {
    "min_link_speed_mbps": 1000,
    "max_gateway_latency_ms": 15.0,
    "max_port_error_rate_pct": 1.0,
    "max_switch_temp_c": 65.0
  }
}
```
