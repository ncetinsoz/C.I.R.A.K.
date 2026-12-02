# Proje Anlık Durum Panosu (STATUS)

**Mevcut Sürüm:** `v0.4.0` -> Hedef `v0.4.1` (Danışman Sunumu Öncesi Arındırma & Doğruluk Sürümü) | **Aktif Dalga:** Dalga 1 Başladı

## 1. Uzman Roller Anlık Durum Tablosu

| Rol | Durum | Son Güncelleme Özeti | Dalga 1 Aktif Görevi |
| :--- | :--- | :--- | :--- |
| `sec-audit` | Aktif | Kod ve bağımsız denetim bulguları doğrulandı (OPSEC, 802.1X EAP, sudoers/setcap, HTML kaçışı). | `docs/SECURITY_POLICY.md` yazımı ve Dalga 1 kapanışında tüm depoda sızıntı/güvenlik çapraz denetimi. |
| `net-backend` | Aktif | Hız testindeki sentetik hesaplama, `iperf` sahte dönüşü ve Rogue DHCP `offers[0]`/`chaddr` hataları saptandı. | OPSEC temizliği + tahmini hız/link/VLAN varsayımlarının kaldırılması + Rogue DHCP & 802.1X düzeltmeleri. |
| `touch-gui` | Aktif | Diyalog OPSEC izleri, SNMP ön ayarları, `QLabel` HTML yorumlama ve `/tmp` rapor yolu saptandı. | OPSEC/SNMP preset temizliği + `Qt.PlainText` zorlaması + Rogue DHCP ve dürüst hız testi arayüz uyumu. |
| `sys-qa` | Aktif | `config.py`/`tests` OPSEC izleri, `install.sh` geniş `sudoers`/`setcap` yetkileri ve sürüm farkı saptandı. | `config.py` & `tests` OPSEC temizliği, `install.sh` yetki daraltma, `.gitignore` ve gerçekçi birim testleri. |
| `thesis-doc` | Aktif | `README.md` içinde mevcut `v0.4.x` ile hedef tez mimarisi (K.A.L.F.A./CAM port tespiti) ayrımı netleştirilecek. | `docs/GLOSSARY.md` kurulumu, `README.md` kapsam/OPSEC revizyonu ve danışman sunumu mimari özeti. |
| `kalfa-dss` | Aktif | Kavramsal aşamada; `docs/API_CONTRACT.md` ön taslağı hazır. | Danışman teklifi için K.A.L.F.A. yarı otonom KDS Faz 0 mimari ve karar modeli taslağının netleştirilmesi. |

## 2. Sohbetler Arası Notlar (İşleyen Rol Kendi Satırını Siler)

- `[@net-backend]` `speed_test.py:183-237` UDP/formül tahminini ve `iperf_runner.py:51` sahte `942.5` dönüşünü kaldır; gerçek ölçülemeyen durumda `0.0` / `"Ölçülemedi"` dön. (Kaynak: `orchestrator`)
- `[@net-backend]` `dhcp.py:67` `primary.is_rogue` yerine `has_rogue` ve tüm teklifleri döndür; `dhcp.py:208` `chaddr` yerine gerçek L2/ARP sunucu MAC adresini çöz; `port_blinker.py:88` `ethtool -r` link-flap riskini kapat. (Kaynak: `orchestrator`)
- `[@net-backend]` `wifi_scanner.py:563-575` 802.1X bağlantısında `autoconnect no`, sunucu alan adı doğrulaması ve `ps` parola gizliliğini sağla; `physical_link.py:55` ve `network_detector.py:780` uydurma `1000M`/`VLAN 1` atamalarını kaldır; tüm kurumsal IP/alan adlarını temizle. (Kaynak: `sec-audit`)
- `[@touch-gui]` `settings_view.py:198` kurumsal SNMP ön ayarlarını, `snmp_switch_dialog.py:59` ve `wifi_connect_dialog.py` kurumsal metinlerini temizle; ağdan gelen metinlerde `Qt.PlainText` kullan; `/tmp` rapor yolunu kullanıcı dizinine taşı; `rogue_dhcp_view.py` hata/boş yanıt durumunu `"AĞ TEMİZ"` gösterme. (Kaynak: `sec-audit`)
- `[@sys-qa]` `config.py` ve `tests/*` OPSEC izlerini RFC 5737/2606 ile değiştir; `install.sh:161-175` sistem Python `setcap` ve `ip`/`timedatectl` sudoers yetkilerini daralt; `pyproject.toml` sürümünü `0.4.0` yap; `.gitignore` güncelle. (Kaynak: `sec-audit`)
- `[@thesis-doc]` `README.md` ve `docs/` altındaki prototip dosyalarında OPSEC temizliği yap; `README.md`'de aktif `v0.4.x` özellikleri ile tez kapsamında geliştirilecek K.A.L.F.A. / SNMP MAC-port eşleştirme hedeflerini dürüstçe ayır. (Kaynak: `orchestrator`)

## 3. Sabit Kararlar

- **Sıfır Tahmin / Akademik Dürüstlük:** Ç.I.R.A.K. bilimsel bir tez ölçüm cihazıdır; ölçülemeyen hiçbir ağ parametresi (hız, fiziksel link, VLAN, DHCP) formülle tahmin edilmez veya simülasyon verisi gerçek sonuç gibi gösterilmez, açıkça `"Ölçülemedi / Bilinmiyor"` olarak raporlanır.
- **Akademik Dil ve Sürümleme:** Tüm metinler `docs/GLOSSARY.md` uyumlu akademik Türkçe ile yazılır; tez savunmasına kadar `0.x` hattında ilerlenir, savunma sonrası canlıya geçişte `v1.0.0` yayımlanır.
- **Sıfır İfşa (OPSEC) & Kampüs Güvenliği:** Açık depoda kurumsal IP, alan adı, SNMP dizgisi veya cihaz parmak izi bulunamaz; aktif port kapatma (`link-flap`) veya ağ geçidine UDP yükü gönderme gibi kesinti yaratabilecek davranışlar kapalı tutulur.
