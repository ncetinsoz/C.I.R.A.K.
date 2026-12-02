# Uzman Not Defteri: `kalfa-dss` (Anlık Fotoğraf)

**Sahiplik Sınırı:** `kalfa/*` *(oluşturulacak)*, `docs/API_CONTRACT.md`  
**Bağlı Kontratlar:** `docs/API_CONTRACT.md`, `docs/DESIGN_SYSTEM.md`, `docs/GLOSSARY.md`

## 1. Mevcut Durum (`Başlangıç / Kavramsal Aşama`)

- **Kod Tabanı Durumu:** Depoda henüz `kalfa/` dizini veya web uygulaması kodu bulunmamaktadır. K.A.L.F.A. (*Kampüs Ağları Lojistik Faaliyet Asistanı*) şu ana kadar yalnızca yüksek lisans tez kapsamı ve literatür taraması düzeyinde tanımlanmıştır.
- **Mimari Konumlandırma:**
  - İki katmanlı bütünleşik YBS mimarisinin **merkez katmanıdır** (saha katmanı: **Ç.I.R.A.K.** el terminali).
  - Rolü: Kampüs ağ altyapısında proaktif gözlem yapmak, Ç.I.R.A.K. el terminallerinden gelen saha teşhis/anomali bulgularını (yetkisiz DHCP, IP çakışması, hatalı VLAN/port, hat performans düşümü) toplamak ve ağ yöneticilerine **yarı otonom karar destek (Decision Support System - KDS)** önerileri sunmaktır.
  - Sürüm politikası gereği tez savunmasına kadar `0.x` araştırma/prototip hattında geliştirilecek, savunma sonrasında `v1.0.0` canlı sürüme taşınacaktır.

## 2. Ç.I.R.A.K. ile Entegrasyon Temas Noktaları (`docs/API_CONTRACT.md`)

1. **Politika Dağıtımı (Merkez -> Saha):** Onaylı DHCP sunucu beyaz listesi, hedef DNS/NTP adresleri ve eşik değerlerinin kaynak kodda sabit tutulması yerine K.A.L.F.A.'dan güvenli profil olarak Ç.I.R.A.K.'a indirilmesi (aynı zamanda OPSEC problemini kökten çözer).
2. **Saha Teşhis ve Olay Raporlama (Saha -> Merkez):** Ç.I.R.A.K.'ın ürettiği `AutoTestReport`, `DHCPInfo` (yetkisiz sunucu tespiti), `LLDPInfo` ve `SNMPSwitchReport` verilerinin JSON şemasıyla K.A.L.F.A.'ya aktarılması.
3. **Müdahale Doğrulama ve MTTR Ölçümü:** Saha ekibi fiziksel portu düzelttikten sonra Ç.I.R.A.K. üzerinden yapılan doğrulama testinin K.A.L.F.A. üzerindeki arıza kaydını kapatması ve Ortalama Arıza Çözüm Süresi (MTTR) metriğini hesaplaması.

## 3. Dikey Faz Planı (Kodlamaya Geçmeden Önce Onaylanacak)

- **Faz 0 (Mimari & Teknoloji Seçimi):** Danışman teklifi ve tez kapsamına uygun teknoloji yığını (örn. Python FastAPI/Django + hafif veritabanı + `docs/DESIGN_SYSTEM.md` uyumlu web arayüzü) ve yarı otonom karar kurallarının belirlenmesi.
- **Faz 1 (Çekirdek API & Veritabanı Şeması):** `docs/API_CONTRACT.md` uç noktalarının (`health`, `policies`, `diagnostics`, `incidents`) ayağa kaldırılması.
- **Faz 2 (Yarı Otonom Karar Destek Motoru):** Yetkisiz DHCP / ARP çakışması / port hata oranlarına göre önceliklendirme ve aksiyon öneri kuralları.
- **Faz 3 (Web Gösterge Paneli):** `docs/DESIGN_SYSTEM.md` renk jetonlarıyla 1:1 uyumlu olay izleme, saha doğrulama ve MTTR raporlama ekranları.
