#!/usr/bin/env bash
# Build the versioned black-devin-base_*.deb package from canonical repo files.
# Usage: ./scripts/build-deb.sh [OUTPUT_DIR]
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
OUT_DIR="${1:-${REPO_ROOT}/config/packages.chroot}"

if ! command -v dpkg-deb >/dev/null 2>&1; then
    echo "ERROR: dpkg-deb is required to build black-devin-base." >&2
    exit 1
fi

DEFAULT_VER="1.0.0"
if [[ -f "${REPO_ROOT}/VERSION" ]]; then
    DEFAULT_VER="$(tr -d ' \t\r\n' < "${REPO_ROOT}/VERSION")"
fi

OS_NAME="${OS_NAME:-Black Devin}"
OS_VERSION="${OS_VERSION:-${DEFAULT_VER}}"
OS_PUBLISHER="${OS_PUBLISHER:-PradeepKumar}"
DEBIAN_DIST="${DEBIAN_DIST:-trixie}"
DEBIAN_VERSION="${DEBIAN_VERSION:-13}"
PROFILE="${PROFILE:-full}"
BUILD_DATE="${BUILD_DATE:-$(date -u +%Y-%m-%dT%H:%M:%SZ)}"
GIT_COMMIT="${GIT_COMMIT:-$(git -C "${REPO_ROOT}" rev-parse --short HEAD 2>/dev/null || echo unknown)}"

STAGE="$(mktemp -d /tmp/black-devin-deb-XXXXXX)"
trap 'rm -rf "${STAGE}"' EXIT

PKG_ROOT="${STAGE}/black-devin-base_${OS_VERSION}_all"
mkdir -p \
    "${PKG_ROOT}/DEBIAN" \
    "${PKG_ROOT}/usr/local/bin" \
    "${PKG_ROOT}/usr/local/sbin" \
    "${PKG_ROOT}/usr/local/lib/black-devin-oobe" \
    "${PKG_ROOT}/usr/local/lib/black-devin-center" \
    "${PKG_ROOT}/usr/share/polkit-1/actions" \
    "${PKG_ROOT}/usr/share/applications" \
    "${PKG_ROOT}/usr/share/desktop-directories" \
    "${PKG_ROOT}/usr/share/xsessions" \
    "${PKG_ROOT}/etc/apparmor.d" \
    "${PKG_ROOT}/etc/fail2ban/jail.d" \
    "${PKG_ROOT}/etc/xdg/menus/applications-merged" \
    "${PKG_ROOT}/etc/xdg/autostart" \
    "${PKG_ROOT}/etc/skel/.config/Thunar" \
    "${PKG_ROOT}/etc/sysctl.d" \
    "${PKG_ROOT}/etc/apt/apt.conf.d" \
    "${PKG_ROOT}/etc/environment.d" \
    "${PKG_ROOT}/etc/logrotate.d" \
    "${PKG_ROOT}/etc/firefox-esr/policies" \
    "${PKG_ROOT}/etc/skel/.config/Code/User" \
    "${PKG_ROOT}/etc/skel/.config/Code - Insiders/User" \
    "${PKG_ROOT}/etc/lightdm" \
    "${PKG_ROOT}/usr/share/backgrounds" \
    "${PKG_ROOT}/etc/nftables.d" \
    "${PKG_ROOT}/etc/systemd/system" \
    "${PKG_ROOT}/etc/systemd/system-sleep" \
    "${PKG_ROOT}/etc/systemd/system/polkit.service.d" \
    "${PKG_ROOT}/etc/systemd/system/systemd-logind.service.d" \
    "${PKG_ROOT}/etc/systemd/journald.conf.d" \
    "${PKG_ROOT}/etc/systemd/system.conf.d" \
    "${PKG_ROOT}/etc/udev/rules.d" \
    "${PKG_ROOT}/etc/xdg/xfce4/panel" \
    "${PKG_ROOT}/etc/modprobe.d" \
    "${PKG_ROOT}/etc/security/limits.d" \
    "${PKG_ROOT}/etc/systemd/coredump.conf.d" \
    "${PKG_ROOT}/etc/ssh/sshd_config.d" \
    "${PKG_ROOT}/etc/NetworkManager/conf.d" \
    "${PKG_ROOT}/etc/systemd/resolved.conf.d" \
    "${PKG_ROOT}/etc/audit/rules.d" \
    "${PKG_ROOT}/etc/bash_completion.d" \
    "${PKG_ROOT}/etc/sudoers.d" \
    "${PKG_ROOT}/etc/polkit-1/rules.d" \
    "${PKG_ROOT}/etc/security/pwquality.conf.d" \
    "${PKG_ROOT}/etc/profile.d"

