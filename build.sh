#!/usr/bin/env bash
# Black Devin Live ISO - Reproducible build wrapper
# Author: PradeepKumar
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WIN_USER="${WIN_USER:-prade}"
WIN_DOWNLOADS="/mnt/c/Users/${WIN_USER}/Downloads"
BUILD_LOG="${SCRIPT_DIR}/build.log"
STAGE_DIR="/var/tmp/black-devin-build"
CLEAN_PURGE="${CLEAN_PURGE:-0}"

for arg in "$@"; do
    case "$arg" in
        --purge)
            CLEAN_PURGE=1
            ;;
        -h|--help)
            echo "Usage: sudo ./build.sh [--purge]"
            echo "  --purge   Run 'lb clean --purge' to wipe APT/debootstrap cache before building."
            exit 0
            ;;
        *)
            echo "ERROR: Unknown argument: ${arg}" >&2
            exit 1
            ;;
    esac
done

# Must run as root for live-build / debootstrap / chroot
if [[ "${EUID}" -ne 0 ]]; then
    echo "ERROR: Please run this script with sudo: sudo ./build.sh" >&2
    exit 1
fi

# Verify required host tools are installed
MISSING_TOOLS=()
for cmd in lb debootstrap xorriso mksquashfs sha256sum rsync; do
    if ! command -v "$cmd" >/dev/null 2>&1; then
        MISSING_TOOLS+=("$cmd")
    fi
done

