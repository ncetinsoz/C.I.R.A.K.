# Proje Anlık Durum Panosu (STATUS)

**Mevcut Sürüm:** `v0.4.0` -> Hedef `v0.4.1` (Danışman Sunumu Öncesi Arındırma & Doğruluk Sürümü) | **Aktif Dalga:** Dalga 1 Başladı

## 1. Uzman Roller Anlık Durum Tablosu

| Rol | Durum | Son Güncelleme Özeti | Dalga 1 Aktif Görevi |
| :--- | :--- | :--- | :--- |
| `sec-audit` | Tamamlandı (Politika + Denetim) | `docs/SECURITY_POLICY.md` yayımlandı; `net-backend`, `sys-qa` ve `kalfa-dss` Dalga 1 OPSEC/güvenlik denetiminden geçti; `touch-gui` ve `thesis-doc` açık bulguları raporlandı. | `touch-gui` ve `thesis-doc` birleşimi sonrası Dalga 1 nihai kapanış onayı bekleniyor. |
| `net-backend` | Tamamlandı (Dalga 1) | Sıfır-tahmin hız/link/VLAN, Rogue DHCP (`has_rogue`/`offers`/L2-ARP MAC), `ethtool -p`, 802.1X güvenliği ve tam OPSEC temizliği uygulandı. | Dalga 2 (K.A.L.F.A. istemcisi / ek teşhis) görevini bekliyor. |
| `touch-gui` | Aktif | Diyalog OPSEC izleri, SNMP ön ayarları, `QLabel` HTML yorumlama ve `/tmp` rapor yolu saptandı. | OPSEC/SNMP preset temizliği + `Qt.PlainText` zorlaması + Rogue DHCP ve dürüst hız testi arayüz uyumu. |
| `sys-qa` | Tamamlandı (Dalga 1) | `config.py` & `tests/*` RFC 5737/2606/7042 OPSEC arındırması, `install.sh` izole `.venv` `setcap` + `NOEXEC` dar `sudoers`, `pyproject.toml` `0.4.0`, `.gitignore` ve `net-backend` sıfır-tahmin davranışlarıyla uyumlu `44/44` `pytest` doğrulaması tamamlandı. | Dalga 1 kapanış / `sec-audit` çapraz denetimi tamamlandı (Onaylandı). |
| `thesis-doc` | Aktif | `README.md` içinde mevcut `v0.4.x` ile hedef tez mimarisi (K.A.L.F.A./CAM port tespiti) ayrımı netleştirilecek. | `docs/GLOSSARY.md` kurulumu, `README.md` kapsam/OPSEC revizyonu ve danışman sunumu mimari özeti. |
| `kalfa-dss` | Tamamlandı (Dalga 1 / Faz 0) | `docs/API_CONTRACT.md` (`v0.4`: 5 saha şeması + politika + OPSEC maskeleme) ve `docs/notes/kalfa-dss.md` (YBS Simon yarı otonom KDS matrisi, FastAPI+SQLite+HTMX yığını, 4 dikey faz) tamamlandı. | Danışman/Orkestratör Faz 1 kodlama onayını bekliyor. |

## 2. Sohbetler Arası Notlar (İşleyen Rol Kendi Satırını Siler)

