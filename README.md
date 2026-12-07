<div align="center">

<img src="assets/images/cirak_logo.png" alt="Ç.I.R.A.K. Logo" width="300" />

# Ç.I.R.A.K.
### Çok Amaçlı İnceleme, Raporlama ve Ağ Keşif Cihazı
**Multi-Purpose Inspection, Reporting, and Network Discovery Instrument**

[Türkçe](#türkçe) | [English](#english)

</div>

---

<a name="türkçe"></a>
## Türkçe

### Proje Kapsamı ve Akademik Konumlandırma
**Ç.I.R.A.K.** (*Çok Amaçlı İnceleme, Raporlama ve Ağ Keşif Cihazı*), Yönetim Bilişim Sistemleri (YBS) Yüksek Lisans Tezi kapsamında Tasarım Bilimi Araştırma Metodolojisi (*Design Science Research*) çerçevesinde geliştirilen açık mimarili bir **saha ağ teşhis prototipidir (`v0.4.x`)**.

Kurumsal ve kampüs bilgi teknolojileri altyapılarında yaşanan fiziksel hat arızaları, hatalı VLAN atamaları, IPv4 adres çakışmaları ve ağa izinsiz dahil edilen yetkisiz (*rogue*) DHCP sunucuları iş sürekliliğini doğrudan etkilemektedir. Bu tez araştırması; merkezde yarı otonom korelasyon ve karar desteği sağlaması hedeflenen **K.A.L.F.A.** (*Kampüs Ağları Lojistik Faaliyet Asistanı*) ile sahada yerinde doğrulama sağlayan **Ç.I.R.A.K.** prototipinden oluşan iki katmanlı bütünleşik bir karar destek mimarisi önermektedir.

Prototipin temel amacı, saha teknik ekiplerinin arıza bildirilen uç noktada harici bir bilgisayara ihtiyaç duymadan çok katmanlı ağ analizi yürütebilmesini sağlamak ve ortalama arıza tespit, onaylama ve çözüm sürelerini (**MTTD / MTTA / MTTR**) ölçülebilir biçimde iyileştirmektir. Bilimsel ölçüm doğruluğu (**sıfır-tahmin ilkesi**) gereğince, donanım veya ağ üzerinden doğrudan doğrulanamayan hiçbir parametre formülle tahmin edilmez ve açıkça *"Ölçülemedi / Bilinmiyor"* olarak raporlanır.

### Mevcut Çalışan Yetenekler (`v0.4.x` Saha Prototipi)
Güncel `v0.4.x` sürümünde tek bir ağ portu ve dokunmatik arayüz üzerinden aşağıdaki saha teşhis modülleri aktif olarak çalışmaktadır:

* **L1–L7 Otomatik Test (*AutoTest*):** Ağ kablosu bağlandığında fiziksel bağlantı hızını/durumunu (L1), komşu anahtar/VLAN görünürlüğünü (L2), DHCP adres edinimini ve varsayılan ağ geçidi erişimini (L3), iç/dış hedef erişilebilirliğini ve DNS çözümlemesini (L4–L7) ardışık olarak doğrular.
* **Pasif LLDP/CDP Komşu Keşfi:** Katman-2 keşif çerçevelerini yalnızca-alıcı (*receive-only*, `lldpd -r`) modunda ve yerel paket yankısını (*self-echo*) filtreleyerek ayrıştırır; bağlı olunan anahtarın kimliğini, platform/yazılım bilgisini, port tanımlayıcısını ve VLAN kimliğini ağa çerçeve yaymadan çözer.
* **Kesintisiz Port Işıkları (*PHY LED Tanımlama*):** Fiziksel bağlantıyı düşürmeden (`link-flap` veya kurumsal anahtarlarda `errdisable` port kapanmasına yol açan yeniden müzakere döngüleri oluşturmadan) donanımsal `ethtool -p` çağrısıyla arayüz PHY durum ışığını kontrol ederek kabin içi port takibini destekler.
* **Yetkisiz (*Rogue*) DHCP Sunucu Tespiti:** Tekil `DHCPDISCOVER` yoklaması ile yerel yayın alanındaki tüm `DHCPOFFER` yanıtlarını toplar; kurumsal beyaz liste dışındaki yetkisiz IP dağıtıcılarını (ör. yetkili `192.0.2.1` yanında yanıt veren `198.51.100.254` düğümü) ve L2/ARP MAC adreslerini tespit eder.
* **RFC 5227 Tabanlı ARP Çakışma Kontrolü:** Sınırlı sayıda *ARP Probe* yoklaması ve yerel Katman-2 ARP incelemesi ile alt ağdaki IPv4 adres çakışmalarını ve aktif donanım üretici (OUI) dağılımını saptar.
* **SNMPv2c Anahtar Port ve Sensör Sorgulama:** Hedef yönetilebilir anahtar üzerinde yalnızca salt-okunur (`GET`/`GETNEXT`) SNMPv2c sorguları yürüterek port durumlarını, arayüz hata sayaçlarını ve donanım sıcaklık sensörü telemetrisini görüntüler.
* **Kablosuz Ağ (Wi-Fi) Analizi, 802.1X Doğrulama ve Hız Testi:** Dahili kablosuz arayüz ile 2.4/5 GHz SSID, BSSID, RSSI sinyal gücü ve kanal çakışmalarını inceler; sunucu sertifikası alan adı doğrulamalı (`domain-suffix-match`) kurumsal IEEE 802.1X (`eduroam` / `campus.example`) bağlantı sınaması ile gerçek `iPerf3` / HTTP veri akışı hız testlerini yürütür.

### Tez Yol Haritası ve Sonraki Geliştirme Fazları
Akademik şeffaflık ilkesi doğrultusunda, tez mimarisinin aşağıdaki iki bileşeni devam eden araştırma fazları kapsamında planlanmıştır:

1. **SNMP CAM/MAC Tablosu Üzerinden Otomatik Fiziksel Port Lokalizasyonu:** Saha prototipi tarafından tespit edilen yetkisiz DHCP sunucusunun veya çakışan istemcinin MAC adresinin (ör. `00:00:5e:00:53:fe`), yönetilebilir anahtarların `BRIDGE-MIB` / `Q-BRIDGE-MIB` iletim tabloları üzerinden izlenerek doğrudan bağlı olduğu erişim anahtarı ve fiziksel portun otomatik saptanması.
2. **K.A.L.F.A. Merkezi Yarı Otonom Karar Destek Sistemi Entegrasyonu:** Ç.I.R.A.K. tarafından üretilen standart saha teşhis zarflarının (`docs/API_CONTRACT.md` `v0.4`) merkezi **K.A.L.F.A.** karar motoruna aktarılması; `P1–P4` öncelikli kök neden çıkarımı, insan-onaylı (*human-in-the-loop*) müdahale önerileri ve müdahale sonrası kapalı döngü `MTTR` doğrulamasının tamamlanması.

### Donanım, Yazılım ve Dokümantasyon Mimarisi
* **Donanım Birimi:** Raspberry Pi 4 Model B ve 7 inç kapasitif dokunmatik ekran (800×480 çözünürlük, DSI görüntü veri yolu).
* **Yazılım Altyapısı:** Linux (Raspberry Pi OS Lite) üzerinde izole sanal ortam ve en az yetki (`cap_net_raw,cap_net_admin`) ilkesiyle çalışan Python 3 ve PySide6 (Qt6) grafik arayüz çatısı.
* **Referans Belgeler:** Standart kavram tanımları için [Akademik Terimler Sözlüğü (`docs/GLOSSARY.md`)](docs/GLOSSARY.md) ve güvenlik ilkeleri için [Güvenlik ve OPSEC Politikası (`docs/SECURITY_POLICY.md`)](docs/SECURITY_POLICY.md) incelenebilir.

---

<a name="english"></a>
## English

### Project Scope and Academic Positioning
**Ç.I.R.A.K.** (*Multi-Purpose Inspection, Reporting, and Network Discovery Instrument*) is an open-architecture **field network diagnostic prototype (`v0.4.x`)** developed within the Design Science Research (DSR) paradigm as part of a Master's Thesis in Management Information Systems (MIS).

Physical link failures, VLAN misconfigurations, IPv4 address conflicts, and unauthorized (*rogue*) DHCP servers in enterprise and campus IT infrastructures directly threaten business continuity. This thesis proposes a two-tier integrated decision support architecture combining **K.A.L.F.A.** (*Campus Networks Logistic Activity Assistant*) for centralized semi-autonomous decision support and **Ç.I.R.A.K.** for on-site diagnostics and verification.

The prototype enables field technical teams to execute multi-layer diagnostics at the fault endpoint without an external computer, aiming to measurably reduce **MTTD, MTTA, and MTTR**. Under the **zero-estimation principle**, any network metric that cannot be directly verified from hardware or wire traffic is reported explicitly as *"Unmeasured / Unknown"* rather than approximated.

### Implemented Capabilities (`v0.4.x` Field Prototype)
In the current `v0.4.x` release, the following diagnostic modules operate actively over a single network port and touch UI:

* **L1–L7 Automated Test (*AutoTest*):** Sequentially verifies physical link state/speed (L1), neighbor switch/VLAN visibility (L2), DHCP lease acquisition and default gateway reachability (L3), internal/external reachability, and DNS resolution (L4–L7).
* **Passive LLDP/CDP Neighbor Discovery:** Captures Layer-2 discovery frames in receive-only mode (`lldpd -r`) with outgoing self-echo filtering to resolve switch identity, platform/version, port ID, and VLAN ID without transmitting discovery frames.
* **Non-Disruptive Port Blink (*PHY LED Identification*):** Uses hardware `ethtool -p` PHY LED signaling without dropping the physical link or triggering switch `link-flap errdisable` states, aiding visual port identification inside wiring closets.
* **Rogue DHCP Server Detection:** Collects `DHCPOFFER` responses to a single controlled `DHCPDISCOVER` probe, flagging unauthorized IP distributors (e.g., `198.51.100.254` alongside trusted `192.0.2.1`) and resolving their L2/ARP MAC addresses.
* **RFC 5227 ARP Conflict Detection:** Executes bounded *ARP Probe* checks and local Layer-2 ARP inspection to detect duplicate IPv4 addresses and classify active hardware OUI vendors.
* **SNMPv2c Switch Port and Sensor Querying:** Performs read-only (`GET`/`GETNEXT`) SNMPv2c queries against target switches to inspect interface operational states, error counters, and hardware temperature telemetry.
* **Wi-Fi Analysis, 802.1X Verification, and Speed Test:** Inspects 2.4/5 GHz SSIDs, BSSIDs, RSSI levels, and channel overlaps; supports certificate-validated (`domain-suffix-match`) IEEE 802.1X (`eduroam` / `campus.example`) authentication testing and measured `iPerf3` / HTTP throughput tests.

### Thesis Roadmap and Upcoming Phases
In line with academic transparency, the following components constitute the subsequent phases of the thesis roadmap:

1. **Automated Physical Port Localization via SNMP CAM/MAC Tables:** Tracing the MAC address (e.g., `00:00:5e:00:53:fe`) of a detected rogue DHCP server or conflicting host across switch `BRIDGE-MIB` / `Q-BRIDGE-MIB` forwarding tables to pinpoint the exact access switch and physical port.
2. **K.A.L.F.A. Central Semi-Autonomous Decision Support Integration:** Delivering structured field diagnostic envelopes (`docs/API_CONTRACT.md` `v0.4`) from Ç.I.R.A.K. to the central **K.A.L.F.A.** engine for `P1–P4` root-cause correlation, human-in-the-loop remediation approval, and closed-loop `MTTR` verification.

### Hardware and Software Architecture
* **Hardware Unit:** Raspberry Pi 4 Model B paired with a 7-inch capacitive touchscreen display (800×480 resolution, DSI interface).
* **Software Stack:** Python 3 and PySide6 (Qt6) running on Linux (Raspberry Pi OS Lite) under an isolated virtual environment following least-privilege Linux capabilities (`cap_net_raw,cap_net_admin`).

---

## Akademik Not ve OPSEC / Academic Notice & OPSEC
Bu açık kaynaklı araştırma prototipi, Yönetim Bilişim Sistemleri (YBS) Yüksek Lisans Tezi kapsamında bilimsel araştırma amacıyla geliştirilmektedir. Depodaki tüm dokümantasyon ve örnek yapılandırmalar **OPSEC sıfır-ifşa** kuralına tabidir; gerçek kurum ağlarına ait hiçbir veri içermez ve yalnızca RFC 5737 / RFC 2606 / RFC 7042 standart dokümantasyon örneklerini kullanır.  
This open-source research prototype is developed for scientific purposes within an MIS Master's Thesis. All documentation and sample configurations strictly adhere to zero-disclosure OPSEC rules using RFC 5737 / RFC 2606 / RFC 7042 documentation blocks.