SRC_CHROOT="${REPO_ROOT}/config/includes.chroot"

# Install executables (0755)
for f in black-devin-ctl black-devin-setup black-devin-panel-status black-devin-oobe black-devin-oobe-session black-devin-center black-devin-panic black-devin-webapp adlab adlab-avd firefox-lab install-black-devin; do
    install -m 0755 "${SRC_CHROOT}/usr/local/bin/${f}" "${PKG_ROOT}/usr/local/bin/${f}"
done
for f in black-devin-bootloader-config black-devin-postinstall black-devin-oobe-apply black-devin-oobe-handoff-cleanup black-devin-provision black-devin-mount-harden black-devin-pre-upgrade-snapshot; do
    install -m 0755 "${SRC_CHROOT}/usr/local/sbin/${f}" "${PKG_ROOT}/usr/local/sbin/${f}"
done

# Install First-Boot OOBE library modules, Polkit policy, xsession, and desktop entries (0644)
for f in "${SRC_CHROOT}/usr/local/lib/black-devin-oobe/"*.py; do
    install -m 0644 "${f}" "${PKG_ROOT}/usr/local/lib/black-devin-oobe/$(basename "${f}")"
done
for f in "${SRC_CHROOT}/usr/local/lib/black-devin-center/"*.py; do
    install -m 0644 "${f}" "${PKG_ROOT}/usr/local/lib/black-devin-center/$(basename "${f}")"
done
install -m 0644 "${SRC_CHROOT}/usr/share/polkit-1/actions/org.blackdevin.oobe.policy" \
    "${PKG_ROOT}/usr/share/polkit-1/actions/org.blackdevin.oobe.policy"
install -m 0644 "${SRC_CHROOT}/usr/share/polkit-1/actions/org.blackdevin.ctl.policy" \
    "${PKG_ROOT}/usr/share/polkit-1/actions/org.blackdevin.ctl.policy"
install -m 0644 "${SRC_CHROOT}/usr/share/applications/black-devin-oobe.desktop" \
    "${PKG_ROOT}/usr/share/applications/black-devin-oobe.desktop"
install -m 0644 "${SRC_CHROOT}/usr/share/applications/black-devin-center.desktop" \
    "${PKG_ROOT}/usr/share/applications/black-devin-center.desktop"
for f in "${SRC_CHROOT}/usr/share/applications/"bd-*.desktop; do
    install -m 0644 "${f}" "${PKG_ROOT}/usr/share/applications/$(basename "${f}")"
done
for f in "${SRC_CHROOT}/usr/share/desktop-directories/"black-devin-*.directory; do
    install -m 0644 "${f}" "${PKG_ROOT}/usr/share/desktop-directories/$(basename "${f}")"
done
install -m 0644 "${SRC_CHROOT}/etc/xdg/menus/applications-merged/black-devin.menu" \
    "${PKG_ROOT}/etc/xdg/menus/applications-merged/black-devin.menu"
install -m 0644 "${SRC_CHROOT}/etc/apparmor.d/code-insiders" \
    "${PKG_ROOT}/etc/apparmor.d/code-insiders"
