#!/usr/bin/env bash
# Black Devin Live ISO - live-build configuration script
# Author: PradeepKumar
set -euo pipefail

# ---------------------------------------------------------------------------
# Customizable settings (override via environment variables if desired)
# ---------------------------------------------------------------------------
OS_NAME="${OS_NAME:-Black Devin}"
DEFAULT_OS_VERSION="1.0.0"
if [[ -f VERSION ]]; then
    DEFAULT_OS_VERSION="$(tr -d ' \t\r\n' < VERSION)"
fi
OS_VERSION="${OS_VERSION:-${DEFAULT_OS_VERSION}}"
OS_HOSTNAME="${OS_HOSTNAME:-black-devin}"
OS_PUBLISHER="${OS_PUBLISHER:-PradeepKumar}"
ISO_VOLUME="${ISO_VOLUME:-BLACK_DEVIN}"
LIVE_USER="${LIVE_USER:-user}"
DESKTOP="${DESKTOP:-xfce}"          # "xfce" or "cli"
PROFILE="${PROFILE:-full}"          # "core", "dev", "cyber", or "full"
DEBIAN_DIST="${DEBIAN_DIST:-trixie}"
case "${DEBIAN_DIST}" in
    bookworm) DEFAULT_DEBIAN_VERSION="12" ;;
    trixie)   DEFAULT_DEBIAN_VERSION="13" ;;
    forky)    DEFAULT_DEBIAN_VERSION="14" ;;
    *)        DEFAULT_DEBIAN_VERSION="${DEBIAN_DIST}" ;;
esac
DEBIAN_VERSION="${DEBIAN_VERSION:-${DEFAULT_DEBIAN_VERSION}}"
ARCH="${ARCH:-amd64}"
ARCHIVE_AREAS="main contrib non-free-firmware"

# Validate DESKTOP option
if [[ "$DESKTOP" != "xfce" && "$DESKTOP" != "cli" ]]; then
    echo "ERROR: DESKTOP must be 'xfce' or 'cli' (got: '$DESKTOP')." >&2
    exit 1
fi

# Validate PROFILE option
if [[ "$PROFILE" != "core" && "$PROFILE" != "dev" && "$PROFILE" != "cyber" && "$PROFILE" != "full" ]]; then
    echo "ERROR: PROFILE must be 'core', 'dev', 'cyber', or 'full' (got: '$PROFILE')." >&2
    exit 1
fi

echo "==> Configuring ${OS_NAME} v${OS_VERSION} (${DEBIAN_DIST}/${ARCH}, desktop=${DESKTOP}, profile=${PROFILE})..."

# Ensure config directories exist
mkdir -p config/archives config/preseed config/package-lists config/packages.chroot config/hooks/normal config/includes.chroot

# Export metadata so the chroot hook can read the chosen OS name/hostname/mode
cat > config/includes.chroot/etc/black-devin-build.conf <<EOF
OS_NAME="${OS_NAME}"
OS_VERSION="${OS_VERSION}"
OS_HOSTNAME="${OS_HOSTNAME}"
OS_PUBLISHER="${OS_PUBLISHER}"
LIVE_USER="${LIVE_USER}"
DESKTOP="${DESKTOP}"
PROFILE="${PROFILE}"
DEBIAN_DIST="${DEBIAN_DIST}"
DEBIAN_VERSION="${DEBIAN_VERSION}"
EOF

# Toggle modular profile package lists cleanly
rm -f config/package-lists/profile-dev.list.chroot config/package-lists/profile-cyber.list.chroot
if [[ "$PROFILE" == "dev" || "$PROFILE" == "full" ]]; then
    cp -f config/profiles/dev.list config/package-lists/profile-dev.list.chroot
    echo "==> Enabled dev profile (config/package-lists/profile-dev.list.chroot)."
