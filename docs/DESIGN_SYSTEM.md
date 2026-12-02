# Tasarım Sistemi ve Platformlar Arası Görsel Parite Özeti (DESIGN_SYSTEM)

Bu belge; **Ç.I.R.A.K.** (PySide6 800×480 dokunmatik el terminali) ile **K.A.L.F.A.** (web tabanlı karar destek arayüzü) arasındaki ortak endüstriyel tasarım dilini, renk jetonlarını ve ergonomi sınırlarını tanımlar.

---

## 1. Ç.I.R.A.K. Sabit Ekran Mimarisi (800×480 px — Sıfır Taşma Kuralı)

Hedef donanım Raspberry Pi 7" kapasitif dokunmatik ekrandır (`800×480 px`, LinuxFB/DRM). Hiçbir görünüm veya diyalog bu sınırı aşamaz.

| Katman | Yükseklik / Boyut | Kaynak Dosya | Kurallar |
| :--- | :--- | :--- | :--- |
| **Üst Durum Çubuğu (`TopBar`)** | `800 × 40 px` | `cirak/gui/components/top_bar.py` | Sol: Logo + `Ç.I.R.A.K.` + Aktif Profil. Sağ: Sabit renkli Ethernet/Wi-Fi durum ikonları, güç ve dijital saat (`HH:MM`). Yanıp sönen (blink) dikkat dağıtıcı ikon kullanılmaz. |
| **Ana İçerik Yığını (`QStackedWidget`)** | `800 × 398 px` | `cirak/gui/main_window.py` | 2×3 ana menü kartları (`240 × 156 px` — minimum 48 px dokunma standardının >3 katı) ve 7 alt görünüm sayfası. |
| **Alt Bilgi Çubuğu (`BottomBar`)** | `800 × 42 px` | `cirak/gui/components/bottom_bar.py` | Sol: Son L2 anahtar/port/VLAN özeti. Sağ: Aktif IPv4/CIDR adresi. |
| **Dokunmatik Diyaloglar** | Maks. `760 × 440 px` | `cirak/gui/dialogs/*` | Sanal dokunmatik klavye açıldığında dahi giriş alanları görünür kalmalıdır. |

---

## 2. Çift Tema Renk Paleti (`cirak/config.py` & `cirak/gui/theme.py`)

Hem Ç.I.R.A.K. el terminalinde hem K.A.L.F.A. web panelinde **1:1 aynı anlamsal renk rolleri** kullanılır. Varsayılan tema **Karanlık Endüstriyel (`dark`)** moddur; saha güneş/aydınlık ortamları için parlama yapmayan yumuşak gri tabanlı **Aydınlık Endüstriyel (`light`)** mod sunulur.

| Anlamsal Jeton | Karanlık Mod (`dark`) | Aydınlık Mod (`light`) | Kullanım Yeri |
| :--- | :--- | :--- | :--- |
| `bg_main` | `#020617` (Obsidian/Slate-950) | `#cbd5e1` (Parlamasız Slate-300) | Ana pencere / sayfa arka planı |
| `card_bg` | `#0f172a` (Slate-900) | `#e2e8f0` (Yumuşak Slate-200) | Kart, tablo ve alt bar gövdesi |
| `card_border` | `#1e293b` (Slate-800) | `#94a3b8` (Slate-400) | Kart ve bileşen kenarlıkları (`1px solid`) |
| `text_primary` | `#f8fafc` (Slate-50) | `#0f172a` (Slate-900) | Ana başlıklar ve birincil değerler |
| `text_secondary` | `#94a3b8` (Slate-400) | `#334155` (Slate-700) | Alt açıklamalar ve tablo başlıkları |
| `accent_cyan` | `#06b6d4` (Cyan-500) | `#0369a1` (Ocean-700) | Birincil aksiyon butonları, vurgu ve ilerleme çubuğu |
| `status_success` | `#10b981` (Emerald-500) | `#047857` (Emerald-700) | `PASSED` rozeti, aktif fiziksel link |
| `status_warning` | `#f59e0b` (Amber-500) | `#b45309` (Amber-700) | `WARNING` rozeti, profil etiketi |
| `status_error` | `#ef4444` (Red-500) | `#b91c1c` (Red-700) | `FAILED` rozeti, yetkisiz DHCP / çakışma uyarısı |

> **Not (`touch-gui` dikkatine):** Eski `docs/cirak_gui_tasarim_rehberi.md` belgesinde aydınlık mod için `#ffffff` saf beyaz geçse de, `cirak/config.py` içinde göz yorgunluğunu önlemek amacıyla `#cbd5e1` / `#e2e8f0` endüstriyel gri paleti uygulanmıştır. Doğruluk kaynağı `cirak/config.py` ve bu belgedir.

---

## 3. Tipografi ve Bileşen Kuralları

- **Arayüz Yazı Tipi:** `"DejaVu Sans", "Liberation Sans", sans-serif` (X11'siz Raspberry Pi OS Lite ile tam uyumlu).
- **Teknik / Sayısal Değerler (IP, MAC, VLAN, Gecikme, Saat):** `"DejaVu Sans Mono", "Liberation Mono", monospace`.
- **Qt QSS Kalıtım Kuralı:** Etiketlerde kutu artefaktlarını önlemek için `QLabel` her zaman `background-color: transparent; border: none;` temel kuralını korur; durum rozetleri (`BadgePass`, `BadgeWarning`, `BadgeFail`, `BadgePending`) sınıf seçicileriyle ayrıştırılır.
- **Ç.I.R.A.K. ↔ K.A.L.F.A. Görsel Paritesi:** K.A.L.F.A. web arayüzü geliştirilirken yukarıdaki renk jetonları CSS değişkenleri (`--bg-main`, `--card-bg`, `--status-error` vb.) olarak birebir eşlenecek ve durum rozetlerinde aynı Türkçe akademik terimler kullanılacaktır.
