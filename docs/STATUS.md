# Proje Anlık Durum Panosu (STATUS)

**Mevcut Sürüm:** `v0.4.0` (Dalga 1 Arındırma & Doğruluk Yaması Tamamlandı) | **Aktif Dalga:** Dalga 1 Tamamlandı ✓ (Canlı Saha Denemesine Hazır)

## 1. Uzman Roller Anlık Durum Tablosu

| Rol | Durum | Son Güncelleme Özeti | Sıradaki Odak (Dalga 2) |
| :--- | :--- | :--- | :--- |
| `sec-audit` | Tamamlandı (Dalga 1 Onaylı) | `docs/SECURITY_POLICY.md` yayımlandı; tüm katmanlarda (`cirak/`, `tests/`, `docs/`) sıfır OPSEC sızıntısı ve `44/44` test doğrulandı. | Saha denemesi sonrası Dalga 2 çapraz güvenlik denetimi. |
| `net-backend` | Tamamlandı (Dalga 1 + Saha Entegrasyonu) | Sıfır-tahmin ölçüm, Rogue DHCP, `ethtool -p`, 802.1X (`ca_cert`+`autoconnect=no`), `config.load_user_settings()` entegrasyonu, `settings.json` saha anahtarı koruması ve OPSEC temizliği tamamlandı. | Dalga 2 (K.A.L.F.A. istemcisi / ek teşhis) görevini bekliyor. |
| `touch-gui` | Tamamlandı (Dalga 1) | OPSEC/SNMP ön ayar temizliği, `TouchKeypadDialog` ve SNMP `Password` maskeleme, `Qt.PlainText` zorlaması, `0600` `~/.local/share/cirak/reports/`, `domain_suffix_match` bağı, dürüst Rogue DHCP/SpeedTest arayüzü ve `800×480` Dark/Light 1:1 sıfır taşma (`44/44` pytest) tamamlandı. | `sec-audit` Dalga 1 nihai çapraz denetimi ve Dalga 2 (K.A.L.F.A. gönderim rozeti) görevini bekliyor. |
| `sys-qa` | Tamamlandı (Dalga 1) | `config.py` & `tests/*` RFC 5737/2606/7042 OPSEC arındırması, `install.sh` izole `.venv` `setcap` + `NOEXEC` dar `sudoers`, `pyproject.toml` `0.4.0`, `.gitignore` ve `net-backend` sıfır-tahmin davranışlarıyla uyumlu `44/44` `pytest` doğrulaması tamamlandı. | Dalga 1 kapanış / `sec-audit` çapraz denetimi tamamlandı (Onaylandı). |
| `thesis-doc` | Tamamlandı (Dalga 1) | `docs/GLOSSARY.md`, `README.md` (`v0.4.x` / yol haritası ayrımı + `ethtool -p`), `docs/academic/danisman_sunum_ozeti.md` ve `cirak_ui_prototype.html` / `cirak_gui_tasarim_rehberi.md` OPSEC temizliği tamamlandı. | `sec-audit` Dalga 1 kapanış onayı / Dalga 2 tez bölümleri bekleniyor. |
| `kalfa-dss` | Tamamlandı (Dalga 1 / Faz 0) | `docs/API_CONTRACT.md` (`v0.4`: 5 saha şeması + politika + OPSEC maskeleme) ve `docs/notes/kalfa-dss.md` (YBS Simon yarı otonom KDS matrisi, FastAPI+SQLite+HTMX yığını, 4 dikey faz) tamamlandı. | Danışman/Orkestratör Faz 1 kodlama onayını bekliyor. |

## 2. Sohbetler Arası Notlar (İşleyen Rol Kendi Satırını Siler)

- `[@touch-gui]` Canlı cihaz bulgusu: `top_bar.py:251` açılışta sabit `config.DEFAULT_PROFILE` okuyor; `config.load_user_settings().get("profile_name", config.DEFAULT_PROFILE)` ile `~/.config/cirak/settings.json` içindeki özel profil adını göstermeli. (Kaynak: `orchestrator`)
- `[@net-backend]` Canlı cihaz bulgusu: `settings_manager.py:256-260` `apply_network_config()` içinde kullanıcı `settings.json`'da özel `profile_name` tanımlamışsa onu ezmemeli; ayrıca RPi 4 `bcmgenet` sürücüsü `ethtool -p` desteklemediği için `port_blinker.py` içine link-flap yaratmayan güvenli trafik/hız flaşör modu tasarlanmalı. (Kaynak: `orchestrator`)
- `[@net-backend]` Dalga 2 K.A.L.F.A. istemcisi için `docs/API_CONTRACT.md` (`schema_version: "0.4"`) üzerinde `TelemetryEnvelope`, 5 saha şeması (`autotest`, `rogue-dhcp`, `arp-conflict`, `snmp-summary`, `verify`), `policies/active` ve sakla-ve-ilet/OPSEC kuralları hazırlandı. (Kaynak: `kalfa-dss`)
- `[@kalfa-dss]` Faz 0 OPSEC/API şemaları onaylandı; Faz 1'de `docs/API_CONTRACT.md:44,108,142,153,188,280` dokümantasyon MAC örneklerini resmi RFC 7042 tekil yayın bloğu (`00:00:5e:00:53:xx`) ile hizala. (Kaynak: `sec-audit`)

## 3. Sabit Kararlar

- **Sıfır Tahmin / Akademik Dürüstlük:** Ç.I.R.A.K. bilimsel bir tez ölçüm cihazıdır; ölçülemeyen hiçbir ağ parametresi (hız, fiziksel link, VLAN, DHCP) formülle tahmin edilmez veya simülasyon verisi gerçek sonuç gibi gösterilmez, açıkça `"Ölçülemedi / Bilinmiyor"` olarak raporlanır.
- **Akademik Dil ve Sürümleme:** Tüm metinler `docs/GLOSSARY.md` uyumlu akademik Türkçe ile yazılır; tez savunmasına kadar `0.x` hattında ilerlenir, savunma sonrası canlıya geçişte `v1.0.0` yayımlanır.
- **Sıfır İfşa (OPSEC) & Kampüs Güvenliği:** Açık depoda kurumsal IP, alan adı, SNMP dizgisi veya cihaz parmak izi bulunamaz; aktif port kapatma (`link-flap`) veya ağ geçidine UDP yükü gönderme gibi kesinti yaratabilecek davranışlar kapalı tutulur.