fi
if [[ "$PROFILE" == "cyber" || "$PROFILE" == "full" ]]; then
    cp -f config/profiles/cyber.list config/package-lists/profile-cyber.list.chroot
    echo "==> Enabled cyber profile (config/package-lists/profile-cyber.list.chroot)."
fi

# Toggle desktop package list cleanly based on DESKTOP=xfce vs DESKTOP=cli
DESKTOP_LIST="config/package-lists/desktop.list.chroot"
if [[ "$DESKTOP" == "xfce" ]]; then
    cat > "$DESKTOP_LIST" <<'EOF'
# XFCE 4.20 Lightweight Desktop Environment + LightDM + Calamares Installer
xfce4
xfce4-terminal
xfce4-whiskermenu-plugin
xfce4-screenshooter
xfce4-clipman-plugin
xfce4-taskmanager
xfce4-notifyd
xfce4-power-manager
mousepad
ristretto
gvfs
gvfs-backends
thunar-volman
lightdm
lightdm-gtk-greeter
dbus-x11
xserver-xorg
network-manager-gnome
thunar-archive-plugin
file-roller
pipewire-audio
pavucontrol
gparted
fonts-dejavu
fonts-noto-core
fonts-jetbrains-mono
fonts-inter
fonts-font-awesome
arc-theme
orchis-gtk-theme
papirus-icon-theme
breeze-cursor-theme
slick-greeter
xfce4-screensaver
picom
rofi
xcape
xfce4-genmon-plugin
xfce4-systemload-plugin
starship
zsh-autosuggestions
zsh-syntax-highlighting
python3-gi
gir1.2-gtk-4.0
gir1.2-adw-1
calamares
calamares-settings-debian
EOF
else
    rm -f "$DESKTOP_LIST"
    echo "==> Minimal CLI-only mode selected (removed ${DESKTOP_LIST})."
fi

# Run live-build configuration for a hybrid BIOS + UEFI bootable ISO
lb config noauto \
    --mode debian \
    --distribution "${DEBIAN_DIST}" \
    --parent-distribution "${DEBIAN_DIST}" \
    --architectures "${ARCH}" \
    --archive-areas "${ARCHIVE_AREAS}" \
    --mirror-bootstrap "http://deb.debian.org/debian/" \
    --mirror-chroot "http://deb.debian.org/debian/" \
    --mirror-binary "http://deb.debian.org/debian/" \
    --mirror-chroot-security "http://security.debian.org/debian-security/" \
    --mirror-binary-security "http://security.debian.org/debian-security/" \
    --binary-images iso-hybrid \
    --chroot-squashfs-compression-type zstd \
    --chroot-squashfs-compression-level 12 \
    --bootloaders "syslinux,grub-efi" \
    --debian-installer none \
    --iso-application "${OS_NAME}" \
    --iso-preparer "${OS_PUBLISHER}" \
    --iso-publisher "${OS_PUBLISHER}" \
    --iso-volume "${ISO_VOLUME}" \
    --linux-packages "linux-image linux-headers" \
    --apt-indices false \
    --memtest none \
    --security true \
    --updates true \
    --bootappend-live "boot=live components hostname=${OS_HOSTNAME} username=${LIVE_USER} locales=en_US.UTF-8 keyboard-layouts=us apparmor=1 security=apparmor init_on_alloc=1 init_on_free=1 slab_nomerge pti=on vsyscall=none randomize_kstack_offset=on intel_iommu=on amd_iommu=on iommu=pt quiet splash" \
    --bootappend-live-failsafe "boot=live components hostname=${OS_HOSTNAME} username=${LIVE_USER} memtest noapic noapm nodma nomce nolapic nosmp nosplash vga=788" \
    "${@}"

# Ensure all chroot hooks are executable
chmod +x config/hooks/normal/*.hook.chroot 2>/dev/null || true

echo "==> Configuration complete for ${OS_NAME} (hostname=${OS_HOSTNAME}, desktop=${DESKTOP}, profile=${PROFILE})."