- `[@touch-gui]` `snmp_switch_dialog.py:59`, `rogue_dhcp_view.py:61,118-120`, `settings_view.py:6,196-202,792`, `wifi_connect_dialog.py`, `speed_test_view.py:4,292-293,313`, `main_menu.py:68` ve `discovery_view.py:654` OPSEC/SNMP izlerini temizle; ağ metinlerinde `Qt.PlainText` zorla; `rogue_dhcp_view.py:431-457,517` sahte `"AĞ TEMİZ"` ve açık SNMP `community` gösterimini kaldır; `wifi_connect_dialog.py:416` `domain_suffix_match` bağla; `autotest_view.py:470` `/tmp` yolunu kullanıcı dizinine (`0700`/`0600`) taşı. (Kaynak: `sec-audit`)
- `[@touch-gui]` `WiFiScanner.connect_network(..., domain_suffix_match="")` opsiyonel parametresi ve `CirakSettings.wifi_domain_suffix` eklendi; `DHCPTest.run()` artık `details["offers"]`, `dhcp_responded: bool`, `is_rogue: Optional[bool]` ve `ExternalTest.run()` `internal_*`/`external_*` anahtarlarını döndürüyor. (Kaynak: `net-backend`)
- `[@thesis-doc]` `README.md` ve `docs/` altındaki prototip dosyalarında OPSEC temizliği yap; `README.md`'de aktif `v0.4.x` özellikleri ile tez kapsamında geliştirilecek K.A.L.F.A. / SNMP MAC-port eşleştirme hedeflerini dürüstçe ayır. (Kaynak: `orchestrator`)
- `[@thesis-doc]` `docs/cirak_ui_prototype.html:236-592` ve `docs/cirak_gui_tasarim_rehberi.md:56-57` içindeki anahtar modeli, kat/kabin kodu, `10.20.x.x` ve `.edu.tr` izlerini RFC 5737/2606/7042 ile değiştir; `README.md:33,66` `Port Blink` metnini kesintisiz `ethtool -p` davranışıyla uyumlu güncelle. (Kaynak: `sec-audit`)
- `[@thesis-doc]` Danışman tez teklifi için K.A.L.F.A. YBS yarı otonom KDS modeli (Simon döngüsü, `P1–P4` karar matrisi, `MTTA`/`MTTR` doğrulaması ve FastAPI+SQLite+HTMX yığını) `docs/notes/kalfa-dss.md` ve `docs/API_CONTRACT.md` içinde netleştirildi. (Kaynak: `kalfa-dss`)
- `[@net-backend]` Dalga 2 K.A.L.F.A. istemcisi için `docs/API_CONTRACT.md` (`schema_version: "0.4"`) üzerinde `TelemetryEnvelope`, 5 saha şeması (`autotest`, `rogue-dhcp`, `arp-conflict`, `snmp-summary`, `verify`), `policies/active` ve sakla-ve-ilet/OPSEC kuralları hazırlandı. (Kaynak: `kalfa-dss`)
- `[@net-backend]` Dalga 1 OPSEC/sıfır-tahmin/802.1X/`ethtool -p` denetimi onaylandı; Dalga 2'de `wifi_scanner.py:750` (`_connect_via_wpa_cli` yedeği) içinde `domain_suffix_match` doluysa `ca_cert` kök sertifika doğrulamasını da ekle. (Kaynak: `sec-audit`)
- `[@kalfa-dss]` Faz 0 OPSEC/API şemaları onaylandı; Faz 1'de `docs/API_CONTRACT.md:44,108,142,153,188,280` dokümantasyon MAC örneklerini resmi RFC 7042 tekil yayın bloğu (`00:00:5e:00:53:xx`) ile hizala. (Kaynak: `sec-audit`)

## 3. Sabit Kararlar

- **Sıfır Tahmin / Akademik Dürüstlük:** Ç.I.R.A.K. bilimsel bir tez ölçüm cihazıdır; ölçülemeyen hiçbir ağ parametresi (hız, fiziksel link, VLAN, DHCP) formülle tahmin edilmez veya simülasyon verisi gerçek sonuç gibi gösterilmez, açıkça `"Ölçülemedi / Bilinmiyor"` olarak raporlanır.
- **Akademik Dil ve Sürümleme:** Tüm metinler `docs/GLOSSARY.md` uyumlu akademik Türkçe ile yazılır; tez savunmasına kadar `0.x` hattında ilerlenir, savunma sonrası canlıya geçişte `v1.0.0` yayımlanır.
- **Sıfır İfşa (OPSEC) & Kampüs Güvenliği:** Açık depoda kurumsal IP, alan adı, SNMP dizgisi veya cihaz parmak izi bulunamaz; aktif port kapatma (`link-flap`) veya ağ geçidine UDP yükü gönderme gibi kesinti yaratabilecek davranışlar kapalı tutulur.
