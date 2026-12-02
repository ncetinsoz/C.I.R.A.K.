# Uzman Not Defteri: `kalfa-dss` (Anlık Fotoğraf)

**Sahiplik Sınırı:** `kalfa/*` *(Faz 1'de açılacak)*, `docs/API_CONTRACT.md`
**Bağlı Kontratlar:** `docs/API_CONTRACT.md` (`v0.4`), `docs/DESIGN_SYSTEM.md`, `docs/GLOSSARY.md`
**Durum:** Faz 0 Tamamlandı — Danışman tez teklifi için mimari, YBS karar modeli ve API sözleşmesi netleştirildi (uygulama kodu yazılmadı).

## 1. YBS Kuramsal Çerçevesi: Neden "Yarı Otonom" Karar Destek Sistemi?

K.A.L.F.A. (*Kampüs Ağları Lojistik Faaliyet Asistanı*), Herbert Simon'ın karar verme döngüsünü iki katmanlı saha-merkez mimarisine uyarlar:
1. **İstihbarat (Otonom):** Ç.I.R.A.K. saha terminallerinden gelen L1–L7 teşhis, yetkisiz DHCP, ARP çakışması ve SNMP özetlerini toplar; sakla-ve-ilet (`captured_at`) ile çevrimdışı kayıpları önler.
2. **Tasarım (Otonom Korelasyon):** Saha anomalisini pasif L2 komşuluk (`switch_label`, `port_id`, `vlan_id`) ve SNMP port hata/MAC yoğunluğuyla birleştirerek kök nedeni teşhis eder, `P1–P4` öncelik ve somut müdahale reçetesi üretir.
3. **Seçim (İnsan Döngüde / Human-in-the-Loop):** Kampüs ağlarında tam otonom port kapatma (`SNMP SET`) yanlış pozitifte veya toplu erişim noktasında hizmet kesintisi yaratabileceğinden, üretilen aksiyon önerisi ağ yöneticisinin onayına (`t_ack` -> `MTTA`) sunulur.
4. **Uygulama ve Doğrulama (Kapalı Döngü MTTR):** Saha müdahalesi sonrasında Ç.I.R.A.K.'tan gelen doğrulama testi (`verify`) olayı kapatır ve tez hipotezi için kesin `MTTR = t_verify - t_detect` metriğini hesaplar.

## 2. Yarı Otonom Karar Destek Matrisi (Saha Bulgusu -> Öncelik -> Önerilen Aksiyon)

| Saha Bulgusu (Ç.I.R.A.K. Girdisi) | Öncelik | Kök Neden Çıkarımı | Üretilen Yarı Otonom Aksiyon Önerisi |
| :--- | :--- | :--- | :--- |
| `has_rogue=true` (özellikle `rogue.response_time_ms < trusted`) | **P1 Kritik** | İzinsiz yönlendirici / sahte ağ geçidi (MitM veya kesinti riski) | Hedef L2 portu (`port_id`) karantinaya al, anahtarda *DHCP Snooping untrusted* denetimi yap, saha ekibini ilgili porta yönlendir. |
| `arp-conflict`: `is_gateway_ip=true` (`GATEWAY_SPOOF_SUSPECT`) | **P1 Kritik** | Varsayılan ağ geçidi IP çakışması veya ARP zehirlenmesi şüphesi | Rakip MAC (`oui_class`) portunu tespit et, *Dynamic ARP Inspection (DAI)* politikasını işlet ve acil saha izolasyonu başlat. |
| `arp-conflict`: `DUPLICATE_IP` (`is_gateway_ip=false`) | **P2 Yüksek** | Yetkisiz statik IP ataması veya hatalı DHCP kapsam örtüşmesi | Çakışan iki MAC adresini raporla; istemciyi dinamik DHCP adreslemeye döndür veya DHCP dışlama (exclusion) aralığını güncelle. |
| `is_unauthorized_switch=true` veya portta çoklu MAC + `STP-BPDU` | **P2 Yüksek** | Priz ucuna izinsiz masaüstü anahtar/dağıtıcı bağlanması | Köprü döngüsü (loop) riski uyarısı aç; ilgili kenar portta *BPDU Guard* ve maksimum MAC sınırı (*port-security*) uygulanmasını öner. |
| L1 `speed_mbps < min_link_speed` / `HALF` dupleks / SNMP `error_rate_pct > %1` | **P3 Orta** | Fiziksel kablo/konnektör kusuru veya dupleks uyuşmazlığı | Patch kablo ve priz sonlandırmasını yenile, port otomatik müzakere (*auto-negotiation*) ayarını kontrol et, ardından L1 doğrulaması al. |
| SNMP `temperature_c >= 65.0` veya yüksek `cpu_load_pct` | **P3 Orta** | Kenar kabin iklimlendirme yetersizliği veya yayın (broadcast) fırtınası | Kabin fan/iklimlendirme kontrolü için saha iş emri oluştur ve port yayın trafiği artışını incele. |
| `dhcp_responded=false` veya iç erişim `PASSED` / dış DNS-HTTP `FAILED` | **P3 Orta** | Hatalı erişim `vlan_id`, 802.1X yetkilendirme veya çıkış duvarı kısıtı | Portun mevcut `vlan_id` değerini politika profiliyle karşılaştır; erişim VLAN ataması ve DNS iletici erişimini düzelt. |
| `autotest` `overall_status=PASSED` ve açık olay mevcut | **P4 Bilgi** | Müdahale başarılı / priz referans değerlerde | Açık olayı `VERIFIED_CLOSED` durumuna geçir, `MTTA` ve `MTTR` metriklerini kesinleştir; aksi halde sağlıklı baz çizgisi (baseline) kaydet. |

## 3. Önerilen Hafif Teknoloji Yığını (`v0.x` Tez Prototipi)

- **Arka Uç Çatısı:** `Python 3.12` + **FastAPI** + **Pydantic v2** (Ç.I.R.A.K. ile tekil Python dil ekosistemi, otomatik JSON şema doğrulaması ve OpenAPI dokümantasyonu).
- **Veritabanı Katmanı:** **SQLite (WAL modu)** + `SQLAlchemy 2.x` (harici sunucu kurulum yükü olmadan tek dosyada ACID bütünlüğü; savunma sonrası `v1.0.0` sürümünde PostgreSQL'e doğrudan taşınabilir ORM katmanı).
- **Web Arayüzü:** **Jinja2 + HTMX + Vanilla CSS** (`docs/DESIGN_SYSTEM.md` `dark`/`light` CSS değişkenleriyle 1:1 endüstriyel renk/tipografi paritesi; ağır JS/SPA derleme bağımlılığı içermez).
- **Güvenlik & OPSEC Katmanı:** Ters vekil üzerinde `TLS 1.3`, veritabanında `SHA-256` özetli `Bearer` cihaz jetonları, şema düzeyinde gizli bilgi reddi (`400`) ve tez çıktıları için deterministik HMAC-SHA256 `RFC 5737/2606/7042` anonimleştirme motoru (`export_redacted`).

## 4. Dikey Geliştirme Fazları (`kalfa/*` Yol Haritası)

1. **Faz 1 — Çekirdek API, Veri Şeması ve Politika Dağıtımı:** `kalfa/` paket iskeleti, SQLite WAL tabloları, `Bearer` kimlik doğrulama, `GET /health`, `GET /policies/active` ve `POST /diagnostics/autotest` uç noktaları + `pytest` doğrulaması.
2. **Faz 2 — Olay Alımı ve Yarı Otonom Karar Motoru:** `POST /incidents/rogue-dhcp`, `POST /incidents/arp-conflict`, `POST /telemetry/snmp-summary` uç noktaları; L2/SNMP korelasyonlu deterministik `P1–P4` karar motoru ve aksiyon reçetesi üreticisi.
3. **Faz 3 — Web Karar Destek Paneli (`DESIGN_SYSTEM.md` Paritesi):** HTMX tabanlı canlı olay izleme tablosu, yönetici karar onay/red ekranı (`POST /incidents/{id}/decision`) ve `dark`/`light` tema desteği *(toplu şablon öncesi tekil ekran önizleme onayıyla)*.
4. **Faz 4 — Saha Doğrulama, MTTR Analitiği ve OPSEC Tez İhracı:** `POST /incidents/{id}/verify` kapanış döngüsü, `MTTA`/`MTTR` özet göstergeleri ve danışman/tez raporlaması için otomatik OPSEC maskeli CSV/JSON dışa aktarım uç noktası.

## 5. Açık Maddeler ve Sınır Notları

- Danışman/Orkestratör Faz 1 onayına kadar `kalfa/` altında uygulama kodu oluşturulmayacaktır.
- `net-backend` Dalga 2 istemci geliştirirken `docs/API_CONTRACT.md` (`v0.4`) zarf ve uç noktalarını esas alacaktır.
