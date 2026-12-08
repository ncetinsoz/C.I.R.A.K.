# Uzman Not Defteri: `touch-gui` (Anlık Fotoğraf)

**Sahiplik Sınırı:** `cirak/gui/*`, `assets/*`, `docs/DESIGN_SYSTEM.md`  
**Bağlı Kontratlar:** `docs/DESIGN_SYSTEM.md`, `docs/API_CONTRACT.md`, `docs/SECURITY_POLICY.md`

## 1. Mevcut Mimari ve Dalga 1 Durumu (`v0.4.0` -> `v0.4.1`)

- **800×480 Sıfır Taşma & Çift Tema Paritesi (`main_window.py`, `theme.py`):**
  - Sabit `800×480 px` (`TopBar` 40 px + `QStackedWidget` 398 px + `BottomBar` 42 px). Tüm 7 görünümde `minimumSizeHint() <= (800, 398)` ve Dark/Light 1:1 semantik durum paritesi offscreen Qt6 testleriyle doğrulandı.
  - Uzun ağ metinlerinin pencereyi genişletmemesi için `BottomBar`, `AutoTestStepCard`, `DiscoveryView` ve `SpeedTestView` dinamik etiketlerinde `QSizePolicy.Ignored` uygulandı.
- **OPSEC Temizliği ve Gizli Giriş Maskeleme:**
  - `settings_view.py`: `TouchKeypadDialog` (`mode="snmp"`) ön ayarları yalnızca `"public"` ile sınırlandı; `email`/`host`/`ip` ön ayarları RFC 5737/2606 (`ntp.example.org`, `192.0.2.x`, `@kurum.edu.tr`) ile güncellendi. `password` ve `snmp` modlarında sanal klavye girişi varsayılan `QLineEdit.Password` + `Göster`/`Gizle` düğmesiyle maskelendi.
  - `snmp_switch_dialog.py` & `rogue_dhcp_view.py`: Yedek IP `192.0.2.1` (RFC 5737) yapıldı; SNMP topluluk alanları `QLineEdit.Password` + `Göster`/`Gizle` ile korundu ve durum satırından açık topluluk yazdırılması kaldırıldı.
  - `wifi_connect_dialog.py`: Kurumsal kısaltmalar kaldırıldı (`kullanici@kurum.edu.tr`, `Kurumsal Hesap Parolası`, `EAP-TTLS`, `PAP`); RADIUS sertifika doğrulaması için `domain_suffix_match` alanı `WiFiScanner.connect_network(..., domain_suffix_match=...)` ve `wifi_domain_suffix` ayarına bağlandı.
  - `main_menu.py`, `speed_test_view.py`, `discovery_view.py`: Kurumsal ifadeler, `"paket-treni"` ve `192.168.1.` varsayılanı (`192.0.2.`) temizlendi; flaşör metni `ethtool -p` ile hizalandı.
- **HTML Enjeksiyon Koruması (`Qt.PlainText`) ve `0600` Raporlama:**
  - Ağdan gelen metinleri gösteren tüm dinamik `QLabel` bileşenlerinde `setTextFormat(Qt.PlainText)` zorunlu kılındı.
  - `autotest_view.py`: Raporlar `/tmp` yerine `~/.local/share/cirak/reports/` (`0700`) altında zaman damgalı ve `0600` (`O_CREAT | O_EXCL | O_NOFOLLOW`) izinli JSON dosyasına taşındı.
- **Dürüst Ölçüm Gösterimi:**
  - `rogue_dhcp_view.py`: `dhcp_responded=False` veya `is_rogue=None` durumunda `"✓ AĞ TEMİZ"` yerine `"YANIT YOK / ÖLÇÜLEMEDİ"` gösteriliyor; çoklu DHCP tekliflerinde yetkisiz sunucular (`offers[]` / `rogue_servers[]`) IP/MAC ile listeleniyor.
  - `speed_test_view.py`: İç ağ `0.0 Mbps` (`iPerf3 Hedefi Yok / Ölçülemedi`) sonucu bilgi rozeti ve RTT/erişilebilirlik verileriyle taşmadan sunuluyor; `< 1.0 ms` RTT/Jitter 2 ondalık basamakla (`0.42 ms`, `0.00 ms` dahil) gösteriliyor ve ölçülen iç ağ `iPerf3` hedefinde `res.host` alt başlıkta önceliklendiriliyor.
- **Canlı Saha Birleşik Yaması:**
  - `top_bar.py`: Açılışta `~/.config/cirak/settings.json` içindeki özel `profile_name` değeri `config.load_user_settings()` üzerinden okunuyor.
  - `main_window.py` & `autotest_view.py`: Ana menüden "Otomatik Test" kartına ilk girişte (`not _is_running and last_report is None`) `QTimer.singleShot(100, auto_start_if_needed)` ile test akıcı şekilde otomatik başlatılıyor.
  - `discovery_view.py`: Flaşör metni RPi 4 ACT LED ritim flaşörü ve kesintisiz `ethtool -p` ile hizalandı.
- **`v0.4.1` Ekran Cilası (`autotest_view.py`, `bottom_bar.py`):**
  - Üst özet rozeti: `WARNING` varken kehribar `! UYARI İLE TAMAMLANDI (X/6)`, `FAILED` varken kırmızı `✗ HATA İLE TAMAMLANDI (X/6)`, yalnızca `6/6` `PASSED` olduğunda yeşil `✓ TÜM TESTLER GEÇTİ (6/6)`.
  - Kart sağ üst rozetleri tüm 6 kartta tek tip (`✓ BAŞARILI`, `! UYARI`, `✗ BAŞARISIZ`, `- ATLANDI`).
  - `GigabitEthernet`->`Gi` kısaltması (`autotest_view.py`, `bottom_bar.py`), `Sorgu: ` önek temizliği ve `wordWrap=True` ile sağdan kesilme giderildi.

## 2. Doğrulama & Açık Öncelikler (Dalga 2)

- **Doğrulama:** `44/44` pytest + offscreen `800×480` Dark/Light & `v0.4.1` ekran cilası doğrulaması geçti.
- **Açık Maddeler:** Büyük görünümlerin (`settings_view.py`, `discovery_view.py`) modüler ayrıştırılması ve Dalga 2'de `AutoTestView`/`RogueDHCPView` için K.A.L.F.A. rapor gönderim durumu rozetinin eklenmesi.
