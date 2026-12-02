# Ç.I.R.A.K. & K.A.L.F.A. — Çoklu-Ajan Ortak Hafıza Anayasası

Bu depo; YBS Yüksek Lisans Tezi kapsamında geliştirilen saha ağ analiz el terminali **Ç.I.R.A.K.** ile merkezdeki web tabanlı yarı otonom karar destek sistemi **K.A.L.F.A.**'nın ortak çalışma alanıdır. Tüm dokümantasyon, raporlama ve arayüz metinleri terim birliği korunarak **akademik Türkçe** ile yazılır.

## 1. Uzman Roller, Dosya Sahipliği ve Not Defterleri

| Rol Kodu | Sorumluluk Alanı | Yazma Yetkili Dosya Sınırları | Not Defteri |
| :--- | :--- | :--- | :--- |
| `orchestrator` | Dalga (wave) planlama, koordinasyon ve denetim | `AGENTS.md`, `docs/STATUS.md` | — |
| `net-backend` | Ç.I.R.A.K. L1–L7 ağ teşhis motoru, modeller ve sinyaller | `cirak/backend/*`, `cirak/core/*` | `docs/notes/net-backend.md` |
| `touch-gui` | 800×480 PySide6 dokunmatik arayüz, çift tema ve varlıklar | `cirak/gui/*`, `assets/*`, `docs/DESIGN_SYSTEM.md` | `docs/notes/touch-gui.md` |
| `sys-qa` | Raspberry Pi servisleri, kurulum, giriş/ayarlar ve testler | `install.sh`, `pyproject.toml`, `requirements.txt`, `.gitignore`, `cirak/__init__.py`, `cirak/app.py`, `cirak/config.py`, `tests/*` | `docs/notes/sys-qa.md` |
| `kalfa-dss` | K.A.L.F.A. web karar destek sistemi ve entegrasyon şeması | `kalfa/*`, `docs/API_CONTRACT.md` | `docs/notes/kalfa-dss.md` |
| `sec-audit` | Siber güvenlik, OPSEC veri arındırma ve çapraz denetim | `docs/SECURITY_POLICY.md` *(tüm repoda salt-okunur denetim)* | `docs/notes/sec-audit.md` |
| `thesis-doc` | Akademik tez dokümantasyonu, literatür ve terimler sözlüğü | `README.md`, `docs/GLOSSARY.md`, `docs/academic/*` | `docs/notes/thesis-doc.md` |

## 2. Bağlam ve Çalışma Kuralları

1. **Başlangıçta Sadece 2 Dosya Oku:** Her ajan oturumu başlarken yalnızca `docs/STATUS.md` ve kendi `docs/notes/<rol>.md` dosyasını okur. Ek kontratlar (`docs/API_CONTRACT.md`, `docs/DESIGN_SYSTEM.md`, `docs/SECURITY_POLICY.md`, `docs/GLOSSARY.md`) yalnızca görev doğrudan gerektirdiğinde açılır.
2. **Sınır İhlali Yasak:** Hiçbir ajan kendi dosya sahipliği dışındaki kod veya belgelere müdahale etmez. Başka bir rolün yapması gereken değişiklikleri `docs/STATUS.md` -> **"Sohbetler Arası Notlar"** bölümüne `[@hedef-rol]` etiketiyle **1 satır** olarak ekler.
3. **Snapshot (Anlık Fotoğraf) Kuralı:** Görev tamamlandığında ajan, kendi `docs/notes/<rol>.md` dosyasını tarihçeli log ekleyerek şişirmez; mevcut mimariyi ve açık maddeleri yansıtan **anlık fotoğraf (maks. 80 satır)** olarak günceller.
4. **Dikey Fazlar ve Önizleme:** Sıfırdan yazılacak büyük modüller (örn. `kalfa/*`) 4–5 dikey faza bölünür ve her fazda en fazla 2–3 referans dosya okunur. Görsel veya şablon üretimlerinde toplu işlem öncesi tekil önizleme onayı alınır.
5. **Akademik Terminoloji ve Sürümleme:** Tüm teknik metinlerde `docs/GLOSSARY.md` içindeki onaylı Türkçe terimler esas alınır. Tez savunması tamamlanana kadar sürümler `0.x` (`v0.4.x`, `v0.5.0` vb.) hattında tutulur; canlıya geçiş sürümü `v1.0.0` savunma sonrasında yayımlanır.
6. **İzole VM Git Senkronizasyonu:** Her ajan izole bir bulut ortamında çalıştığından, göreve başlarken mutlaka `git pull --rebase origin main` çalıştırır. Görev bitiminde **yalnızca kendi sahipliğindeki dosyaları**, kendi `docs/notes/<rol>.md` dosyasını ve `docs/STATUS.md` güncellemesini `git add` ile sahneye alır (`git add .` yasaktır), commit eder ve `git pull --rebase origin main && git push origin main` ile merkeze aktarır (`docs/STATUS.md` çakışması olursa diğer rollerin satırlarını koruyarak birleştirir).

## 3. Güvenlik, OPSEC ve Kırmızı Çizgiler (Sıfır İfşa İlkesi)

- **Gizli Anahtarlar:** API anahtarları, parolalar, SNMP community dizgileri, SSH/FTP kimlikleri, keystore, `.p8`, `.pem` ve Service Account `.json` dosyaları asla kod tabanına, git geçmişine veya not dosyalarına yazılmaz; yalnızca git dışı güvenli dizinlerden (`~/.config/cirak/` `0600` veya harici ortam değişkenleri) okunur.
- **Kampüs Ağı ve Donanım Gizliliği (OPSEC):** Açık kaynak depoda hiçbir gerçek kurum IP adresi, iç alan adı, gerçek anahtar/yönlendirici marka-model-yazılım sürümü, MAC adresi, kabin/port etiketi veya kurumsal kimlik doğrulama ipucu bulunamaz. Varsayılanlar ve testlerde yalnızca **RFC 5737** (`192.0.2.0/24`, `198.51.100.0/24`), **RFC 2606** (`example.edu`) ve **RFC 7042** sentetik değerleri kullanılır.
- **Güvenli İcra:** Tüm sistem komutları `shell=False` ve sıkı girdi doğrulamasıyla çalıştırılır; ağ keşif modülleri kampüs trafiğini kesintiye uğratmayacak pasif/kontrollü sınırlar içinde çalışır.
- **Çapraz Güvenlik Denetimi:** Her dalga sonunda veya dışa açık commit öncesinde `sec-audit` rolü tarafından sızıntı taraması yapılır; tespit edilen bulgular kapatılmadan dalga tamamlanmış sayılmaz.
- **Platform ve Ekran Paritesi:** Ç.I.R.A.K. arayüzünde **800×480 px sıfır taşma** ve `dark`/`light` 1:1 tema paritesi zorunludur; K.A.L.F.A. web arayüzü `docs/DESIGN_SYSTEM.md` renk ve terim dilini birebir korur.
