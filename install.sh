#!/usr/bin/env bash
# ==============================================================================
# Ç.I.R.A.K. (Çok Amaçlı İnceleme, Raporlama ve Ağ Keşif Cihazı)
# Raspberry Pi 4 + 7" Dokunmatik Ekran Otomatik Kurulum ve Yapılandırma Betiği
# ==============================================================================

set -eo pipefail

# Renk tanımları
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
BOLD='\033[1m'
NC='\033[0m' # No Color

echo -e "${CYAN}${BOLD}"
echo "  ================================================================"
echo "    Ç.I.R.A.K. El Terminali Kurulum ve Yapılandırma Motoru       "
echo "    Raspberry Pi 4 (Raspberry Pi OS Lite 64-bit / Bookworm)      "
echo "  ================================================================"
echo -e "${NC}"

# 1. Kullanıcı ve Dizin Tespiti
ACTUAL_USER="${SUDO_USER:-$USER}"
USER_HOME=$(getent passwd "$ACTUAL_USER" | cut -d: -f6)
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="${REPO_DIR}/.venv"

echo -e "${BLUE}[INFO]${NC} Kurulum Kullanıcısı: ${BOLD}${ACTUAL_USER}${NC}"
echo -e "${BLUE}[INFO]${NC} Kullanıcı Ev Dizini: ${BOLD}${USER_HOME}${NC}"
echo -e "${BLUE}[INFO]${NC} Proje Kaynak Dizini: ${BOLD}${REPO_DIR}${NC}"

# Sudo kontrolü
SUDO_CMD=""
if [ "$EUID" -ne 0 ]; then
    if command -v sudo >/dev/null 2>&1; then
        SUDO_CMD="sudo"
    else
        echo -e "${RED}[HATA]${NC} Bu betiğin sistem paketlerini kurabilmesi için root veya sudo yetkisi gereklidir."
        exit 1
    fi
fi

# 2. Sistem Paket Listesinin Güncellenmesi ve Gereksinimlerin Kurulması
echo -e "\n${CYAN}==> 1/6: Sistem APT Bağımlılıkları Kuruluyor...${NC}"
$SUDO_CMD apt-get update -y

SYSTEM_PACKAGES=(
    # Temel derleme ve Python araçları
    python3
    python3-venv
    python3-pip
    python3-dev
    build-essential
    git
    curl

    # Ağ teşhis ve katman analiz paketleri (Yalnızca kodda kullanılan en az araç seti)
    ethtool
    lldpd
    arp-scan
    iperf3
    iproute2
    iputils-ping
    iputils-arping
    wireless-tools
    iw

    # Linux yetkilendirme (Least Privilege)
    libcap2-bin

    # PySide6 / Qt6 DRM/KMS ve LinuxFB grafik ve font bağımlılıkları (X11'siz Lite OS için)
    libgl1
    libgl1-mesa-dri
    libglx-mesa0
    libegl1
    libgles2
    libxkbcommon0
    libfontconfig1
    libdbus-1-3
    libinput10
    libudev1
    libglib2.0-0
    fonts-noto-color-emoji
    fonts-dejavu-core
    fonts-freefont-ttf
)

echo -e "${BLUE}[INFO]${NC} Paketler yükleniyor: ${SYSTEM_PACKAGES[*]}"
$SUDO_CMD DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends "${SYSTEM_PACKAGES[@]}"

# 3. Arka Plan Ağ Servislerinin Yapılandırılması (Cisco CDP + IEEE LLDP)
echo -e "\n${CYAN}==> 2/6: Arka Plan Ağ Servisleri (Cisco CDP & LLDP) Etkinleştiriliyor...${NC}"
if systemctl list-unit-files | grep -q lldpd.service; then
    # lldpd servisinin sadece pasif dinleme (-r: receive-only) modunda Cisco CDP (-c) ve EDP (-e) paketlerini yakalamasını sağla
    echo 'DAEMON_ARGS="-c -e -r"' | $SUDO_CMD tee /etc/default/lldpd >/dev/null
    $SUDO_CMD systemctl enable lldpd.service
    $SUDO_CMD systemctl restart lldpd.service
    echo -e "${GREEN}[OK]${NC} lldpd servisi pasif (receive-only) Cisco CDP (-c) ve LLDP desteğiyle aktif edildi."
fi

# Kablosuz ağ arayüzünü (wlan0) rfkill kilidinden çıkar ve aktif et
if command -v rfkill >/dev/null 2>&1; then
    $SUDO_CMD rfkill unblock wifi 2>/dev/null || true
