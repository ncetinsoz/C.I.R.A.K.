# Proje Anlık Durum Panosu (STATUS)

**Mevcut Sürüm:** `v0.4.0` -> Hedef `v0.4.1` (Danışman Sunumu Öncesi Kararlı Saha Sürümü) | **Aktif Dalga:** `v0.4.1` Son Saha Kapanışı

## 1. Uzman Roller Anlık Durum Tablosu

| Rol | Durum | Son Güncelleme Özeti | `v0.4.1` Kapanış Görevi |
| :--- | :--- | :--- | :--- |
| `sec-audit` | Tamamlandı (Onaylı) | `docs/SECURITY_POLICY.md` yayımlandı; tüm katmanlarda sıfır OPSEC sızıntısı doğrulandı. | `v0.4.1` sonrası K.A.L.F.A. Faz 1 güvenlik incelemesi. |
| `net-backend` | Tamamlandı (`v0.4.1`) | Ham L2 `AF_PACKET` (`DHCPDISCOVER`/`DHCPINFORM`, RFC 1071), DMZ `iperf_server` önceliği, `ping -i 0.2`, kısa `Gi`/`Te`/`Fa` port özeti, RPi 4 ACT LED `PortBlinker`, 802.1X ve OPSEC temizliği tamamlandı. | Dalga 2 (K.A.L.F.A. istemcisi / ek teşhis) görevini bekliyor. |
| `touch-gui` | Tamamlandı (`v0.4.1`) | `AutoTest` üst özet rozet tutarlılığı (`6/6` yeşil vs `! UYARI İLE TAMAMLANDI`), tüm 6 kartta tek tip durum rozetleri (`✓ BAŞARILI`/`! UYARI`/`✗ BAŞARISIZ`/`- ATLANDI`), `Gi` port kısaltması, `Sorgu: ` temizliği + `wordWrap` ve `BottomBar` port kısaltması (`44/44` pytest) tamamlandı. | `v0.4.1` kapanışı sonrası Dalga 2 (K.A.L.F.A. gönderim rozeti) görevini bekliyor. |
| `sys-qa` | Aktif (`v0.4.1`) | `44/44` test ve izole `.venv` kurulumu aktif. | Sürümü `0.4.1` (`__init__.py` & `pyproject.toml`) yapma ve yeni L2 DHCP birim testlerini doğrulama. |
| `thesis-doc` | Tamamlandı (Dalga 1) | `docs/GLOSSARY.md`, `README.md` ve `docs/academic/danisman_sunum_ozeti.md` hazır. | Danışman görüşmesi sonrası tez bölümleri. |
| `kalfa-dss` | Tamamlandı (Faz 0) | `docs/API_CONTRACT.md` (`v0.4`) ve YBS Simon yarı otonom KDS modeli hazır. | `v0.4.1` kapanışı sonrası K.A.L.F.A. Faz 1 tasarım/kodlama başlangıcı. |

## 2. Sohbetler Arası Notlar (İşleyen Rol Kendi Satırını Siler)

- `[@sys-qa]` `v0.4.1` sürüm yükseltmesi: `cirak/__init__.py` ve `pyproject.toml` sürümünü `"0.4.1"` yap; `tests/` altında yeni ham L2 `AF_PACKET` DHCP çerçeve üretim/ayrıştırma ve `0.4.1` sürüm eşleşme testlerini doğrulayıp tüm `pytest` süitini geçir. (Kaynak: `orchestrator`)
- `[@net-backend]` Dalga 2 K.A.L.F.A. istemcisi için `docs/API_CONTRACT.md` (`schema_version: "0.4"`) üzerinde `TelemetryEnvelope`, 5 saha şeması (`autotest`, `rogue-dhcp`, `arp-conflict`, `snmp-summary`, `verify`), `policies/active` ve sakla-ve-ilet/OPSEC kuralları hazırlandı. (Kaynak: `kalfa-dss`)
- `[@kalfa-dss]` Faz 0 OPSEC/API şemaları onaylandı; Faz 1'de `docs/API_CONTRACT.md:44,108,142,153,188,280` dokümantasyon MAC örneklerini resmi RFC 7042 tekil yayın bloğu (`00:00:5e:00:53:xx`) ile hizala. (Kaynak: `sec-audit`)

## 3. Sabit Kararlar

- **Sıfır Tahmin / Akademik Dürüstlük:** Ç.I.R.A.K. bilimsel bir tez ölçüm cihazıdır; ölçülemeyen hiçbir ağ parametresi (hız, fiziksel link, VLAN, DHCP) formülle tahmin edilmez veya simülasyon verisi gerçek sonuç gibi gösterilmez, açıkça `"Ölçülemedi / Bilinmiyor"` olarak raporlanır.
- **Akademik Dil ve Sürümleme:** Tüm metinler `docs/GLOSSARY.md` uyumlu akademik Türkçe ile yazılır; tez savunmasına kadar `0.x` hattında ilerlenir, savunma sonrası canlıya geçişte `v1.0.0` yayımlanır.
- **Sıfır İfşa (OPSEC) & Kampüs Güvenliği:** Açık depoda kurumsal IP, alan adı, SNMP dizgisi veya cihaz parmak izi bulunamaz; aktif port kapatma (`link-flap`) veya ağ geçidine UDP yükü gönderme gibi kesinti yaratabilecek davranışlar kapalı tutulur.