for aa_prof in usr.local.bin.black-devin-panic usr.local.bin.black-devin-webapp usr.local.bin.adlab; do
    install -m 0644 "${SRC_CHROOT}/etc/apparmor.d/${aa_prof}" \
        "${PKG_ROOT}/etc/apparmor.d/${aa_prof}"
done
install -m 0755 "${SRC_CHROOT}/etc/systemd/system-sleep/99-black-devin-resume" \
    "${PKG_ROOT}/etc/systemd/system-sleep/99-black-devin-resume"
install -m 0644 "${SRC_CHROOT}/etc/fail2ban/jail.d/10-black-devin.conf" \
    "${PKG_ROOT}/etc/fail2ban/jail.d/10-black-devin.conf"
install -m 0644 "${SRC_CHROOT}/usr/share/xsessions/black-devin-oobe.desktop" \
    "${PKG_ROOT}/usr/share/xsessions/black-devin-oobe.desktop"
install -m 0644 "${SRC_CHROOT}/etc/xdg/autostart/black-devin-oobe.desktop" \
    "${PKG_ROOT}/etc/xdg/autostart/black-devin-oobe.desktop"
install -m 0644 "${SRC_CHROOT}/etc/skel/.config/Thunar/uca.xml" \
    "${PKG_ROOT}/etc/skel/.config/Thunar/uca.xml"

# Install config files (0644)
install -m 0644 "${SRC_CHROOT}/etc/sysctl.d/99-black-devin-privacy.conf" \
    "${PKG_ROOT}/etc/sysctl.d/99-black-devin-privacy.conf"
install -m 0644 "${SRC_CHROOT}/etc/environment.d/50-black-devin-toolchains.conf" \
    "${PKG_ROOT}/etc/environment.d/50-black-devin-toolchains.conf"
install -m 0644 "${SRC_CHROOT}/etc/environment.d/60-black-devin-privacy.conf" \
    "${PKG_ROOT}/etc/environment.d/60-black-devin-privacy.conf"
install -m 0644 "${SRC_CHROOT}/etc/apt/apt.conf.d/80-black-devin-timeshift-autosnap" \
    "${PKG_ROOT}/etc/apt/apt.conf.d/80-black-devin-timeshift-autosnap"
install -m 0644 "${SRC_CHROOT}/etc/logrotate.d/black-devin-sudo-io" \
    "${PKG_ROOT}/etc/logrotate.d/black-devin-sudo-io"
install -m 0644 "${SRC_CHROOT}/etc/firefox-esr/policies/policies.json" \
    "${PKG_ROOT}/etc/firefox-esr/policies/policies.json"
install -m 0644 "${SRC_CHROOT}/etc/skel/.config/Code/User/settings.json" \
    "${PKG_ROOT}/etc/skel/.config/Code/User/settings.json"
install -m 0644 "${SRC_CHROOT}/etc/skel/.config/Code - Insiders/User/settings.json" \
    "${PKG_ROOT}/etc/skel/.config/Code - Insiders/User/settings.json"
install -m 0644 "${SRC_CHROOT}/etc/lightdm/slick-greeter.conf" \
    "${PKG_ROOT}/etc/lightdm/slick-greeter.conf"
install -m 0644 "${SRC_CHROOT}/usr/share/backgrounds/black-devin-login.png" \
    "${PKG_ROOT}/usr/share/backgrounds/black-devin-login.png"
install -m 0644 "${SRC_CHROOT}/etc/sysctl.d/99-black-devin-perf.conf" \
    "${PKG_ROOT}/etc/sysctl.d/99-black-devin-perf.conf"
install -m 0644 "${SRC_CHROOT}/etc/udev/rules.d/60-black-devin-iosched.rules" \
    "${PKG_ROOT}/etc/udev/rules.d/60-black-devin-iosched.rules"
install -m 0644 "${SRC_CHROOT}/etc/systemd/journald.conf.d/10-black-devin.conf" \
    "${PKG_ROOT}/etc/systemd/journald.conf.d/10-black-devin.conf"
