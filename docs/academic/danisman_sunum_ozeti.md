# Yüksek Lisans Tezi Danışman Görüşmesi — Akademik Çerçeve Özeti

**Anabilim Dalı:** Yönetim Bilişim Sistemleri (YBS) Yüksek Lisans Programı  
**Görüşme Gündemi:** Tez Mimari Çerçevesi, Saha Prototipi (`Ç.I.R.A.K. v0.4.x`) İlerleme Durumu ve `K.A.L.F.A.` Yarı Otonom Karar Destek Sistemi Önerisi (Vahap Hoca Görüşme Özeti)  
**Araştırma Yöntemi:** Tasarım Bilimi Araştırma Metodolojisi (*Design Science Research — DSR*)  
**Güvenlik Beyanı (OPSEC):** Sıfır-ifşa ilkesi gereğince bu belgede hiçbir gerçek kurum topolojisi, cihaz kimliği veya üretim IP verisi yer almamaktadır; tüm örnekler RFC 5737 (`192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24`), RFC 2606 (`campus.example`, `example.edu`) ve RFC 7042 (`00:00:5e:00:53:xx`) dokümantasyon bloklarına aittir.

---

## 1. Araştırma Problemi ve Yönetim Bilişim Sistemleri (YBS) Bağlamı

Büyük ölçekli kampüs ve kurumsal ağ altyapılarında yaşanan erişim kesintileri, hatalı VLAN atamaları, IPv4 adres çakışmaları ve uç noktalara izinsiz bağlanan yetkisiz (*rogue*) DHCP cihazları yalnızca alt seviye birer ağ mühendisliği sorunu değil; **iş sürekliliğini**, **hizmet seviyesi taahhütlerini (SLA)** ve **BT hizmet yönetimi (ITSM) verimliliğini** doğrudan zedeleyen yönetsel bilişim problemleridir.

Geleneksel arıza yönetim süreçlerinde temel darboğaz, **merkez ile saha arasındaki bilgi asimetrisidir**:
* **Merkezdeki Ağ Yöneticisi:** Merkezi izleme araçlarından genel alarmlar almakta ancak arızanın bildirildiği fiziksel prizdeki gerçek katman durumunu (kablo kopukluğu, yerel yayın alanındaki sahte IP dağıtıcısı veya RF kanal girişimi) doğrudan görememektedir.
* **Sahadaki Teknik Personel:** Uç noktada dizüstü bilgisayar taşıma ve komut satırı araçlarını tek tek çalıştırma zorunluluğuyla karşılaşmakta; bağlı olunan anahtarın port/VLAN kimliğine ve merkezi korelasyon bilgilerine anlık erişememektedir.

Bu kopukluk, **Ortalama Arıza Tespit Süresi (MTTD)**, **Ortalama Onaylama Süresi (MTTA)** ve **Ortalama Arıza Çözüm Süresi (MTTR)** metriklerini uzatmaktadır. Tez çalışması, saha teşhis verisini merkezi bir **Yarı Otonom Karar Destek Sistemi (KDS)** ile bütünleştiren açık mimarili bir YBS modeli önererek bu araştırma boşluğunu hedeflemektedir.

---

## 2. Önerilen İki Katmanlı Bütünleşik Tez Mimarisi (Simon Karar Döngüsü)

Tez çalışması, Tasarım Bilimi Araştırma Metodolojisi kapsamında birbirini tamamlayan iki bilişim artefaktından oluşmakta ve Herbert Simon'ın dört evreli karar verme döngüsünü (*İstihbarat → Tasarım → Seçim → Uygulama/Doğrulama*) saha–merkez eksenine uyarlamaktadır:

```mermaid
flowchart LR
    U["Arıza Uç Noktası (L1-L7 / WLAN)"] --> C["Saha Katmanı: Ç.I.R.A.K. (v0.4.x Prototipi)"]
    S["Yönetilebilir Ağ Anahtarları (LLDP/CDP & SNMP)"] <--> C
    C -- "1. İstihbarat: TelemetryEnvelope JSON (v0.4)" --> K["Merkez Katman: K.A.L.F.A. (Yarı Otonom KDS)"]
    S -- "2. Tasarım: CAM/MAC & Port Korelasyonu" --> K
    K -- "3. Seçim: P1-P4 Öncelikli Aksiyon Önerisi" --> Y["Ağ Yöneticisi (İnsan-Döngüde Onay)"]
    Y -- "Onaylı Müdahale & 4. Doğrulama Emri (verify)" --> S
```

1. **Saha Teşhis Katmanı — Ç.I.R.A.K. (*Çok Amaçlı İnceleme, Raporlama ve Ağ Keşif Cihazı*):**  
   Raspberry Pi 4 ve 7 inç (800×480) dokunmatik ekran üzerinde, en az yetki (`cap_net_raw,cap_net_admin`) ve **sıfır-tahmin** ilkeleriyle çalışan taşınabilir saha teşhis prototipidir. Çevrimdışı koşullarda sakla-ve-ilet (*store-and-forward*) mekanizmasıyla kanıt verisi (`docs/API_CONTRACT.md` `v0.4`) üretir.
2. **Merkezi Karar Destek Katmanı — K.A.L.F.A. (*Kampüs Ağları Lojistik Faaliyet Asistanı*):**  
   FastAPI + SQLite (WAL) + HTMX tabanlı hafif bir web KDS prototipidir. Ç.I.R.A.K.'tan gelen bulguları merkezi MIB/topoloji verileriyle ilişkilendirerek `P1 (Kritik)`–`P4 (Bilgi)` öncelik matrisi üzerinden kök neden çıkarımı ve somut müdahale reçetesi üretir.
   * **Neden Yarı Otonom (*Human-in-the-Loop*)?** Kampüs ağlarında tam otonom port kapatma (`SNMP SET`) işlemleri, yanlış pozitif durumlarında bir laboratuvarın veya idari birimin bağlantısını kesme riski taşır. K.A.L.F.A. kök nedeni saptar ve aksiyonu hazırlar; nihai uygulama kararını uzman onayına (`t_ack → MTTA`) sunar ve müdahale sonrası saha doğrulaması (`verify`) ile kapalı döngü `MTTR = t_verify - t_detect` metriğini hesaplar.

