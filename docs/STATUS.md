# Proje Anlık Durum Panosu (STATUS)

**Mevcut Sürüm:** `v0.4.0` -> Hedef `v0.4.1` (Danışman Sunumu Öncesi Kararlı Saha Sürümü) | **Aktif Dalga:** `v0.4.1` Son Saha Kapanışı

## 1. Uzman Roller Anlık Durum Tablosu

| Rol | Durum | Son Güncelleme Özeti | `v0.4.1` Kapanış Görevi |
| :--- | :--- | :--- | :--- |
| `sec-audit` | Tamamlandı (Onaylı) | `docs/SECURITY_POLICY.md` yayımlandı; tüm katmanlarda sıfır OPSEC sızıntısı doğrulandı. | `v0.4.1` sonrası K.A.L.F.A. Faz 1 güvenlik incelemesi. |
| `net-backend` | Tamamlandı (`v0.4.1`) | Ham L2 `AF_PACKET` (`DHCPDISCOVER`/`DHCPINFORM`, RFC 1071), DMZ `iperf_server` önceliği, `ping -i 0.2`, kısa `Gi`/`Te`/`Fa` port özeti, RPi 4 ACT LED `PortBlinker`, 802.1X ve OPSEC temizliği tamamlandı. | Dalga 2 (K.A.L.F.A. istemcisi / ek teşhis) görevini bekliyor. |
| `touch-gui` | Aktif (`v0.4.1`) | Canlı `800×480` fotoğrafta `AutoTest` rozet/metin taşmaları (`GigabitEthernet`, DNS IP sonu, `3069 ms` rozeti) saptandı. | `AutoTestView` rozet tutarlılığı (`6/6` vs `UYARI`), arayüz port kısaltması (`Gi1/0/29`) ve metin sığdırma cilası. |
| `sys-qa` | Aktif (`v0.4.1`) | `44/44` test ve izole `.venv` kurulumu aktif. | Sürümü `0.4.1` (`__init__.py` & `pyproject.toml`) yapma ve yeni L2 DHCP birim testlerini doğrulama. |
| `thesis-doc` | Tamamlandı (Dalga 1) | `docs/GLOSSARY.md`, `README.md` ve `docs/academic/danisman_sunum_ozeti.md` hazır. | Danışman görüşmesi sonrası tez bölümleri. |
| `kalfa-dss` | Tamamlandı (Faz 0) | `docs/API_CONTRACT.md` (`v0.4`) ve YBS Simon yarı otonom KDS modeli hazır. | `v0.4.1` kapanışı sonrası K.A.L.F.A. Faz 1 tasarım/kodlama başlangıcı. |

## 2. Sohbetler Arası Notlar (İşleyen Rol Kendi Satırını Siler)

- `[@touch-gui]` `v0.4.1` ekran cilası (`autotest_view.py`): (1) En az bir adımda `WARNING` varken üst rozette yeşil `"✓ TÜM TESTLER GEÇTİ (5/6)"` yerine kehribar `"! UYARI İLE TAMAMLANDI (5/6)"` göster; (2) Adım kartlarının sağ üst rozetlerinde duvar saati komut süresi (`3069 ms`, `638 ms`) yerine tüm 6 kartta tutarlı durum etiketi (`✓ BAŞARILI`, `! UYARI`, `✗ HATA`) göster; (3) Kart 2 (`Port: Gi1/0/29 | VLAN: 1`) ve Kart 5 (`alan_adı -> IP`) satırlarının sağdan kesilmemesi için metin formatını sıkılaştır. (Kaynak: `orchestrator`)
- `[@sys-qa]` `v0.4.1` sürüm yükseltmesi: `cirak/__init__.py` ve `pyproject.toml` sürümünü `"0.4.1"` yap; `tests/` altında yeni ham L2 `AF_PACKET` DHCP çerçeve üretim/ayrıştırma ve `0.4.1` sürüm eşleşme testlerini doğrulayıp tüm `pytest` süitini geçir. (Kaynak: `orchestrator`)
- `[@net-backend]` Dalga 2 K.A.L.F.A. istemcisi için `docs/API_CONTRACT.md` (`schema_version: "0.4"`) üzerinde `TelemetryEnvelope`, 5 saha şeması (`autotest`, `rogue-dhcp`, `arp-conflict`, `snmp-summary`, `verify`), `policies/active` ve sakla-ve-ilet/OPSEC kuralları hazırlandı. (Kaynak: `kalfa-dss`)
- `[@kalfa-dss]` Faz 0 OPSEC/API şemaları onaylandı; Faz 1'de `docs/API_CONTRACT.md:44,108,142,153,188,280` dokümantasyon MAC örneklerini resmi RFC 7042 tekil yayın bloğu (`00:00:5e:00:53:xx`) ile hizala. (Kaynak: `sec-audit`)

## 3. Sabit Kararlar

- **Sıfır Tahmin / Akademik Dürüstlük:** Ç.I.R.A.K. bilimsel bir tez ölçüm cihazıdır; ölçülemeyen hiçbir ağ parametresi (hız, fiziksel link, VLAN, DHCP) formülle tahmin edilmez veya simülasyon verisi gerçek sonuç gibi gösterilmez, açıkça `"Ölçülemedi / Bilinmiyor"` olarak raporlanır.
- **Akademik Dil ve Sürümleme:** Tüm metinler `docs/GLOSSARY.md` uyumlu akademik Türkçe ile yazılır; tez savunmasına kadar `0.x` hattında ilerlenir, savunma sonrası canlıya geçişte `v1.0.0` yayımlanır.
- **Sıfır İfşa (OPSEC) & Kampüs Güvenliği:** Açık depoda kurumsal IP, alan adı, SNMP dizgisi veya cihaz parmak izi bulunamaz; aktif port kapatma (`link-flap`) veya ağ geçidine UDP yükü gönderme gibi kesinti yaratabilecek davranışlar kapalı tutulur.
