# Proje Anlık Durum Panosu (STATUS)

**Mevcut Sürüm:** `v0.4.0` -> Hedef `v0.4.1` (Danışman Sunumu Öncesi Arındırma & Doğruluk Sürümü) | **Aktif Dalga:** Dalga 1 Başladı

## 1. Uzman Roller Anlık Durum Tablosu

| Rol | Durum | Son Güncelleme Özeti | Dalga 1 Aktif Görevi |
| :--- | :--- | :--- | :--- |
| `sec-audit` | Aktif | Kod ve bağımsız denetim bulguları doğrulandı (OPSEC, 802.1X EAP, sudoers/setcap, HTML kaçışı). | `docs/SECURITY_POLICY.md` yazımı ve Dalga 1 kapanışında tüm depoda sızıntı/güvenlik çapraz denetimi. |
| `net-backend` | Tamamlandı (Dalga 1) | Sıfır-tahmin hız/link/VLAN, Rogue DHCP (`has_rogue`/`offers`/L2-ARP MAC), `ethtool -p`, 802.1X güvenliği ve tam OPSEC temizliği uygulandı. | Dalga 2 (K.A.L.F.A. istemcisi / ek teşhis) görevini bekliyor. |
| `touch-gui` | Aktif | Diyalog OPSEC izleri, SNMP ön ayarları, `QLabel` HTML yorumlama ve `/tmp` rapor yolu saptandı. | OPSEC/SNMP preset temizliği + `Qt.PlainText` zorlaması + Rogue DHCP ve dürüst hız testi arayüz uyumu. |
| `sys-qa` | Aktif | `config.py`/`tests` OPSEC izleri, `install.sh` geniş `sudoers`/`setcap` yetkileri ve sürüm farkı saptandı. | `config.py` & `tests` OPSEC temizliği, `install.sh` yetki daraltma, `.gitignore` ve gerçekçi birim testleri. |
| `thesis-doc` | Aktif | `README.md` içinde mevcut `v0.4.x` ile hedef tez mimarisi (K.A.L.F.A./CAM port tespiti) ayrımı netleştirilecek. | `docs/GLOSSARY.md` kurulumu, `README.md` kapsam/OPSEC revizyonu ve danışman sunumu mimari özeti. |
| `kalfa-dss` | Aktif | Kavramsal aşamada; `docs/API_CONTRACT.md` ön taslağı hazır. | Danışman teklifi için K.A.L.F.A. yarı otonom KDS Faz 0 mimari ve karar modeli taslağının netleştirilmesi. |

## 2. Sohbetler Arası Notlar (İşleyen Rol Kendi Satırını Siler)

- `[@touch-gui]` `settings_view.py:198` kurumsal SNMP ön ayarlarını, `snmp_switch_dialog.py:59` ve `wifi_connect_dialog.py` kurumsal metinlerini temizle; ağdan gelen metinlerde `Qt.PlainText` kullan; `/tmp` rapor yolunu kullanıcı dizinine taşı; `rogue_dhcp_view.py` hata/boş yanıt durumunu `"AĞ TEMİZ"` gösterme. (Kaynak: `sec-audit`)
- `[@touch-gui]` `WiFiScanner.connect_network(..., domain_suffix_match="")` opsiyonel parametresi ve `CirakSettings.wifi_domain_suffix` eklendi; `DHCPTest.run()` artık `details["offers"]`, `dhcp_responded: bool`, `is_rogue: Optional[bool]` ve `ExternalTest.run()` `internal_*`/`external_*` anahtarlarını döndürüyor. (Kaynak: `net-backend`)
- `[@sys-qa]` `config.py` ve `tests/*` OPSEC izlerini RFC 5737/2606 ile değiştir; `install.sh:161-175` sistem Python `setcap` ve `ip`/`timedatectl` sudoers yetkilerini daralt; `pyproject.toml` sürümünü `0.4.0` yap; `.gitignore` güncelle. (Kaynak: `sec-audit`)
- `[@sys-qa]` `SpeedTestEngine` (iPerf3/gerçek akış yoksa `0.0 Mbps` + `"Ölçülemedi (iPerf3 Hedefi Yok)"`), `IPerfRunner` (`success: False` hata dönüşü), `PhysicalLinkTest` (`speed == 0` -> `WARNING`), `DHCPTest` (`has_rogue`/`offers`/`server_mac="Bilinmiyor"`) ve `WiFiScanner` (`passwd-file`/`stdin` parola gizliliği) birim testlerini yeni davranışlarla hizala. (Kaynak: `net-backend`)
- `[@thesis-doc]` `README.md` ve `docs/` altındaki prototip dosyalarında OPSEC temizliği yap; `README.md`'de aktif `v0.4.x` özellikleri ile tez kapsamında geliştirilecek K.A.L.F.A. / SNMP MAC-port eşleştirme hedeflerini dürüstçe ayır. (Kaynak: `orchestrator`)

## 3. Sabit Kararlar

- **Sıfır Tahmin / Akademik Dürüstlük:** Ç.I.R.A.K. bilimsel bir tez ölçüm cihazıdır; ölçülemeyen hiçbir ağ parametresi (hız, fiziksel link, VLAN, DHCP) formülle tahmin edilmez veya simülasyon verisi gerçek sonuç gibi gösterilmez, açıkça `"Ölçülemedi / Bilinmiyor"` olarak raporlanır.
- **Akademik Dil ve Sürümleme:** Tüm metinler `docs/GLOSSARY.md` uyumlu akademik Türkçe ile yazılır; tez savunmasına kadar `0.x` hattında ilerlenir, savunma sonrası canlıya geçişte `v1.0.0` yayımlanır.
- **Sıfır İfşa (OPSEC) & Kampüs Güvenliği:** Açık depoda kurumsal IP, alan adı, SNMP dizgisi veya cihaz parmak izi bulunamaz; aktif port kapatma (`link-flap`) veya ağ geçidine UDP yükü gönderme gibi kesinti yaratabilecek davranışlar kapalı tutulur.
