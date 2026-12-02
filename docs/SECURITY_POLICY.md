# Siber Güvenlik, OPSEC (Sıfır İfşa) ve Saha Çalışma Politikası

Bu belge; Yönetim Bilişim Sistemleri (YBS) Yüksek Lisans Tezi kapsamında geliştirilen saha ağ analiz el terminali **Ç.I.R.A.K.** ile merkezi yarı otonom karar destek sistemi **K.A.L.F.A.**'nın açık kaynak kod tabanında, kampüs ağı saha denemelerinde ve akademik yayın süreçlerinde uyulması zorunlu siber güvenlik, operasyonel güvenlik (**OPSEC**) ve ağa zarar vermeme kurallarını tanımlar.

---

## 1. Sıfır İfşa (Zero-Disclosure OPSEC) ve Akademik Dürüstlük İlkeleri

1. **Kurumsal Altyapı Gizliliği:** Açık kaynak depoda, commit geçmişinde, test verilerinde, arayüz varsayılanlarında, ekran görüntülerinde, ajan not defterlerinde (`docs/notes/*.md`) ve güvenlik raporlarında hiçbir gerçek kurumsal genel/iç IPv4 veya IPv6 adresi, kurumsal alan adı/alt alan adı, e-posta şablonu, iç bilgi sistemi adı, kablosuz ağ profil kısaltması veya bina/kat/kabin/port etiketi yer alamaz.
2. **Donanım ve Yazılım Parmak İzi Yasağı:** Kod içi varsayılanlarda, simülasyon çıktılarında ve dokümantasyon/prototip dosyalarında kampüs omurgasında kullanılan gerçek anahtar (switch) veya yönlendirici marka-model kodları, işletim sistemi (`IOS` / `firmware`) sürüm dizgileri ve gerçek cihaz MAC/OUI adresleri paylaşılamaz.
3. **Sıfır Tahmin (Zero-Estimation) Kuralı:** Ç.I.R.A.K. bilimsel bir ölçüm cihazıdır. Gerçek donanım veya ağ üzerinden doğrulanamayan hiçbir parametre (bant genişliği, fiziksel hat hızı, VLAN kimliği, yanıt alınamayan aktif DHCP veya SNMP sorgusu) matematiksel formülle tahmin edilemez ya da yanıltıcı biçimde `"Ağ Temiz"` / `"PASSED"` olarak gösterilemez; açıkça `"Ölçülemedi / Bilinmiyor"` (`null`, `WARNING` veya `SKIPPED`) olarak raporlanır.

---

## 2. Zorunlu Sentetik Test ve Dokümantasyon Veri Standartları

Kaynak kod varsayılanları, simülasyon modları (`simulate=True`), birim testleri (`tests/*`), API şema örnekleri (`docs/API_CONTRACT.md`) ve arayüz prototiplerinde yalnızca aşağıdaki uluslararası standartlara uygun sentetik değerler kullanılır:

| Veri Türü | Zorunlu Standart | İzin Verilen Sentetik Değer Uzayı | Yasaklı Örnekler |
| :--- | :--- | :--- | :--- |
| **IPv4 Adresleri ve Alt Ağlar** | **RFC 5737** | `192.0.2.0/24` (`TEST-NET-1`), `198.51.100.0/24` (`TEST-NET-2`), `203.0.113.0/24` (`TEST-NET-3`) | Gerçek genel IP blokları ve iç topolojiyi ele verebilecek `10.x.x.x`, `172.16-31.x.x`, `192.168.x.x` kurumsal alt ağları |
| **Alan Adları ve URL Hedefleri** | **RFC 2606 / RFC 6761** | `.example`, `.invalid`, `.test` uzantıları ile `example.com`, `example.net`, `example.org`, `example.edu` (örn. `ntp.campus.example`, `intranet.example.edu`) | Gerçek üniversite/kurum alan adları, iç portal adresleri ve kurumsal NTP/RADIUS sunucu adları |
| **MAC (EUI-48) Adresleri** | **RFC 7042** | Tekil yayın (unicast): `00:00:5e:00:53:00` – `00:00:5e:00:53:ff`; Çoklu yayın: `01:00:5e:90:10:00` – `01:00:5e:90:10:ff` (Aktif DHCP keşfinde yerel yönetimli `x2:xx:xx:xx:xx:xx`) | Kampüs ağ geçitlerine, anahtarlarına veya erişim noktalarına ait gerçek donanım MAC adresleri |
| **Cihaz, Port ve Kabin Etiketleri** | **Jenerik Akademik Şablon** | `SW-ACCESS-01`, `access-sw-01.campus.example`, `Generic L2/L3 Managed Switch`, `NOS 1.0`, `Port-1/0/1`, `PORT-12` | Gerçek kat/bina/kabin kodları ve gerçek donanım model/yazılım sürüm dizgileri |

