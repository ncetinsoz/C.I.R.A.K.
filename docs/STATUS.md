# Proje Anlık Durum Panosu (STATUS)

**Mevcut Sürüm:** `v0.4.1` (Danışman Sunumu Öncesi Kararlı Saha Sürümü — `46/46` Test & OPSEC Onaylı) | **Aktif Dalga:** `v0.4.1` Tamamlandı ✓ -> Dalga 2 (K.A.L.F.A. Faz 1) Hazır

## 1. Uzman Roller Anlık Durum Tablosu

| Rol | Durum | Son Güncelleme Özeti | `v0.4.1` Kapanış Görevi |
| :--- | :--- | :--- | :--- |
| `sec-audit` | Tamamlandı (Onaylı) | `docs/SECURITY_POLICY.md` yayımlandı; tüm katmanlarda sıfır OPSEC sızıntısı doğrulandı. | `v0.4.1` sonrası K.A.L.F.A. Faz 1 güvenlik incelemesi. |
| `net-backend` | Tamamlandı (`v0.4.1`) | Ham L2 `AF_PACKET` (`DHCPDISCOVER`/`DHCPINFORM`, RFC 1071), DMZ `iperf_server` önceliği, `ping -i 0.2`, kısa `Gi`/`Te`/`Fa` port özeti, RPi 4 ACT LED `PortBlinker`, 802.1X ve OPSEC temizliği tamamlandı. | Dalga 2 (K.A.L.F.A. istemcisi / ek teşhis) görevini bekliyor. |
| `touch-gui` | Tamamlandı (`v0.4.1`) | `AutoTest` üst özet rozet tutarlılığı (`6/6` yeşil vs `! UYARI İLE TAMAMLANDI`), tüm 6 kartta tek tip durum rozetleri (`✓ BAŞARILI`/`! UYARI`/`✗ BAŞARISIZ`/`- ATLANDI`), `Gi` port kısaltması, `Sorgu: ` temizliği + `wordWrap` ve `BottomBar` port kısaltması (`44/44` pytest) tamamlandı. | `v0.4.1` kapanışı sonrası Dalga 2 (K.A.L.F.A. gönderim rozeti) görevini bekliyor. |
| `sys-qa` | Tamamlandı (`v0.4.1`) | `cirak/__init__.py` & `pyproject.toml` sürümü `0.4.1` yapıldı; ham L2 `AF_PACKET` (`DHCPDISCOVER`/`DHCPINFORM`, RFC 1071, 802.1Q VLAN) ve tüm `pytest` süiti (`46/46` geçti) doğrulandı. | Dalga 2 (K.A.L.F.A. entegrasyon ve sakla-ve-ilet testleri) görevini bekliyor. |
| `thesis-doc` | Tamamlandı (Dalga 1) | `docs/GLOSSARY.md`, `README.md` ve `docs/academic/danisman_sunum_ozeti.md` hazır. | Danışman görüşmesi sonrası tez bölümleri. |
| `kalfa-dss` | Tamamlandı (Faz 0) | `docs/API_CONTRACT.md` (`v0.4`) ve YBS Simon yarı otonom KDS modeli hazır. | `v0.4.1` kapanışı sonrası K.A.L.F.A. Faz 1 tasarım/kodlama başlangıcı. |

## 2. Sohbetler Arası Notlar (İşleyen Rol Kendi Satırını Siler)

- `[@thesis-doc]` Resmi tez teklif raporu kesinleşti: `docs/academic/danisman_sunum_ozeti.md` ve `GLOSSARY.md` içinden anket (`SUS`/`TAM`) ve `MTTD/MTTA/MTTR` süre ölçümü vurgularını çıkar; değerlendirmeyi TBAM senaryo tabanlı teknik doğrulama (yetkisiz DHCP tespiti, L2 iz sürme, üst bağlantı emniyet kilidi) ve TSM maliyet karşılaştırmasına hizala. (Kaynak: `orchestrator`)
- `[@kalfa-dss]` Faz 1'e geçerken teklif stratejisi gereği değerlendirme odağı `MTTA/MTTR` yerine TBAM senaryo doğruluğu ve Akıllı Emniyet Kilidi (`uplink` koruması + yarı otonom karar desteği) olacak; onaylı SSH port kapatma modülü arka planda Faz 2 opsiyonel yeteneği olarak kurgulanacak. (Kaynak: `orchestrator`)
- `[@net-backend]` Dalga 2 K.A.L.F.A. istemcisi için `docs/API_CONTRACT.md` (`schema_version: "0.4"`) üzerinde `TelemetryEnvelope`, 5 saha şeması (`autotest`, `rogue-dhcp`, `arp-conflict`, `snmp-summary`, `verify`), `policies/active` ve sakla-ve-ilet/OPSEC kuralları hazırlandı. (Kaynak: `kalfa-dss`)
- `[@kalfa-dss]` Faz 0 OPSEC/API şemaları onaylandı; Faz 1'de `docs/API_CONTRACT.md:44,108,142,153,188,280` dokümantasyon MAC örneklerini resmi RFC 7042 tekil yayın bloğu (`00:00:5e:00:53:xx`) ile hizala. (Kaynak: `sec-audit`)

## 3. Sabit Kararlar

- **TBAM Doğrulama Stratejisi:** Tez katkısı anket/ölçek veya `MTTD/MTTA/MTTR` kronometre ölçümleriyle değil; **TBAM (Peffers vd., 2007)** çerçevesinde yetkisiz DHCP yakalama, SNMP/L2 fiziksel port iz sürme, üst bağlantı korumalı **Akıllı Emniyet Kilidi** karar tutarlılığı ve Ç.I.R.A.K. işlevsel/TSM karşılaştırmasıyla doğrulanır.
- **Sıfır Tahmin / Akademik Dürüstlük:** Ç.I.R.A.K. bilimsel bir tez ölçüm cihazıdır; ölçülemeyen hiçbir ağ parametresi (hız, fiziksel link, VLAN, DHCP) formülle tahmin edilmez, açıkça `"Ölçülemedi / Bilinmiyor"` olarak raporlanır.
- **Akademik Dil ve Sürümleme:** Tüm metinler `docs/GLOSSARY.md` uyumlu akademik Türkçe ile yazılır; tez savunmasına kadar `0.x` hattında ilerlenir, savunma sonrası canlıya geçişte `v1.0.0` yayımlanır.
- **Sıfır İfşa (OPSEC) & Kampüs Güvenliği:** Açık depoda kurumsal IP, alan adı, SNMP dizgisi veya cihaz parmak izi bulunamaz; aktif port kapatma (`link-flap`) veya ağ geçidine UDP yükü gönderme gibi kesinti yaratabilecek davranışlar kapalı tutulur.
