# Uzman Not Defteri: `thesis-doc` (Anlık Fotoğraf)

- **Son Güncelleme:** 2026-12-06 (Dalga 1 Tamamlandı)
- **Rol:** Akademik Dokümantasyon, Terimler Sözlüğü ve YBS Yüksek Lisans Tez Yazımı Uzmanı
- **Sahiplik Sınırı:** `README.md`, `docs/GLOSSARY.md`, `docs/academic/*` *(+ eski prototip belgelerinin OPSEC arındırması)*
- **Bağlı Kontratlar:** `docs/GLOSSARY.md`, `docs/SECURITY_POLICY.md`, `docs/API_CONTRACT.md`

## 1. Mevcut Dokümantasyon Durumu (`v0.4.x`)

- **`docs/GLOSSARY.md`:** 6 kategoride (Tez Bileşenleri, YBS/KDS metrikleri [`MTTD/MTTA/MTTR`, *Simon Döngüsü*, *HITL*, *Sıfır-Tahmin*], OSI L1–L2, OSI L3, OSI L4–L7/WLAN, Gömülü/Güvenlik) IEEE/IETF referanslı Akademik Terimler Sözlüğü oluşturuldu.
- **`README.md`:** TR/EN çift dilli akademik konumlandırma tamamlandı; `v0.4.x` aktif yetenekleri (*AutoTest, pasif `lldpd -r` + self-echo filtresi, kesintisiz `ethtool -p` Port Blink, Yetkisiz DHCP, RFC 5227 ARP, SNMPv2c, Wi-Fi/802.1X*) ile sonraki tez fazları (*SNMP CAM/MAC port lokalizasyonu* ve *K.A.L.F.A. KDS entegrasyonu*) net biçimde ayrıldı.
- **`docs/academic/danisman_sunum_ozeti.md`:** Vahap Hoca görüşmesi için YBS problem tanımı, Simon döngülü `Ç.I.R.A.K. + K.A.L.F.A.` mimarisi, `v0.4.x` modül tablosu, Faz 2–4 yol haritası ve onay başlıklarını içeren 1–2 sayfalık çerçeve metni hazırlandı.
- **OPSEC Temizliği:** `docs/cirak_ui_prototype.html` ve `docs/cirak_gui_tasarim_rehberi.md` içindeki anahtar modeli, kat/kabin etiketleri, `10.20.x.x`/`192.168.1.1`, `.edu.tr` ve gerçek OUI izleri `RFC 5737 / 2606 / 7042` (`192.0.2.x`, `198.51.100.x`, `campus.example`, `00:00:5e:00:53:xx`) değerleriyle arındırıldı.

## 2. Açık Maddeler ve Sonraki Adımlar (Dalga 2+ Hazırlığı)

- Danışman görüşmesi çıktısına göre deneysel değerlendirme bölümüne MTTD/MTTA/MTTR metriklerinin yanında uzman kullanılabilirlik ölçeği (*SUS* / *TAM*) eklenip eklenmeyeceği netleştirilecek.
- Faz 2 (CAM/MAC fiziksel port lokalizasyonu) ve Faz 3 (`kalfa/*` geliştirme fazları) ilerledikçe `docs/academic/` altında Yöntem ve Mimari Tasarım bölümleri detaylandırılacak.