fi
$SUDO_CMD ip link set wlan0 up 2>/dev/null || true

# Türkiye Wi-Fi bölge kodunu kalıcı tanımla (5 GHz ve 2.4 GHz tüm kanallar için)
if command -v raspi-config >/dev/null 2>&1; then
    $SUDO_CMD raspi-config nonint do_wifi_country TR 2>/dev/null || true
fi

## Donanım erişim grupları (Ekran, dokunmatik evdev, TTY konsol ve ağ)
for grp in video input render netdev tty; do
    if getent group "$grp" >/dev/null; then
        $SUDO_CMD usermod -aG "$grp" "$ACTUAL_USER" || true
    fi
done
echo -e "${GREEN}[OK]${NC} Donanım erişim grupları (video, input, render, netdev, tty) tanımlandı."

# Eski boş /home/user/cirak klasörü varsa temizle (Python modül çakışmasını önle)
if [ -d "${USER_HOME}/cirak" ] && [ "${USER_HOME}/cirak" != "${REPO_DIR}" ]; then
    rm -rf "${USER_HOME}/cirak" 2>/dev/null || true
fi

# 4. Python Sanal Ortamının (.venv) Kurulması (--copies ile izole ikili)
echo -e "\n${CYAN}==> 3/6: Python Sanal Ortamı (.venv) Hazırlanıyor...${NC}"

if [ ! -d "$VENV_DIR" ]; then
    echo -e "${BLUE}[INFO]${NC} İzole sanal ortam oluşturuluyor (--copies): ${VENV_DIR}"
    python3 -m venv --copies "$VENV_DIR"
fi

# Mevcut .venv sembolik bağ içeriyorsa /usr/bin/python3'ü etkilememek için yerel kopyaya dönüştür
PYTHON_BIN="$VENV_DIR/bin/python3"
if [ -L "$PYTHON_BIN" ]; then
    SYS_PYTHON_SRC=$(readlink -f "$PYTHON_BIN")
    rm -f "$PYTHON_BIN" "$VENV_DIR/bin/python"
    cp "$SYS_PYTHON_SRC" "$PYTHON_BIN"
    chmod 0750 "$PYTHON_BIN"
    ln -sf python3 "$VENV_DIR/bin/python"
fi

# Pip güncelleme ve gereksinimlerin yüklenmesi
echo -e "${BLUE}[INFO]${NC} Python kütüphaneleri yükleniyor (PySide6, Scapy, Netifaces, Pytest)..."
"$VENV_DIR/bin/pip" install --upgrade pip setuptools wheel
"$VENV_DIR/bin/pip" install -r "${REPO_DIR}/requirements.txt"

# Projeyi geliştirici modunda bağlama
"$VENV_DIR/bin/pip" install -e "${REPO_DIR}"

echo -e "${GREEN}[OK]${NC} Python bağımlılıkları başarıyla yüklendi."

# 5. Linux Yetkilendirmeleri (En Az Yetki - Sistem /usr/bin/python3 ikilisine DOKUNULMAZ)
echo -e "\n${CYAN}==> 4/6: Linux Yetkilendirmeleri (Least Privilege Capabilities) Tanımlanıyor...${NC}"

