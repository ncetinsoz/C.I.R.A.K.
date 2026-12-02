# Uzman Not Defteri: `sec-audit` (Anlık Fotoğraf)

**Sahiplik Sınırı:** `docs/SECURITY_POLICY.md` *(ve tüm depoda salt-okunur OPSEC / güvenlik çapraz denetimi)*

## 1. Mevcut Güvenlik Mimarisi Özeti (`v0.4.0`)

- **Olumlu Mevcut Kontroller:**
  - `cirak/backend/settings_manager.py`: Komut enjeksiyonuna karşı `shell=False` kullanımı, sıkı IPv4/CIDR/VLAN/Unicast-MAC/hostname doğrulamaları ve ayar dosyasının `0600` izniyle kaydedilmesi.
  - `cirak/backend/lldp_cdp.py` & `install.sh`: `lldpd` servisinin `-r` (yalnızca pasif dinleme) modunda çalıştırılması; cihazın kampüs anahtarlarına kendi varlığını ilan etmemesi.
  - `install.sh`: Tam root yerine `cap_net_raw,cap_net_admin+eip` yetenek (capability) ataması.

## 2. Tespit Edilen Açık OPSEC ve Güvenlik Bulguları (Dalga 1 Önceliği)

GitHub üzerinde herkese açık depoda yapılan ilk statik taramada, kampüs ağı ve kullanılan donanımlar hakkında dışarıya bilgi sızdırabilecek aşağıdaki bulgular saptanmıştır:

1. **BULGU-01 (Yüksek — Kurumsal IP ve Alan Adı İfşası):**
   - `cirak/config.py:39-52`, `cirak/backend/settings_manager.py:6,37-40,276`, `cirak/backend/speed_test.py:4,52,81,134`, `cirak/backend/external_test.py:45,68`, `cirak/backend/arp_conflict.py:50-56`, `cirak/backend/snmp_client.py:517`, `cirak/backend/wifi_scanner.py:481`, `cirak/gui/dialogs/snmp_switch_dialog.py:59` ve `tests/test_settings.py`, `tests/test_wifi_scanner.py` dosyalarında gerçek kurumsal genel/iç IP adresleri ve alan adları sabit kodlanmıştır.
2. **BULGU-02 (Yüksek — Kurumsal Kimlik Doğrulama Profili İpuçları):**
   - `cirak/backend/wifi_scanner.py:493,500`, `cirak/gui/dialogs/wifi_connect_dialog.py:245,264,279,382` ve `tests/test_wifi_scanner.py:34` içinde kurumsal e-posta şablonu, iç sistem adı ve varsayılan EAP alt kimlik doğrulama profili açıkça belirtilmiştir.
3. **BULGU-03 (Orta — Ağ Cihazı Marka/Model/Yazılım Parmak İzi):**
   - `cirak/backend/lldp_cdp.py`, `cirak/backend/arp_conflict.py:56`, `tests/test_lldp_cdp.py:15,131,145`, `docs/cirak_ui_prototype.html` ve `docs/cirak_gui_tasarim_rehberi.md` içinde spesifik anahtar modelleri, yazılım sürüm dizgileri, OUI MAC örnekleri ve kat/kabin port adlandırma şablonları bulunmaktadır.
4. **BULGU-04 (Orta — Sudoers ve Depo Koruma Kuralları):**
   - `.gitignore` içinde saha paket kayıtları (`*.pcap*`) ve yerel profil/sertifika dosyaları henüz açıkça engellenmemiştir.
   - `install.sh:173` içindeki `NOPASSWD` listesinde `/usr/sbin/ip` gibi geniş yetkili ikililer yer almaktadır; en dar kapsam açısından gözden geçirilmelidir.
   - `snmp_switch_dialog.py:263` üzerinden girilen SNMP community dizgisinin `~/.config/cirak/settings.json` içinde saklanma biçimi ve ekran görüntüsü/log maskelemesi denetlenmelidir.

## 3. Denetim Çalışma Yöntemi

- `sec-audit` kod dosyalarını doğrudan düzenlemez; `docs/SECURITY_POLICY.md` standardını yayınlar, her dalga sonunda `rg` ve `git diff` ile çapraz sızıntı taraması yapar ve bulguları `docs/STATUS.md` -> **"Sohbetler Arası Notlar"** üzerinden ilgili rol sahibine (`net-backend`, `touch-gui`, `sys-qa`, `thesis-doc`, `kalfa-dss`) atar.