if [[ ${#MISSING_TOOLS[@]} -gt 0 ]]; then
    echo "ERROR: Missing required build tools: ${MISSING_TOOLS[*]}" >&2
    echo "Install them with:" >&2
    echo "  sudo apt-get update && sudo apt-get install -y live-build debootstrap xorriso squashfs-tools isolinux syslinux-utils grub-efi-amd64-bin grub-pc-bin dosfstools mtools rsync" >&2
    exit 1
fi

# live-build requires a native Linux filesystem (ext4) for mknod/symlinks/permissions.
# If invoked from a Windows NTFS mount (/mnt/*), stage the build in /var/tmp.
WORK_DIR="${SCRIPT_DIR}"
STAGED=0
if [[ "${SCRIPT_DIR}" == /mnt/* ]]; then
    echo "==> Detected Windows mount (${SCRIPT_DIR}); staging build on native ext4 at ${STAGE_DIR}..."
    mkdir -p "${STAGE_DIR}"
    rsync -a --delete \
        --chmod=Du=rwx,Dg=rx,Do=rx,Fu=rw,Fg=r,Fo=r \
        --exclude='.git/' \
        --exclude='.build/' \
        --exclude='binary/' \
        --exclude='cache/' \
        --exclude='chroot/' \
        --exclude='build.log' \
        --exclude='*.iso' \
        --exclude='*.iso.sha256' \
        --exclude='.last-dist' \
        "${SCRIPT_DIR}/" "${STAGE_DIR}/"
    WORK_DIR="${STAGE_DIR}"
    STAGED=1
fi

cd "${WORK_DIR}"

# Ensure executable bits on scripts, hooks, and desktop launchers
chmod 755 build.sh configure.sh 2>/dev/null || true
find config/hooks -type f -name '*.hook.*' -exec chmod 755 {} + 2>/dev/null || true
chmod 755 config/includes.chroot/usr/local/bin/* 2>/dev/null || true
chmod 755 config/includes.chroot/usr/local/sbin/* 2>/dev/null || true
chmod 755 config/includes.chroot/lib/live/config/* 2>/dev/null || true
chmod 755 config/includes.chroot/etc/skel/Desktop/*.desktop 2>/dev/null || true

# Auto-purge cache if target Debian distribution changed (prevents mixed caches)
TARGET_DIST="${DEBIAN_DIST:-trixie}"
LAST_DIST_FILE="${WORK_DIR}/.last-dist"
if [[ -f "${LAST_DIST_FILE}" ]]; then
    LAST_DIST="$(cat "${LAST_DIST_FILE}" 2>/dev/null || true)"
    if [[ "${LAST_DIST}" != "${TARGET_DIST}" ]]; then
        echo "==> Distribution changed (${LAST_DIST} -> ${TARGET_DIST}); forcing full cache purge."
        CLEAN_PURGE=1
    fi
elif [[ -d "${WORK_DIR}/cache" && "${CLEAN_PURGE}" -eq 0 ]]; then
    echo "==> No previous .last-dist stamp found alongside cache/; forcing full cache purge for ${TARGET_DIST}."
    CLEAN_PURGE=1
fi

if [[ "${CLEAN_PURGE}" -eq 1 ]]; then
    echo "==> Purging previous live-build artifacts and caches (lb clean --purge)..."
    lb clean --purge
else
    echo "==> Cleaning previous live-build artifacts while preserving cache (lb clean)..."
    lb clean
fi
echo "${TARGET_DIST}" > "${LAST_DIST_FILE}"

echo "==> Running configure.sh..."
bash ./configure.sh

echo "==> Starting lb build (output logged to ${BUILD_LOG})..."
set +e
lb build 2>&1 | tee "${BUILD_LOG}"
BUILD_RC=${PIPESTATUS[0]}
set -e

if [[ "${BUILD_RC}" -ne 0 ]]; then
    echo "ERROR: lb build failed with exit code ${BUILD_RC}. Check ${BUILD_LOG}." >&2
    exit "${BUILD_RC}"
fi

# Locate resulting ISO
ISO_FILE="$(find "${WORK_DIR}" -maxdepth 1 -name '*.iso' -print -quit)"
if [[ -z "${ISO_FILE}" || ! -f "${ISO_FILE}" ]]; then
    echo "ERROR: Build finished but no .iso file was found in ${WORK_DIR}." >&2
    exit 1
fi

ISO_NAME="$(basename "${ISO_FILE}")"
ISO_SIZE="$(du -h "${ISO_FILE}" | cut -f1)"
echo "==> ISO created: ${ISO_FILE} (${ISO_SIZE})"

# Compute portable SHA256 checksum (basename only)
echo "==> Computing SHA256 checksum..."
CHECKSUM="$(cd "$(dirname "${ISO_FILE}")" && sha256sum "${ISO_NAME}")"
echo "${CHECKSUM}" | tee "${SCRIPT_DIR}/${ISO_NAME}.sha256"

# Copy ISO back to project directory if staged on ext4
if [[ "${STAGED}" -eq 1 ]]; then
    echo "==> Copying ISO back to project directory: ${SCRIPT_DIR}/${ISO_NAME}"
    cp -f "${ISO_FILE}" "${SCRIPT_DIR}/${ISO_NAME}"
fi

# Verify portable checksum in project directory
echo "==> Verifying SHA256 checksum in ${SCRIPT_DIR}..."
(cd "${SCRIPT_DIR}" && sha256sum -c "${ISO_NAME}.sha256")

# Copy ISO to Windows Downloads folder if accessible
if [[ -d "${WIN_DOWNLOADS}" ]]; then
    echo "==> Copying ISO to Windows Downloads: ${WIN_DOWNLOADS}/${ISO_NAME}"
    cp -f "${ISO_FILE}" "${WIN_DOWNLOADS}/${ISO_NAME}"
    cp -f "${SCRIPT_DIR}/${ISO_NAME}.sha256" "${WIN_DOWNLOADS}/${ISO_NAME}.sha256"
    echo "==> Done! ISO is ready at: ${WIN_DOWNLOADS}/${ISO_NAME}"
else
    echo "WARNING: Windows Downloads directory not found at ${WIN_DOWNLOADS}." >&2
    echo "ISO remains available at: ${SCRIPT_DIR}/${ISO_NAME}" >&2
fi
