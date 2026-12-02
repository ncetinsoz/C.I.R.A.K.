# Uzman Not Defteri: `touch-gui` (Anlık Fotoğraf)

**Sahiplik Sınırı:** `cirak/gui/*`, `assets/*`, `docs/DESIGN_SYSTEM.md`  
**Bağlı Kontratlar:** `docs/DESIGN_SYSTEM.md`, `docs/API_CONTRACT.md`

## 1. Mevcut Mimari Durum (`v0.4.0`)

- **Ana Pencere ve Yönlendirme (`cirak/gui/main_window.py` — 182 satır):**
  - Sabit `800×480 px` dokunmatik yerleşim (`Qt.WA_AcceptTouchEvents`).
  - 3 saniyelik `QTimer` ile canlı Ethernet taşıyıcı (carrier) ve IP telemetrisi yoklaması.
  - `QStackedWidget` üzerinde 8 görünüm: `BootScreen` (0), `MainMenuView` (1), `AutoTestView` (2), `DiscoveryView` (3), `RogueDHCPView` (4), `SpeedTestView` (5), `WiFiView` (6), `SettingsView` (7).
- **Sabit Çubuklar ve Bileşenler (`cirak/gui/components/`):**
  - `top_bar.py` (40 px): Logo, aktif profil adı, Ethernet/Wi-Fi durum ikonları, güç bilgisi, saat ve hızlı tema değiştirici.
  - `bottom_bar.py` (42 px): Son keşfedilen L2 anahtar/port/VLAN özeti ve aktif IP/CIDR göstergesi.
  - `menu_card.py` & `icons.py`: 2×3 ana menü için `240×156 px` yüksek dokunma hedefli endüstriyel kartlar ve vektörel ikon çizimleri.
- **Sayfa Görünümleri (`cirak/gui/views/`):**
  - `boot_screen.py` (109 satır): Tam ekran açılış animasyonu ve modül hazırlık çubuğu.
  - `main_menu.py` (108 satır): 6'lı ana menü (Otomatik Test, Ağ Keşfi, Yetkisiz DHCP, Hız Testi, Kablosuz Ağ, Ayarlar).
  - `autotest_view.py` (472 satır): 6 adımlı L1–L7 canlı ilerleme ve adım detay kartları.
  - `discovery_view.py` (691 satır): L2 anahtar/port/VLAN görünümü, Port LED flaşörü ve alt ağ ARP doluluk taraması.
  - `rogue_dhcp_view.py` (554 satır): 3 kartlı İleri Keşif / Yetkisiz DHCP avcısı, RFC 5227 ARP çakışma kontrolü ve SNMP geçişi.
  - `speed_test_view.py` (421 satır) & `wifi_view.py` (314 satır): Yerel/dış hız ölçümü ve kablosuz SSID/kanal analizi.
  - `settings_view.py` (1088 satır): Statik/DHCP IP, 802.1Q VLAN, özel MAC, NTP eşitleme, tema seçimi, sistem bilgisi ve güvenli kapatma/yeniden başlatma.
- **Dokunmatik Diyaloglar (`cirak/gui/dialogs/`):**
  - `wifi_connect_dialog.py` (454 satır): Entegre dokunmatik sanal klavyeli WPA2/WPA3 ve kurumsal 802.1X EAP bağlantı penceresi.
  - `snmp_switch_dialog.py` (365 satır): SNMPv2c anahtar port durumu (Açık/Boşta/Admin-Down filtreli) ve sıcaklık/CPU inceleme penceresi.
- **Tema ve Görsel Varlıklar:** `theme.py` (170 satır) çift tema QSS üreticisi; `assets/images/` altında karanlık/aydınlık logolar ve `800×480` Plymouth açılış görseli.

## 2. Bilinen Aksaklıklar ve Açık Öncelikler

1. **OPSEC Metin Arındırma (Kritik — Dalga 1):**
   - `snmp_switch_dialog.py:59` içindeki varsayılan gerçek kurum IP adresi kaldırılıp aktif ağ geçidi veya RFC 5737 örneği (`192.0.2.1`) kullanılmalı.
   - `wifi_connect_dialog.py:245,264,279,382` içindeki kuruma özgü alan adı ve kurumsal sistem kısaltmaları jenerik akademik ifadelerle (`kullanici@kurum.edu.tr`, `Kurumsal Hesap Parolası`) değiştirilmeli.
2. **Büyük Görünüm Bakımı:** `settings_view.py` (1088 satır) ve `discovery_view.py` (691 satır) oldukça büyümüş durumda; yeni özellik eklenirken alt bileşenlere ayrıştırılması `800×480` taşma riskini azaltacaktır.
3. **K.A.L.F.A. Rapor Gönderim Geri Bildirimi:** İlerleyen dalgalarda `AutoTestView` ve `RogueDHCPView` ekranlarına merkeze rapor iletim durumu rozeti eklenecek.
