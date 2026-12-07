# Akademik Terimler ve Kavramlar Sözlüğü (Glossary)

> **Metodolojik ve Güvenlik (OPSEC) Notu:**  
> Bu sözlük, Yönetim Bilişim Sistemleri (YBS) Yüksek Lisans Tezi kapsamında geliştirilen **Ç.I.R.A.K.** (*saha teşhis prototipi*) ile **K.A.L.F.A.** (*merkezi yarı otonom karar destek sistemi*) bileşenlerinde kullanılan ağ mühendisliği protokollerini, siber güvenlik kavramlarını ve karar destek metriklerini standartlaştırmak amacıyla hazırlanmıştır. Metin içerisindeki tüm örnek değerler `docs/SECURITY_POLICY.md` **Sıfır İfşa (OPSEC)** ilkesi gereğince yalnızca **RFC 5737** (`192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24`), **RFC 2606** (`example.edu`, `campus.example`) ve **RFC 7042** (`00:00:5e:00:53:00`–`ff`) standart dokümantasyon uzaylarından seçilmiştir.

---

## 1. Tez Özgün Mimari Bileşenleri

| Terim / Kısaltma | Açılımı ve İngilizce Karşılığı | Akademik Tanım ve Mimari İşlevi |
| :--- | :--- | :--- |
| **Ç.I.R.A.K.** | Çok Amaçlı İnceleme, Raporlama ve Ağ Keşif Cihazı (*Multi-Purpose Inspection, Reporting, and Network Discovery Instrument*) | Bütünleşik tez mimarisinin saha katmanını oluşturan; gömülü Linux ve doğrudan çerçeve belleği (*framebuffer*) tabanlı 800×480 dokunmatik arayüz üzerinde çalışan, L1–L7 katmanlı bağlantı doğrulaması, pasif komşuluk keşfi ve yerel ağ anomali tespiti gerçekleştiren taşınabilir saha teşhis prototipi (`v0.4.x`). |
| **K.A.L.F.A.** | Kampüs Ağları Lojistik Faaliyet Asistanı (*Campus Networks Logistic Activity Assistant*) | Bütünleşik tez mimarisinin merkez katmanını oluşturan; Ç.I.R.A.K. saha teşhis bulguları ile ağ yönetim telemetrisini ilişkilendirerek Herbert Simon'ın karar verme döngüsü çerçevesinde kök neden analizi, `P1–P4` olay önceliklendirme ve yönetici onaylı müdahale reçeteleri üreten yarı otonom Karar Destek Sistemi (KDS). |

---

## 2. Yönetim Bilişim Sistemleri (YBS) ve Karar Destek Kavramları

