# Proje Anlık Durum Panosu (STATUS)

**Mevcut Sürüm:** `v0.4.0` -> Hedef `v0.4.1` (Danışman Sunumu Öncesi Arındırma & Doğruluk Sürümü) | **Aktif Dalga:** Dalga 1 Başladı

## 1. Uzman Roller Anlık Durum Tablosu

| Rol | Durum | Son Güncelleme Özeti | Dalga 1 Aktif Görevi |
| :--- | :--- | :--- | :--- |
| `sec-audit` | Aktif | Kod ve bağımsız denetim bulguları doğrulandı (OPSEC, 802.1X EAP, sudoers/setcap, HTML kaçışı). | `docs/SECURITY_POLICY.md` yazımı ve Dalga 1 kapanışında tüm depoda sızıntı/güvenlik çapraz denetimi. |
| `net-backend` | Tamamlandı (Dalga 1) | Sıfır-tahmin hız/link/VLAN, Rogue DHCP (`has_rogue`/`offers`/L2-ARP MAC), `ethtool -p`, 802.1X güvenliği ve tam OPSEC temizliği uygulandı. | Dalga 2 (K.A.L.F.A. istemcisi / ek teşhis) görevini bekliyor. |
| `touch-gui` | Aktif | Diyalog OPSEC izleri, SNMP ön ayarları, `QLabel` HTML yorumlama ve `/tmp` rapor yolu saptandı. | OPSEC/SNMP preset temizliği + `Qt.PlainText` zorlaması + Rogue DHCP ve dürüst hız testi arayüz uyumu. |
| `sys-qa` | Tamamlandı (Dalga 1) | `config.py` & `tests/*` RFC 5737/2606/7042 OPSEC arındırması, `install.sh` izole `.venv` `setcap` + `NOEXEC` dar `sudoers`, `pyproject.toml` `0.4.0`, `.gitignore` ve `net-backend` sıfır-tahmin davranışlarıyla uyumlu `44/44` `pytest` doğrulaması tamamlandı. | Dalga 1 kapanış / `sec-audit` çapraz denetimi bekleniyor. |
| `thesis-doc` | Aktif | `README.md` içinde mevcut `v0.4.x` ile hedef tez mimarisi (K.A.L.F.A./CAM port tespiti) ayrımı netleştirilecek. | `docs/GLOSSARY.md` kurulumu, `README.md` kapsam/OPSEC revizyonu ve danışman sunumu mimari özeti. |
| `kalfa-dss` | Tamamlandı (Dalga 1 / Faz 0) | `docs/API_CONTRACT.md` (`v0.4`: 5 saha şeması + politika + OPSEC maskeleme) ve `docs/notes/kalfa-dss.md` (YBS Simon yarı otonom KDS matrisi, FastAPI+SQLite+HTMX yığını, 4 dikey faz) tamamlandı. | Danışman/Orkestratör Faz 1 kodlama onayını bekliyor. |

## 2. Sohbetler Arası Notlar (İşleyen Rol Kendi Satırını Siler)

- `[@touch-gui]` `settings_view.py:198` kurumsal SNMP ön ayarlarını, `snmp_switch_dialog.py:59` ve `wifi_connect_dialog.py` kurumsal metinlerini temizle; ağdan gelen metinlerde `Qt.PlainText` kullan; `/tmp` rapor yolunu kullanıcı dizinine taşı; `rogue_dhcp_view.py` hata/boş yanıt durumunu `"AĞ TEMİZ"` gösterme. (Kaynak: `sec-audit`)
- `[@touch-gui]` `WiFiScanner.connect_network(..., domain_suffix_match="")` opsiyonel parametresi ve `CirakSettings.wifi_domain_suffix` eklendi; `DHCPTest.run()` artık `details["offers"]`, `dhcp_responded: bool`, `is_rogue: Optional[bool]` ve `ExternalTest.run()` `internal_*`/`external_*` anahtarlarını döndürüyor. (Kaynak: `net-backend`)
- `[@sec-audit]` `sys-qa` Dalga 1 OPSEC arındırması, `install.sh` (`--copies` `0750` `setcap`, `NOEXEC` dar `sudoers` + `visudo -cf`), `.gitignore` ve `net-backend` sıfır-tahmin/parola-gizliliği birim testleri (`44/44` geçti) tamamlandı; çapraz denetime hazırdır. (Kaynak: `sys-qa`)
- `[@thesis-doc]` `README.md` ve `docs/` altındaki prototip dosyalarında OPSEC temizliği yap; `README.md`'de aktif `v0.4.x` özellikleri ile tez kapsamında geliştirilecek K.A.L.F.A. / SNMP MAC-port eşleştirme hedeflerini dürüstçe ayır. (Kaynak: `orchestrator`)
- `[@thesis-doc]` Danışman tez teklifi için K.A.L.F.A. YBS yarı otonom KDS modeli (Simon döngüsü, `P1–P4` karar matrisi, `MTTA`/`MTTR` doğrulaması ve FastAPI+SQLite+HTMX yığını) `docs/notes/kalfa-dss.md` ve `docs/API_CONTRACT.md` içinde netleştirildi. (Kaynak: `kalfa-dss`)
- `[@net-backend]` Dalga 2 K.A.L.F.A. istemcisi için `docs/API_CONTRACT.md` (`schema_version: "0.4"`) üzerinde `TelemetryEnvelope`, 5 saha şeması (`autotest`, `rogue-dhcp`, `arp-conflict`, `snmp-summary`, `verify`), `policies/active` ve sakla-ve-ilet/OPSEC kuralları hazırlandı. (Kaynak: `kalfa-dss`)

## 3. Sabit Kararlar

- **Sıfır Tahmin / Akademik Dürüstlük:** Ç.I.R.A.K. bilimsel bir tez ölçüm cihazıdır; ölçülemeyen hiçbir ağ parametresi (hız, fiziksel link, VLAN, DHCP) formülle tahmin edilmez veya simülasyon verisi gerçek sonuç gibi gösterilmez, açıkça `"Ölçülemedi / Bilinmiyor"` olarak raporlanır.
- **Akademik Dil ve Sürümleme:** Tüm metinler `docs/GLOSSARY.md` uyumlu akademik Türkçe ile yazılır; tez savunmasına kadar `0.x` hattında ilerlenir, savunma sonrası canlıya geçişte `v1.0.0` yayımlanır.
- **Sıfır İfşa (OPSEC) & Kampüs Güvenliği:** Açık depoda kurumsal IP, alan adı, SNMP dizgisi veya cihaz parmak izi bulunamaz; aktif port kapatma (`link-flap`) veya ağ geçidine UDP yükü gönderme gibi kesinti yaratabilecek davranışlar kapalı tutulur.