install -m 0644 "${SRC_CHROOT}/etc/systemd/system.conf.d/10-black-devin-fast-shutdown.conf" \
    "${PKG_ROOT}/etc/systemd/system.conf.d/10-black-devin-fast-shutdown.conf"
install -m 0644 "${SRC_CHROOT}/etc/systemd/system/black-devin-oobe-cleanup.service" \
    "${PKG_ROOT}/etc/systemd/system/black-devin-oobe-cleanup.service"
install -m 0644 "${SRC_CHROOT}/etc/systemd/system/black-devin-provision.service" \
    "${PKG_ROOT}/etc/systemd/system/black-devin-provision.service"
install -m 0644 "${SRC_CHROOT}/etc/systemd/system/black-devin-mount-hardening.service" \
    "${PKG_ROOT}/etc/systemd/system/black-devin-mount-hardening.service"
install -m 0644 "${SRC_CHROOT}/etc/systemd/system/black-devin-aide-init.service" \
    "${PKG_ROOT}/etc/systemd/system/black-devin-aide-init.service"
install -m 0644 "${SRC_CHROOT}/etc/systemd/system/polkit.service.d/10-hidepid.conf" \
    "${PKG_ROOT}/etc/systemd/system/polkit.service.d/10-hidepid.conf"
install -m 0644 "${SRC_CHROOT}/etc/systemd/system/systemd-logind.service.d/10-hidepid.conf" \
    "${PKG_ROOT}/etc/systemd/system/systemd-logind.service.d/10-hidepid.conf"
install -m 0644 "${SRC_CHROOT}/etc/xdg/xfce4/panel/genmon-6.rc" \
    "${PKG_ROOT}/etc/xdg/xfce4/panel/genmon-6.rc"
install -m 0644 "${SRC_CHROOT}/etc/sysctl.d/99-adlab-hardening.conf" \
    "${PKG_ROOT}/etc/sysctl.d/99-adlab-hardening.conf"
install -m 0644 "${SRC_CHROOT}/etc/nftables.d/99-adlab-egress-block.nft" \
    "${PKG_ROOT}/etc/nftables.d/99-adlab-egress-block.nft"
install -m 0644 "${SRC_CHROOT}/etc/systemd/system/black-devin-adlab-isolation.service" \
    "${PKG_ROOT}/etc/systemd/system/black-devin-adlab-isolation.service"
install -m 0644 "${SRC_CHROOT}/etc/modprobe.d/99-black-devin-hardening.conf" \
    "${PKG_ROOT}/etc/modprobe.d/99-black-devin-hardening.conf"
install -m 0644 "${SRC_CHROOT}/etc/security/limits.d/99-black-devin-hardening.conf" \
    "${PKG_ROOT}/etc/security/limits.d/99-black-devin-hardening.conf"
install -m 0644 "${SRC_CHROOT}/etc/systemd/coredump.conf.d/10-black-devin.conf" \
    "${PKG_ROOT}/etc/systemd/coredump.conf.d/10-black-devin.conf"
install -m 0644 "${SRC_CHROOT}/etc/ssh/sshd_config.d/99-black-devin-hardening.conf" \
    "${PKG_ROOT}/etc/ssh/sshd_config.d/99-black-devin-hardening.conf"
install -m 0644 "${SRC_CHROOT}/etc/NetworkManager/conf.d/10-privacy-mac.conf" \
    "${PKG_ROOT}/etc/NetworkManager/conf.d/10-privacy-mac.conf"
install -m 0644 "${SRC_CHROOT}/etc/NetworkManager/conf.d/20-dns-resolved.conf" \
    "${PKG_ROOT}/etc/NetworkManager/conf.d/20-dns-resolved.conf"
install -m 0644 "${SRC_CHROOT}/etc/NetworkManager/conf.d/30-disable-connectivity-check.conf" \
    "${PKG_ROOT}/etc/NetworkManager/conf.d/30-disable-connectivity-check.conf"
