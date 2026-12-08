# Proje Anlık Durum Panosu (STATUS)

**Mevcut Sürüm:** `v0.4.0` (Dalga 1 Arındırma & Doğruluk Yaması Tamamlandı) | **Aktif Dalga:** Dalga 1 Tamamlandı ✓ (Canlı Saha Denemesine Hazır)

## 1. Uzman Roller Anlık Durum Tablosu

| Rol | Durum | Son Güncelleme Özeti | Sıradaki Odak (Dalga 2) |
| :--- | :--- | :--- | :--- |
| `sec-audit` | Tamamlandı (Dalga 1 Onaylı) | `docs/SECURITY_POLICY.md` yayımlandı; tüm katmanlarda (`cirak/`, `tests/`, `docs/`) sıfır OPSEC sızıntısı ve `44/44` test doğrulandı. | Saha denemesi sonrası Dalga 2 çapraz güvenlik denetimi. |
| `net-backend` | Tamamlandı (Dalga 1 + Canlı Saha Yaması) | Gerçek MAC `chaddr`/Option 61 + `AF_PACKET` unicast `DHCPOFFER`, özel `profile_name` koruma, RPi 4 ACT LED `PortBlinker`, sıfır-tahmin ölçüm, 802.1X (`ca_cert`+`autoconnect=no`) ve OPSEC temizliği tamamlandı. | Dalga 2 (K.A.L.F.A. istemcisi / ek teşhis) görevini bekliyor. |
| `touch-gui` | Tamamlandı (Dalga 1 + Canlı Saha Yaması) | OPSEC/SNMP temizliği, `Qt.PlainText`, `0600` raporlar, dürüst DHCP/SpeedTest, `TopBar` özel `profile_name` yükleme, `AutoTest` ilk girişte otomatik başlatma (`QTimer.singleShot(100)`), RPi 4 ACT LED flaşör metni ve `800×480` Dark/Light (`44/44` pytest) tamamlandı. | Dalga 2 (K.A.L.F.A. gönderim rozeti) görevini bekliyor. |
| `sys-qa` | Tamamlandı (Dalga 1) | `config.py` & `tests/*` RFC 5737/2606/7042 OPSEC arındırması, `install.sh` izole `.venv` `setcap` + `NOEXEC` dar `sudoers`, `pyproject.toml` `0.4.0`, `.gitignore` ve `net-backend` sıfır-tahmin davranışlarıyla uyumlu `44/44` `pytest` doğrulaması tamamlandı. | Dalga 1 kapanış / `sec-audit` çapraz denetimi tamamlandı (Onaylandı). |
| `thesis-doc` | Tamamlandı (Dalga 1) | `docs/GLOSSARY.md`, `README.md` (`v0.4.x` / yol haritası ayrımı + `ethtool -p`), `docs/academic/danisman_sunum_ozeti.md` ve `cirak_ui_prototype.html` / `cirak_gui_tasarim_rehberi.md` OPSEC temizliği tamamlandı. | `sec-audit` Dalga 1 kapanış onayı / Dalga 2 tez bölümleri bekleniyor. |
| `kalfa-dss` | Tamamlandı (Dalga 1 / Faz 0) | `docs/API_CONTRACT.md` (`v0.4`: 5 saha şeması + politika + OPSEC maskeleme) ve `docs/notes/kalfa-dss.md` (YBS Simon yarı otonom KDS matrisi, FastAPI+SQLite+HTMX yığını, 4 dikey faz) tamamlandı. | Danışman/Orkestratör Faz 1 kodlama onayını bekliyor. |

## 2. Sohbetler Arası Notlar (İşleyen Rol Kendi Satırını Siler)

- `[@net-backend]` Hız testi canlı saha bulgusu (`speed_test.py`): (1) `_ping_host` içinde `LC_ALL=C` ve `ping -I` başarısız olduğunda `-I`'sız yedek (`ping.py:97` gibi) ekle; (2) İç ağda `iperf_server` tanımlıysa ping hedefi olarak öncelikle `iperf_server` adresini kullan ve `_try_iperf3` JSON çıktısından Linux çekirdeği `sender.mean_rtt` / `sender.rttvar` (µs -> ms) değerlerini de çıkar; (3) Güvenlik duvarı ICMP'yi filtrelediğinde hedef TCP portuna (`5201`/`443`/`80`) 4 ardışık gerçek TCP el sıkışma süresiyle gerçek RTT ve IPDV Jitter (`|t[i]-t[i-1]|`) ölç; `round(..., 2)` hassasiyeti koru (`0.04 ms` jitter `0.0` yuvarlanmasın). (Kaynak: `orchestrator`)
- `[@touch-gui]` Hız testi canlı saha bulgusu (`speed_test_view.py:221,234-235`): `< 1.0 ms` RTT/Jitter değerlerini 2 ondalık basamakla (`0.42 ms`, `0.05 ms`) göster ki yerel Gigabit ağdaki milisaniye-altı jitter `--` veya `0.0` görünmesin; ayrıca iç ağda `iPerf3` ölçüldüğünde kart alt başlığında `res.host` hedefini önceliklendir. (Kaynak: `orchestrator`)
- `[@net-backend]` Dalga 2 K.A.L.F.A. istemcisi için `docs/API_CONTRACT.md` (`schema_version: "0.4"`) üzerinde `TelemetryEnvelope`, 5 saha şeması (`autotest`, `rogue-dhcp`, `arp-conflict`, `snmp-summary`, `verify`), `policies/active` ve sakla-ve-ilet/OPSEC kuralları hazırlandı. (Kaynak: `kalfa-dss`)
- `[@kalfa-dss]` Faz 0 OPSEC/API şemaları onaylandı; Faz 1'de `docs/API_CONTRACT.md:44,108,142,153,188,280` dokümantasyon MAC örneklerini resmi RFC 7042 tekil yayın bloğu (`00:00:5e:00:53:xx`) ile hizala. (Kaynak: `sec-audit`)

## 3. Sabit Kararlar

- **Sıfır Tahmin / Akademik Dürüstlük:** Ç.I.R.A.K. bilimsel bir tez ölçüm cihazıdır; ölçülemeyen hiçbir ağ parametresi (hız, fiziksel link, VLAN, DHCP) formülle tahmin edilmez veya simülasyon verisi gerçek sonuç gibi gösterilmez, açıkça `"Ölçülemedi / Bilinmiyor"` olarak raporlanır.
- **Akademik Dil ve Sürümleme:** Tüm metinler `docs/GLOSSARY.md` uyumlu akademik Türkçe ile yazılır; tez savunmasına kadar `0.x` hattında ilerlenir, savunma sonrası canlıya geçişte `v1.0.0` yayımlanır.
- **Sıfır İfşa (OPSEC) & Kampüs Güvenliği:** Açık depoda kurumsal IP, alan adı, SNMP dizgisi veya cihaz parmak izi bulunamaz; aktif port kapatma (`link-flap`) veya ağ geçidine UDP yükü gönderme gibi kesinti yaratabilecek davranışlar kapalı tutulur.