- **K.A.L.F.A. Dışa Aktarım Anonimleştirmesi (`export_redacted`):** Saha çalışmalarından elde edilen kayıtlar akademik tez tablosu, CSV/JSON veri seti veya sunum çıktısı olarak dışa aktarılırken HMAC-SHA256 tabanlı deterministik maskeleme ile yukarıdaki **RFC 5737 / 2606 / 7042** uzaylarına dönüştürülür.

---

## 3. Kimlik Bilgileri, 802.1X EAP, SNMP ve Yerel Veri Güvenliği

### 3.1 Gizli Anahtarların Yönetimi ve Depo Koruması
- **Sıfır Düz Metin Kalıcılığı:** 802.1X EAP parolaları, WPA2/WPA3 PSK parolaları, SSH/API anahtarları ve özel sertifikalar asla kaynak koda, commit geçmişine veya `~/.config/cirak/settings.json` dosyasına yazılmaz. `SettingsManager`, parola ve PSK alanlarını hem yükleme hem kaydetme sırasında otomatik olarak ayıklar.
- **Git Koruması (`.gitignore`):** Saha paket yakalama dosyaları (`*.pcap`, `*.pcapng`), yerel yapılandırma profilleri (`*settings*.json`), özel anahtar ve sertifikalar (`*.pem`, `*.key`, `*.p8`) ile `local_*` dosyaları versiyon kontrolü dışında tutulur.

### 3.2 Kurumsal Kablosuz Ağ (802.1X EAP / `eduroam`) Güvenliği
1. **Süreç Listesi (`ps`) ve Disk Koruması:** Kablosuz ağ parolaları hiçbir koşulda alt süreç komut satırı argümanı (`argv`) olarak geçirilmez:
   - `nmcli` yolunda `802-1x.password-flags=2` (`NM_SETTING_SECRET_FLAG_NOT_SAVED`) ve `connection.autoconnect=no` zorunlu tutulur; parola yalnızca `/dev/shm` altında `0600` izinli geçici dosyadan okunur ve bağlantı denemesi biter bitmez (`finally` bloğunda) sıfır baytlarla (`0x00`) üzerine yazılarak silinir.
   - `wpa_cli` yedek yolunda kimlik bilgileri yalnızca standart girdi (`stdin`) üzerinden belleğe aktarılır, `save_config` kesinlikle çağrılmaz ve bağlantı kurulduktan sonra çalışma zamanı parola alanı temizlenir.
2. **Sahte Erişim Noktası (Evil Twin / Rogue RADIUS) Önlemi:** Kurumsal 802.1X bağlantılarında sunucu sertifikası doğrulaması için `domain-suffix-match` ve sistem kök sertifika deposu (`802-1x.system-ca-certs=yes` / `ca_cert`) kullanılır. Arayüzde kuruma özgü kullanıcı adı/e-posta kalıbı veya kurum adı taşıyan ön ayar düğmesi bulundurulmaz.