* **Bilgi Teknolojileri Hizmet Yönetimi — BTHY (*IT Service Management — ITSM*):** Kurumsal bilişim altyapısının iş gereksinimleriyle uyumlu, kesintisiz ve ölçülebilir hizmet seviyeleriyle (ISO/IEC 20000, ITIL) tasarlanması, işletilmesi ve iyileştirilmesi disiplini.
* **İnsan-Döngüde Yönetişim (*Human-in-the-Loop — HITL*):** Otomatik teşhis ve korelasyon algoritmalarının ürettiği kritik müdahale önerilerinin (ör. kenar anahtar portunun karantinaya alınması), yanlış pozitif kaynaklı iş sürekliliği risklerini önlemek amacıyla ağ yöneticisinin açık onayından geçtikten sonra uygulanmasını esas alan yönetişim modeli.
* **Karar Destek Sistemi — KDS (*Decision Support System — DSS*):** Yapılandırılmış ve yarı yapılandırılmış operasyonel verileri (saha teşhis zarfları, L2 komşuluk bilgileri, SNMP sayaçları) işleyerek karar vericilere hızlı ve kanıta dayalı eylem alternatifleri sunan bilişim sistemi.
* **Operasyonel Güvenlik ve Sıfır İfşa İlkesi (*OPSEC & Zero-Disclosure Principle*):** Açık kaynak kod tabanı, prototip arayüzleri ve akademik yayınlarda hiçbir gerçek kurum IP bloğunun, alan adının, cihaz model/seri numarasının veya kimlik bilgisinin yer almamasını zorunlu kılan güvenlik politikası.
* **Ortalama Arıza Çözüm Süresi — MTTR (*Mean Time to Repair / Resolve*):** Bir ağ anomalisinin tespit anından (`t_detect`), müdahale sonrası saha doğrulama testinin başarıyla tamamlandığı ana (`t_verify`) kadar geçen kapalı döngü süre (`MTTR = t_verify - t_detect`). Tezin birincil nicel değerlendirme metriğidir.
* **Ortalama Arıza Tespit Süresi — MTTD (*Mean Time to Detect*):** Ağ üzerinde oluşan bir yapılandırma hatasının veya yetkisiz cihaz bağlantısının başlangıcından saha/merkez bileşenlerince teşhis edilmesine kadar geçen ortalama süre.
* **Ortalama Onaylama Süresi — MTTA (*Mean Time to Acknowledge*):** K.A.L.F.A. karar motorunun ürettiği olay kaydı ve aksiyon önerisinin ağ yöneticisi tarafından incelenip onaylanmasına (`t_ack - t_detect`) kadar geçen karar tepki süresi.
* **Sıfır Tahmin İlkesi (*Zero-Estimation Principle*):** Bilimsel ölçüm doğruluğu gereği, donanım veya ağ üzerinden doğrudan doğrulanamayan hiçbir parametrenin (hat hızı, VLAN kimliği, yanıt alınamayan DHCP/SNMP sorgusu) matematiksel yaklaşımla tahmin edilmemesi ve açıkça *"Ölçülemedi / Bilinmiyor"* olarak raporlanması kuralı.
* **Simon Karar Verme Döngüsü (*Simon's Decision-Making Model*):** Herbert Simon tarafından tanımlanan **İstihbarat** (*veri toplama*), **Tasarım** (*kök neden korelasyonu ve seçenek üretimi*), **Seçim** (*yönetici onayı*) ve **Uygulama/Değerlendirme** (*saha doğrulaması*) aşamalarından oluşan dört evreli kuramsal karar modeli.
* **Tasarım Bilimi Araştırma Metodolojisi — TBAM (*Design Science Research — DSR*):** YBS araştırmalarında örgütsel problemleri çözmeye yönelik özgün bilişim artefaktlarının (saha donanım/yazılım prototipi ve karar destek modeli) geliştirilmesi ve deneysel olarak değerlendirilmesini esas alan bilimsel araştırma paradigması.

---

## 3. Fiziksel Katman ve Veri Bağı Katmanı (OSI L1–L2) Terimleri

* **CAM / MAC İletim Tablosu (*Content Addressable Memory / Forwarding Database — FDB*):** Yönetilebilir ağ anahtarlarının hangi fiziksel port üzerinde hangi donanım (MAC) adreslerinin ve VLAN kimliklerinin öğrenildiğini tuttuğu tablo (RFC 4188 `BRIDGE-MIB`, RFC 4363 `Q-BRIDGE-MIB`). Tez yol haritasında yetkisiz cihazların fiziksel port lokalizasyonu için hedef veri kaynağıdır.
* **CDP (*Cisco Discovery Protocol*) ve LLDP (*Link Layer Discovery Protocol*):** Komşu ağ cihazlarının kimlik, platform, bağlı port (`Port-1/0/1`) ve VLAN bilgilerini Katman-2 çerçeveleriyle duyurduğu keşif protokolleri (LLDP için IEEE 802.1AB). Ç.I.R.A.K., kampüs ağına cihaz kimliği yaymamak için `lldpd -r` (*yalnızca-alıcı / receive-only*) modunda çalışır ve giden paket yankılarını (*self-echo*) filtreler.
* **IEEE 802.1Q (Sanal Yerel Alan Ağı — *VLAN*):** Fiziksel yerel ağ altyapısını mantıksal olarak yalıtılmış çoklu yayın alanlarına (*broadcast domain*) bölen 12-bit etiketleme standardı.
* **IEEE 802.1X (*Port-Based Network Access Control — NAC*):** Kablolu ve kablosuz kurumsal ağlarda (`eduroam` / `campus.example`) EAP tabanlı kimlik doğrulaması ve sunucu sertifikası alan adı eşleşmesi (`domain-suffix-match`) ile güvenli erişim denetimi sağlayan standart.
* **Kesintisiz Port Tanımlama (*Port Blink / PHY LED Identification*):** Fiziksel veri bağlantısını düşürmeden (`link-flap` ve kurumsal anahtarlarda `errdisable` port kapanmasına yol açan yeniden müzakere döngüleri oluşturmadan) `ethtool -p` donanım çağrısıyla arayüz PHY durum ışığını kontrol ederek kabin içi port takibi sağlayan yöntem.
* **MAC Adresi ve OUI (*Media Access Control Address & Organizationally Unique Identifier*):** Ağ arayüzlerini veri bağı katmanında tanımlayan 48-bit donanım adresi (sentetik tekil yayın dokümantasyon aralığı: `00:00:5e:00:53:00`–`ff`, RFC 7042). İlk 24 biti üretici kimliğini (OUI) belirtir.

---

## 4. Ağ Katmanı, Adresleme ve Anomali Tespiti (OSI L3) Terimleri

* **ARP (*Address Resolution Protocol*) ve Alt Ağ Keşfi:** RFC 826 kapsamında yerel alt ağdaki (`192.0.2.0/24`) IPv4 adreslerinin Katman-2 MAC karşılıklarını çözümleyen protokol.
* **DHCP (*Dynamic Host Configuration Protocol*):** RFC 2131 uyarınca istemcilere dinamik IP adresi, alt ağ maskesi, varsayılan ağ geçidi (`192.0.2.1`) ve DNS sunucu (`192.0.2.53`) parametrelerini DORA mesaj dizisiyle atayan protokol.
* **DHCP Gözetleme (*DHCP Snooping*) ve Dinamik ARP Denetimi (*DAI*):** Yönetilebilir kenar anahtarlarda güvensiz (*untrusted*) portlardan gelen sahte DHCP tekliflerini ve yetkisiz ARP yanıtlarını engelleyen Katman-2 güvenlik mekanizmaları.
* **RFC 5227 IPv4 Adres Çakışması Tespiti (*Address Conflict Detection — ACD*):** Bir IPv4 adresinin yerel yayın alanında başka bir düğüm tarafından kullanılıp kullanılmadığını kaynak IP alanı `0.0.0.0` olan sınırlı sayıda *ARP Probe* çerçevesiyle ağ ARP tablolarını zehirlemeden sınayan standart yöntem.
* **Yetkisiz (Sahte) DHCP Sunucusu (*Rogue DHCP Server*):** Kurumsal ağ politikası dışında yerel ağa dahil edilen ve istemcilere geçersiz ağ geçidi/IP parametreleri teklif ederek (`DHCPOFFER`, ör. `198.51.100.254`) hizmet kesintisi veya ortadaki adam (*MitM*) riski oluşturan yetkisiz dağıtıcı.

---

## 5. Ağ Yönetimi, Telemetri ve Kablosuz Analiz (OSI L4–L7 & WLAN) Terimleri

* **DNS Çözümleme Doğrulaması (*DNS Resolution Verification*):** Kurumsal ve dış alan adlarının (ör. `intranet.example.edu` → `203.0.113.50`) yapılandırılmış isim sunucuları üzerinden Uygulama Katmanı (L7) düzeyinde çözümlenebildiğinin sınanması.
* **Etkin Veri Aktarım Hızı, Gecikme ve Paket Kaybı (*Throughput, Latency & Packet Loss*):** Açıkça tanımlanmış bir `iPerf3` veya HTTP veri akışı hedefine karşı ölçülen gerçek aktarım hızı (Mbps), gidiş-dönüş gecikmesi (RTT, ms) ve paket kaybı oranı (%).
* **IEEE 802.11 Kanal Girişimi ve RSSI (*WLAN Channel Overlap & RSSI*):** 2.4 GHz ve 5 GHz kablosuz bantlardaki erişim noktalarının alınan sinyal gücü düzeyi (dBm) ile ortak/komşu kanal çakışmalarının analizi.
* **Sakla-ve-İlet Telemetri Zarfı (*Store-and-Forward Telemetry Envelope*):** Saha noktasında ağ bağlantısı kesik olduğunda Ç.I.R.A.K. teşhis çıktılarının zaman damgasıyla (`captured_at`) yerel kısıtlı dizinde saklanıp bağlantı sağlandığında K.A.L.F.A. API katmanına (`schema_version: "0.4"`) iletilmesi mekanizması.
* **SNMP (*Simple Network Management Protocol*), MIB ve OID:** Ağ anahtarlarından arayüz durumlarını (`IF-MIB`) ve donanım sıcaklık değerlerini (`ENTITY-SENSOR-MIB`) okumak için kullanılan yönetim protokolü ve nesne kimlikleri. Ç.I.R.A.K. `v0.4.x` yalnızca salt-okunur (`GET`/`GETNEXT`) **SNMPv2c** sorguları yürütür; üretim ortamları için şifreli **SNMPv3 (`authPriv`)** referans alınır.

---

## 6. Gömülü Sistem ve Güvenli İcra Terimleri

* **Doğrudan Çerçeve Belleği Görüntülemesi (*Linux Framebuffer / EGLFS*):** Masaüstü pencere yöneticisi olmaksızın PySide6 arayüzünün doğrudan grafik çerçeve belleği üzerinde düşük bellek ayak iziyle çalıştırılması.
* **En Az Yetki İlkesi (*Least Privilege / Isolated Capabilities*):** Uygulamanın `root` olarak çalıştırılmayıp yalnızca izole Python sanal ortam ikilisine (`cap_net_raw,cap_net_admin+eip`) ağ yeteneklerinin tanımlanması mimarisi.