if [ -L "$PYTHON_BIN" ] || [[ "$PYTHON_BIN" == /usr/* ]] || [[ "$PYTHON_BIN" == /bin/* ]]; then
    echo -e "${RED}[GÜVENLİK HATASI]${NC} Sistem genelindeki Python ikilisine setcap verilmesi engellendi: ${PYTHON_BIN}"
    exit 1
fi

ACTUAL_GROUP=$(id -gn "$ACTUAL_USER")
$SUDO_CMD chown "root:${ACTUAL_GROUP}" "$PYTHON_BIN"
$SUDO_CMD chmod 0750 "$PYTHON_BIN"
$SUDO_CMD ln -sf python3 "$VENV_DIR/bin/python"
$SUDO_CMD setcap cap_net_raw,cap_net_admin+eip "$PYTHON_BIN"
echo -e "${GREEN}[OK]${NC} Yalnızca izole '${PYTHON_BIN}' (0750) ikilisine 'cap_net_raw,cap_net_admin+eip' tanımlandı."

# Dokunmatik ekrandan güvenli kapatma ve dar kapsamlı ağ/saat komutları için NOEXEC sudoers kuralları
SUDOERS_FILE="/etc/sudoers.d/cirak-power"
TMP_SUDOERS=$(mktemp)
cat > "$TMP_SUDOERS" <<EOF
# Ç.I.R.A.K. En Az Yetki (Least Privilege) Sudoers Kuralları - Kabuk kaçışı (NOEXEC) korumalı
Cmnd_Alias CIRAK_POWER = /usr/bin/systemctl poweroff, /usr/bin/systemctl reboot, /usr/sbin/poweroff, /usr/sbin/reboot
Cmnd_Alias CIRAK_TIME  = /usr/bin/timedatectl set-ntp true
Cmnd_Alias CIRAK_WIFI  = /usr/sbin/rfkill unblock wifi, /usr/sbin/iw dev wlan0 scan
Cmnd_Alias CIRAK_NET   = /usr/sbin/ip link set dev eth0 down, \
                         /usr/sbin/ip link set dev eth0 up, \
                         /usr/sbin/ip link set wlan0 up, \
                         /usr/sbin/ip link set dev eth0 address *, \
                         /usr/sbin/ip link add link eth0 name eth0.* type vlan id *, \
                         /usr/sbin/ip link set dev eth0.* up, \
                         /usr/sbin/ip link delete eth0.*, \
                         /usr/sbin/ip -4 addr flush dev eth0*, \
                         /usr/sbin/ip addr add * dev eth0*, \
                         /usr/sbin/ip route replace default via * dev eth0*
Cmnd_Alias CIRAK_DENY  = /usr/sbin/ip netns *, /usr/sbin/ip * netns *, /usr/sbin/ip *-batch*, /usr/sbin/ip *-force*

${ACTUAL_USER} ALL=(root) NOPASSWD: NOEXEC: CIRAK_POWER, CIRAK_TIME, CIRAK_WIFI, CIRAK_NET, !CIRAK_DENY
EOF

if $SUDO_CMD visudo -cf "$TMP_SUDOERS" >/dev/null; then
    $SUDO_CMD install -o root -g root -m 0440 "$TMP_SUDOERS" "$SUDOERS_FILE"
    rm -f "$TMP_SUDOERS"
    echo -e "${GREEN}[OK]${NC} Dar kapsamlı ve NOEXEC korumalı sudoers yetkileri doğrulandı (${SUDOERS_FILE})."
else
    rm -f "$TMP_SUDOERS"
    echo -e "${RED}[HATA]${NC} Sudoers sözdizimi doğrulaması başarısız oldu!"
    exit 1
fi


# 6. Global CLI Başlatıcı (/usr/local/bin/cirak)
echo -e "\n${CYAN}==> 5/6: CLI Başlatıcı Script Oluşturuluyor...${NC}"

LAUNCHER_SCRIPT="/usr/local/bin/cirak"
$SUDO_CMD bash -c "cat > ${LAUNCHER_SCRIPT}" <<EOF
#!/usr/bin/env bash
# Ç.I.R.A.K. Başlatıcı Kısayolu

export REPO_DIR="${REPO_DIR}"
export VENV_PYTHON="${VENV_DIR}/bin/python3"
export PYTHONPATH="${REPO_DIR}"

cd "${REPO_DIR}"

# Ekranda X11 veya Wayland yoksa doğrudan Raspberry Pi LinuxFB ve dokunmatik evdev kullan
if [ -z "\$DISPLAY" ] && [ -z "\$WAYLAND_DISPLAY" ]; then
    export QT_QPA_PLATFORM=linuxfb
    export QT_QPA_GENERIC_PLUGINS=evdevtouch
fi

exec "\$VENV_PYTHON" -m cirak.app "\$@"
EOF

$SUDO_CMD chmod +x "$LAUNCHER_SCRIPT"
echo -e "${GREEN}[OK]${NC} '${LAUNCHER_SCRIPT}' oluşturuldu. Konsoldan doğrudan 'cirak' yazarak başlatabilirsiniz."

# 7. Systemd Açılış Servisi (/etc/systemd/system/cirak.service)
SERVICE_FILE="/etc/systemd/system/cirak.service"
echo -e "${BLUE}[INFO]${NC} Açılışta otomatik başlama için systemd servisi yapılandırılıyor..."

# Ekranı çalan standart getty@tty1 konsol servisini devreden çıkar
$SUDO_CMD systemctl stop getty@tty1.service 2>/dev/null || true
$SUDO_CMD systemctl disable getty@tty1.service 2>/dev/null || true

$SUDO_CMD bash -c "cat > ${SERVICE_FILE}" <<EOF
[Unit]
Description=Ç.I.R.A.K. El Terminali Dokunmatik UI Servisi
After=network.target sound.target
Conflicts=getty@tty1.service

[Service]
Type=simple
User=${ACTUAL_USER}
WorkingDirectory=${REPO_DIR}
AmbientCapabilities=CAP_NET_RAW CAP_NET_ADMIN
Environment=PYTHONUNBUFFERED=1
Environment=QT_QPA_PLATFORM=linuxfb
Environment=QT_QPA_GENERIC_PLUGINS=evdevtouch
TTYPath=/dev/tty1
TTYReset=yes
TTYVHangup=yes
StandardInput=tty
StandardOutput=journal
StandardError=journal
ExecStart=${VENV_DIR}/bin/python3 -m cirak.app --fullscreen
Restart=always
RestartSec=2

[Install]
WantedBy=multi-user.target
EOF

$SUDO_CMD systemctl daemon-reload
$SUDO_CMD systemctl enable cirak.service
echo -e "${GREEN}[OK]${NC} Ç.I.R.A.K. servisi otomatik başlangıca eklendi (${SERVICE_FILE})."
echo -e "${GREEN}[OK]${NC} Cihaz açıldığında doğrudan Ç.I.R.A.K. el terminali arayüzü ile başlayacaktır."

# Endüstriyel El Terminali Sessiz Açılış (Quiet Boot / Konsol Yazılarını Gizleme)
CMDLINE_PATH="/boot/firmware/cmdline.txt"
[ ! -f "$CMDLINE_PATH" ] && CMDLINE_PATH="/boot/cmdline.txt"

if [ -f "$CMDLINE_PATH" ]; then
    echo -e "${BLUE}[INFO]${NC} Sessiz açılış (Quiet Appliance Boot) ayarları kontrol ediliyor..."
    if ! grep -q "quiet splash" "$CMDLINE_PATH"; then
        $SUDO_CMD sed -i 's/$/ quiet splash loglevel=3 vt.global_cursor_default=0/' "$CMDLINE_PATH" 2>/dev/null || true
        echo -e "${GREEN}[OK]${NC} Konsol akış yazıları gizlendi, profesyonel açılış yapılandırıldı."
    fi
fi

# Plymouth OS Açılış Görseli (Linux çekirdek açılışından itibaren Ç.I.R.A.K. logosu)
SPLASH_IMG="${REPO_DIR}/assets/images/cirak_splash_800x480.png"
if [ -f "$SPLASH_IMG" ] && [ -d "/usr/share/plymouth/themes/pix" ]; then
    $SUDO_CMD cp "$SPLASH_IMG" "/usr/share/plymouth/themes/pix/splash.png" 2>/dev/null || true
    echo -e "${GREEN}[OK]${NC} OS açılış görseli (Plymouth Splash) Ç.I.R.A.K. ile güncellendi."
fi

# 8. Otomatik Testlerin Çalıştırılması ve Doğrulama
echo -e "\n${CYAN}==> 6/6: Otomatik Test Paketi (Pytest) Doğrulanıyor...${NC}"
echo -e "${BLUE}[INFO]${NC} Backend ve UI duman testleri çalıştırılıyor..."

if "$VENV_DIR/bin/pytest" -v "${REPO_DIR}/tests"; then
    echo -e "\n${GREEN}${BOLD}✓ TEBRİKLER! Tüm otomatik testler başarıyla geçti.${NC}"
else
    echo -e "\n${RED}[UYARI] Bazı testler başarısız oldu. Lütfen yukarıdaki çıktıyı kontrol edin.${NC}"
fi

echo -e "\n${CYAN}${BOLD}================================================================${NC}"
echo -e "${GREEN}${BOLD}  Kurulum Başarıyla Tamamlandı!                                 ${NC}"
echo -e "${CYAN}${BOLD}================================================================${NC}"
echo -e "Kullanım Seçenekleri:"
echo -e "  1. Servisi Hemen Başlatma:    ${BOLD}sudo systemctl start cirak.service${NC}"
echo -e "  2. Manuel Konsoldan Başlatma:  ${BOLD}cirak${NC} (veya ${BOLD}cirak --fullscreen${NC})"
echo -e "  3. Testleri Yeniden Koşma:     ${BOLD}${VENV_DIR}/bin/pytest -v${NC}"
echo -e "  4. Servis Durumu İzleme:        ${BOLD}systemctl status cirak.service${NC}"
echo -e "  * Servis zaten otomatik başlangıca eklenmiştir; yeniden başlattığınızda doğrudan açılacaktır."
echo -e "${CYAN}================================================================${NC}\n"