---

## 3. Mevcut İlerleme Durumu: Ç.I.R.A.K. (`v0.4.x`) Çalışan Prototip Çıktıları

| Modül / Yetenek | OSI Katmanı | Teknik İşleyiş ve Güvenli Saha Davranışı (OPSEC Uyumlu Örneklerle) | Durum |
| :--- | :---: | :--- | :---: |
| **Otomatik Test (*AutoTest*)** | L1–L7 | Fiziksel hat durumu, L2 komşu, DHCP (`192.0.2.0/24`), ağ geçidi (`192.0.2.1`), dış erişim ve DNS (`intranet.example.edu` → `203.0.113.50`) ardışık doğrulaması. | Tamamlandı (`v0.4.x`) |
| **Pasif LLDP/CDP Keşfi** | L2 | `lldpd -r` (*receive-only*) dinleme ve *self-echo* filtrelemesi ile bağlı anahtar, port (`Port-1/0/18`) ve VLAN kimliğinin ağa çerçeve yaymadan tespiti. | Tamamlandı (`v0.4.x`) |
| **Kesintisiz Port Işıkları** | L1 | `ethtool -p` ile fiziksel hattı düşürmeden (`link-flap errdisable` riski yaratmadan) PHY LED tanımlama. | Tamamlandı (`v0.4.x`) |
| **Yetkisiz DHCP Tespiti** | L2–L3 | Tekil `DHCPDISCOVER` yoklamasıyla yerel yayın alanındaki yetkisiz dağıtıcıların (ör. `198.51.100.254`) ve L2/ARP MAC adreslerinin saptanması. | Tamamlandı (`v0.4.x`) |
| **RFC 5227 ARP Çakışma Kontrolü** | L2–L3 | Sınırlı *ARP Probe* yoklamalarıyla IPv4 adres çakışması tespiti ve alt ağdaki aktif OUI dağılımının çıkarılması. | Tamamlandı (`v0.4.x`) |
| **SNMPv2c Port ve Sensör Sorgu** | L7 | Hedef anahtar üzerinden port durumları, hata sayaçları ve donanım sıcaklık değerlerinin salt-okunur (`GET`/`GETNEXT`) sorgulanması. | Tamamlandı (`v0.4.x`) |
| **Wi-Fi, 802.1X ve Hız Testi** | L1–L2 / L4 | 2.4/5 GHz RSSI/kanal analizi, sertifika doğrulamalı (`domain-suffix-match`) 802.1X (`eduroam` / `campus.example`) ve ölçümlü `iPerf3`/HTTP hız testi. | Tamamlandı (`v0.4.x`) |

---

## 4. Tez Yol Haritası, Sonraki Fazlar ve Deneysel Değerlendirme Planı

1. **Faz 2 — SNMP CAM/MAC Tablosu Üzerinden Otomatik Fiziksel Port Lokalizasyonu:**  
   Sahada tespit edilen yetkisiz DHCP sunucusunun veya çakışan istemcinin MAC adresinin (`00:00:5e:00:53:fe`), anahtarların `BRIDGE-MIB` / `Q-BRIDGE-MIB` tablolarında izlenerek (*uplink/trunk* portları ayrıştırılıp) doğrudan bağlı olduğu erişim anahtarı ve fiziksel portun otomatik konumlandırılması.
2. **Faz 3 — K.A.L.F.A. Karar Destek Prototipi ve Saha–Merkez Entegrasyonu:**  
   `docs/API_CONTRACT.md` (`v0.4`) kapsamında `kalfa/*` karar motorunun geliştirilmesi, `P1–P4` olay korelasyonu, yönetici onay arayüzü ve müdahale sonrası kapalı döngü doğrulama (`verify`) akışının tamamlanması.
3. **Faz 4 — İzole Test Yatağı (*Testbed*) Deneyleri ve Tez Yazımı:**  
   Üretim ağından yalıtılmış test ortamında (`192.0.2.0/24` ve `198.51.100.0/24` alt ağlarında) kurgulanacak standart arıza senaryoları (hatalı VLAN, IP çakışması, yetkisiz DHCP, ağ geçidi/DNS erişim kaybı) üzerinden **geleneksel manuel teşhis** ile **Ç.I.R.A.K. + K.A.L.F.A.** mimarisinin nicel olarak (**MTTD, MTTA, MTTR** ve işlem adımı sayısı) karşılaştırılması.

---

## 5. Danışman Görüşmesinde Görüş ve Onay Sunulan Başlıklar

1. **Kapsam Sınırı:** Fiziksel saha prototipi (`Ç.I.R.A.K.`) + merkezi yarı otonom KDS yazılım prototipi (`K.A.L.F.A.`) ikilisinin YBS Yüksek Lisans Tezi özgün katkı kapsamı olarak kesinleştirilmesi.
2. **Değerlendirme Tasarımı:** İzole laboratuvar senaryolarındaki nicel süre ölçümlerine (MTTD/MTTA/MTTR) ek olarak, ağ uzmanlarına uygulanacak yapılandırılmış bir kullanılabilirlik/kabul ölçeğinin (*SUS* veya *TAM*) teze dahil edilip edilmeyeceğinin kararlaştırılması.