install -m 0644 "${SRC_CHROOT}/etc/systemd/resolved.conf.d/10-black-devin-privacy.conf" \
    "${PKG_ROOT}/etc/systemd/resolved.conf.d/10-black-devin-privacy.conf"
install -m 0644 "${SRC_CHROOT}/etc/audit/rules.d/99-black-devin.rules" \
    "${PKG_ROOT}/etc/audit/rules.d/99-black-devin.rules"
install -m 0644 "${SRC_CHROOT}/etc/bash_completion.d/black-devin" \
    "${PKG_ROOT}/etc/bash_completion.d/black-devin"
install -m 0440 "${SRC_CHROOT}/etc/sudoers.d/10-black-devin-policy" \
    "${PKG_ROOT}/etc/sudoers.d/10-black-devin-policy"
install -m 0440 "${SRC_CHROOT}/etc/sudoers.d/20-black-devin-tiers" \
    "${PKG_ROOT}/etc/sudoers.d/20-black-devin-tiers"
install -m 0644 "${SRC_CHROOT}/etc/black-devin-sudo-banner" \
    "${PKG_ROOT}/etc/black-devin-sudo-banner"
install -m 0644 "${SRC_CHROOT}/etc/polkit-1/rules.d/50-black-devin-tiers.rules" \
    "${PKG_ROOT}/etc/polkit-1/rules.d/50-black-devin-tiers.rules"
install -m 0644 "${SRC_CHROOT}/etc/security/pwquality.conf.d/99-black-devin.conf" \
    "${PKG_ROOT}/etc/security/pwquality.conf.d/99-black-devin.conf"
install -m 0644 "${SRC_CHROOT}/etc/profile.d/90-black-devin-umask.sh" \
    "${PKG_ROOT}/etc/profile.d/90-black-devin-umask.sh"

# Generate /etc/black-devin-release (0644)
cat > "${PKG_ROOT}/etc/black-devin-release" <<EOF
OS_NAME="${OS_NAME}"
OS_VERSION="${OS_VERSION}"
OS_PUBLISHER="${OS_PUBLISHER}"
DEBIAN_BASE="${DEBIAN_VERSION} (${DEBIAN_DIST})"
PROFILE="${PROFILE}"
BUILD_DATE="${BUILD_DATE}"
GIT_COMMIT="${GIT_COMMIT}"
EOF
chmod 0644 "${PKG_ROOT}/etc/black-devin-release"

# Optional bundled Minisign public key (never private keys)
if [[ -f "${SRC_CHROOT}/etc/black-devin/release-signing.pub" ]]; then
    mkdir -p "${PKG_ROOT}/etc/black-devin"
    install -m 0644 "${SRC_CHROOT}/etc/black-devin/release-signing.pub" \
        "${PKG_ROOT}/etc/black-devin/release-signing.pub"
fi

# Populate Debian package metadata
sed "s|@VERSION@|${OS_VERSION}|g" \
    "${REPO_ROOT}/packages/black-devin-base/DEBIAN/control.in" > "${PKG_ROOT}/DEBIAN/control"
chmod 0644 "${PKG_ROOT}/DEBIAN/control"
install -m 0644 "${REPO_ROOT}/packages/black-devin-base/DEBIAN/conffiles" \
    "${PKG_ROOT}/DEBIAN/conffiles"
install -m 0755 "${REPO_ROOT}/packages/black-devin-base/DEBIAN/preinst" \
    "${PKG_ROOT}/DEBIAN/preinst"
install -m 0755 "${REPO_ROOT}/packages/black-devin-base/DEBIAN/postinst" \
    "${PKG_ROOT}/DEBIAN/postinst"

mkdir -p "${OUT_DIR}"
rm -f "${OUT_DIR}"/black-devin-base_*.deb
OUT_DEB="${OUT_DIR}/black-devin-base_${OS_VERSION}_all.deb"

dpkg-deb --root-owner-group --build "${PKG_ROOT}" "${OUT_DEB}"
echo "==> Built package: ${OUT_DEB}"
