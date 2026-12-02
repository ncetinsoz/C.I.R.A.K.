# Uzman Not Defteri: `thesis-doc` (Anlık Fotoğraf)

**Sahiplik Sınırı:** `README.md`, `docs/GLOSSARY.md`, `docs/academic/*` *(ve eski referans belgelerin arındırılması)*  
**Bağlı Kontratlar:** `docs/GLOSSARY.md`, `docs/SECURITY_POLICY.md`

## 1. Mevcut Dokümantasyon Durumu (`v0.4.0`)

- **Mevcut Belgeler:**
  - `README.md` (82 satır): Türkçe ve İngilizce çift dilli proje özeti; YBS Yüksek Lisans Tezi bağlamını, **K.A.L.F.A.** (merkez karar destek) ile **Ç.I.R.A.K.** (saha el terminali) bütünleşik mimarisini, yetkisiz DHCP/port tespit senaryosunu ve donanım/yazılım yığınını akademik bir çerçevede açıklıyor.
  - `docs/cirak_gui_tasarim_rehberi.md` (90 satır) & `docs/cirak_ui_prototype.html`: İlk arayüz prototip belgeleri (içlerinde kabin/anahtar adlandırma ve örnek alt ağ IP'leri bulunduğu için OPSEC açısından gözden geçirilmeli veya arşivlenmelidir).
- **Eksik Akademik Yapıtaşları:**
  - Önceki çalışmalarda oluşturulan **Akademik Terimler Sözlüğü** henüz depoya (`docs/GLOSSARY.md`) aktarılmamıştır.
  - Tez bölümlerine (Problem Tanımı, Literatür Taraması, Tasarım Bilimi Araştırma Yöntemi / DSRM, K.A.L.F.A.–Ç.I.R.A.K. Mimari Modeli, Deneysel Değerlendirme ve MTTR Metrikleri) altlık oluşturacak `docs/academic/` klasörü henüz kurulmamıştır.

## 2. Yazım ve Terminoloji İlkeleri

1. **Akademik Türkçe Standardı:** Tüm teknik belgeler, sistem raporları ve tez taslakları edilgen/nesnel akademik Türkçe üslubuyla ve `docs/GLOSSARY.md` içindeki onaylı karşılıklarla yazılır (örn. *Ortalama Arıza Çözüm Süresi [MTTR]*, *Yetkisiz DHCP Sunucusu*, *Karar Destek Sistemi [KDS]*, *Katman 2 Komşuluk Keşfi*).
2. **Anonimleştirilmiş Vaka Anlatımı (OPSEC Uyumu):** Tez ve GitHub dokümanlarında gerçek kampüs topolojisi, IP blokları veya ağ cihazı envanteri paylaşılmaz; tüm şekil, tablo ve senaryolarda anonimleştirilmiş kampüs modeli (`Merkez Omurga -> Bina Dağıtım -> Kenar Erişim Anahtarı`) ve RFC 5737/2606 örnek adresleri kullanılır.

## 3. Sıradaki Öncelikler (Dalga 1)

1. Kullanıcının önceki sohbetinde hazırlanan terimler sözlüğünü teslim alıp standart `docs/GLOSSARY.md` olarak yayınlamak.
2. Danışman sunumu / tez önerisi için `docs/academic/mimari_ozet.md` (Ç.I.R.A.K. mevcut yetenekleri + K.A.L.F.A. yarı otonom KDS entegrasyon çerçevesi) taslağını oluşturmak.
3. `README.md` ve `docs/` altındaki mevcut metinleri `sec-audit` OPSEC ilkeleri ve `v0.4.0` güncel yetenekleriyle (SNMPv2c analizi, RFC 5227 ARP çakışma tespiti, 802.1X bağlantı doğrulama) uyumlu tutmak.