### 3.3 SNMP Kimlik Güvenliği ve Telemetri Sınırları
1. **Ön Ayar ve Ekran Gizliliği:** Kodda veya dokunmatik klavye kısayollarında kuruma özgü SNMP topluluk (`community`) ön ayarı tanımlanamaz. Girilen topluluk dizgisi durum etiketlerinde, hata mesajlarında veya sistem günlüklerinde açık metin olarak gösterilmez.
2. **Salt-Okunur Sorgulama ve API Reddi:** Ç.I.R.A.K. yalnızca salt-okunur `GET` ve `GETNEXT` (UDP/161) sorguları çalıştırır; ağ cihazı yapılandırmasını değiştirebilecek `SNMP SET` paketleri oluşturmaz. K.A.L.F.A. API katmanı, gövdesinde parola veya SNMP `community` alanı barındıran istekleri `400 Bad Request` ile reddeder. Kurumsal üretim ortamlarında şifreli `SNMPv3 (authPriv)` kullanımı esastır.

### 3.4 Yerel Dosya İzinleri ve Raporlama Yolu Güvenliği
- Saha ayarları `~/.config/cirak/settings.json` (`0600`), K.A.L.F.A. kimlik doğrulama jetonu `~/.config/cirak/kalfa_token` (`0600`) ve çevrimdışı sakla-ve-ilet kuyruğu yalnızca ilgili kullanıcıya açık (`0600`) izinlerle saklanır.
- Tanılama raporları paylaşımlı `/tmp` dizinine (sembolik bağ saldırısı ve çok kullanıcılı sistemlerde yerel veri ifşası riski nedeniyle) yazılamaz; kullanıcı ev dizini altındaki kısıtlı rapor dizinine (`~/.local/share/cirak/reports/`, dizin `0700`, dosya `0600`) kaydedilir.

---

## 4. En Az Yetki (`Least Privilege`) ve Güvenli Kod İcrası

1. **İzole Sanal Ortam Yetenekleri (`setcap`):** Ç.I.R.A.K. servisi `root` kullanıcısıyla çalıştırılmaz. Ham soket ve ağ yönetimi için gereken `cap_net_raw,cap_net_admin+eip` yetenekleri sistem genelindeki `/usr/bin/python3` ikilisine kesinlikle atanmaz; yalnızca `python3 -m venv --copies` ile üretilen, `root:<kullanıcı_grubu>` sahipliğinde ve `0750` erişim iznine sahip izole `.venv/bin/python3` ikilisine verilir.
2. **Dar Kapsamlı ve `NOEXEC` Korumalı `sudoers`:** `/etc/sudoers.d/cirak-power` (`0440`) dosyası kurulmadan önce `visudo -cf` ile doğrulanır. Yalnızca güvenli kapatma/yeniden başlatma, `timedatectl set-ntp true`, `rfkill`/`iw` kablosuz tarama ve `eth0`/`wlan0` arayüz yapılandırma komutlarına `NOEXEC:` bayrağıyla izin verilir; kabuk kaçışı veya ağ isim alanı manipülasyonuna yol açabilecek `ip netns`, `-batch` ve `-force` parametreleri `!CIRAK_DENY` ile açıkça engellenir.
3. **Komut Enjeksiyonu Koruması:** Tüm harici sistem çağrıları istisnasız `shell=False`, sabit argüman listesi ve açık `timeout` değeriyle çalıştırılır. Kullanıcıdan veya yapılandırmadan gelen IPv4, CIDR (`8–30`), VLAN (`1–4094`), Unicast MAC, ağ arayüzü adı ve sunucu adları doğrulanmadan çekirdek komutlarına aktarılmaz.
4. **Ağ Girdilerinde Düz Metin (`Qt.PlainText` / XSS) Zorunluluğu:** Ağ paketlerinden okunan tüm dış veriler (CDP/LLDP cihaz ve port adları, Wi-Fi SSID dizgileri, SNMP `sysName`/`sysDescr`/`ifAlias` değerleri, DHCP ve HTTP başlıkları) güvenilmeyen girdi kabul edilir. PySide6 arayüzünde bu verileri gösteren `QLabel` bileşenlerinde `Qt.PlainText` zorunlu tutulur; K.A.L.F.A. web arayüzünde ise otomatik HTML kaçışı (escaping) ve sıkı `Content-Security-Policy` uygulanır.

---

## 5. Kampüs Ağına Zarar Vermeme İlkeleri (Do-No-Harm)

Saha denemeleri canlı eğitim-öğretim ve yönetim trafiği taşıyan kampüs prizlerinde yürütüldüğünden aşağıdaki güvenlik sınırları bağlayıcıdır:

1. **Pasif Katman-2 Dinleme:** `lldpd` servisi yalnızca `-r` (*receive-only*) bayrağıyla çalıştırılır. Ç.I.R.A.K., bağlı olduğu kurumsal anahtara kendi cihaz kimliğini ilan eden LLDP veya CDP çerçeveleri göndermez.
2. **Link-Flap ve Port Kapanması (`errdisable`) Yasağı:** Kabin içi port tespiti (Port Işıkları) işlevinde fiziksel hattı düşürüp yeniden müzakere başlatan `ethtool -r` komutu veya hızlı `ip link set down/up` döngüleri kesinlikle yasaktır; bu davranışlar kurumsal anahtarlarda `link-flap errdisable` korumasını tetikleyerek portu kapatır. Yalnızca veri bağlantısını kesmeyen donanımsal `ethtool -p` (PHY LED tanımlama) yöntemi kullanılır.
3. **Ağ Yükü, Taşma (Flood) ve Havuz Tüketimi Yasağı:**
   - Varsayılan ağ geçidine veya iç sunuculara kapasite tahmini amacıyla UDP/ICMP paket treni (flood) gönderilmesi yasaktır. Bant genişliği ölçümü yalnızca açıkça yapılandırılmış `iPerf3` sunucusuna veya gerçek HTTP veri akışı hedefine karşı sınırlandırılmış süreyle yapılır.
   - Yetkisiz DHCP tespiti tekil ve standart `DHCPDISCOVER` yayınıyla sınırlıdır; IP havuzunu tüketecek (DHCP starvation) ardışık sahte MAC döngüleri çalıştırılamaz.
   - RFC 5227 IP çakışma kontrolü yalnızca doğrulama amaçlı sınırlı sayıda ARP Probe çerçevesi gönderir; komşu cihazların ARP tablolarını zehirleyecek (ARP spoofing) sahte yanıt paketleri üretmez.

---

## 6. Dalga Sonu Çapraz Güvenlik Denetimi Kontrol Listesi (`sec-audit`)

Her geliştirme dalgası kapanmadan ve GitHub'a sürüm yansıtılmadan önce aşağıdaki maddeler doğrulanır:

- [ ] Depo genelinde gerçek kurumsal IP, alan adı, e-posta kalıbı, SNMP ön ayarı veya gerçek anahtar model/yazılım sürümü izi kalmadı (`RFC 5737 / 2606 / 7042` tam uyumu).
- [ ] Ölçülemeyen hız, link, VLAN veya yanıt vermeyen DHCP durumlarında tahmini sayısal değer veya sahte `"Ağ Temiz"` sonucu üreten hiçbir kod yolu bulunmuyor.
- [ ] 802.1X ve WPA parolaları `argv` veya kalıcı disk dosyalarında yer almıyor; sertifika doğrulama ve geçici dosya imha mekanizmaları aktif.
- [ ] `install.sh` yetenek atamaları izole `.venv` ile sınırlı, `sudoers` kuralları `NOEXEC` korumalı, tüm alt süreçler `shell=False` ve ağ verisi gösteren arayüz etiketleri `Qt.PlainText` modunda.
- [ ] `lldpd -r` pasif dinleme ve `ethtool -p` kesintisiz LED tanımlama dışında kampüs portlarını kapatabilecek (`ethtool -r` vb.) hiçbir çağrı mevcut değil.
