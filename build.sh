#!/usr/bin/env bash
# Black Devin Live ISO - Reproducible build wrapper
# Author: PradeepKumar
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# Portable optional artifact export directory:
# 1) Explicit EXPORT_DIR=/path
# 2) Explicit WIN_USER=name -> /mnt/c/Users/name/Downloads
# 3) Auto-derive WSL Windows user from /mnt/c/Users/<user>/...
EXPORT_DIR="${EXPORT_DIR:-}"
if [[ -z "${EXPORT_DIR}" && -n "${WIN_USER:-}" ]]; then
    EXPORT_DIR="/mnt/c/Users/${WIN_USER}/Downloads"
elif [[ -z "${EXPORT_DIR}" && "${SCRIPT_DIR}" =~ ^/mnt/c/Users/([^/]+)/ ]]; then
    if [[ -r /proc/version ]] && grep -qi microsoft /proc/version 2>/dev/null; then
        EXPORT_DIR="/mnt/c/Users/${BASH_REMATCH[1]}/Downloads"
    fi
fi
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
        --exclude='*.sha256.asc' \
        --exclude='*.sbom.cdx.json' \
        --exclude='*.packages.txt' \
        --exclude='config/packages.chroot/*.deb' \
        --exclude='dist/' \
        --exclude='.last-dist' \
        "${SCRIPT_DIR}/" "${STAGE_DIR}/"
    WORK_DIR="${STAGE_DIR}"
    STAGED=1
fi

cd "${WORK_DIR}"

# Ensure executable bits on scripts, hooks, and desktop launchers
chmod 755 build.sh configure.sh test-iso.sh 2>/dev/null || true
chmod 755 scripts/*.sh 2>/dev/null || true
find config/hooks -type f -name '*.hook.*' -exec chmod 755 {} + 2>/dev/null || true
chmod 755 config/includes.chroot/usr/local/bin/* 2>/dev/null || true
chmod 755 config/includes.chroot/usr/local/sbin/* 2>/dev/null || true
chmod 755 config/includes.chroot/lib/live/config/* 2>/dev/null || true
chmod 755 config/includes.chroot/etc/skel/Desktop/*.desktop 2>/dev/null || true

# Stage optional offline Android Studio tarball into config/includes.chroot/tmp/
STAGED_AS_TAR=""
cleanup_staged_assets() {
    if [[ -n "${STAGED_AS_TAR}" && -f "${STAGED_AS_TAR}" ]]; then
        rm -f "${STAGED_AS_TAR}"
    fi
    rm -f "${WORK_DIR}/config/includes.chroot/tmp/android-studio-"*.tar.gz \
          "${WORK_DIR}/config/includes.chroot/tmp/rust-toolchain-cache.tar.gz" 2>/dev/null || true
    rm -rf "${WORK_DIR}/config/includes.chroot/tmp/bd-toolchains" 2>/dev/null || true
}
trap cleanup_staged_assets EXIT

shopt -s nullglob
AS_ASSETS=("${SCRIPT_DIR}/assets/android-studio-"*.tar.gz)
shopt -u nullglob
if [[ ${#AS_ASSETS[@]} -gt 0 ]]; then
    mkdir -p "${WORK_DIR}/config/includes.chroot/tmp"
    SRC_AS="${AS_ASSETS[-1]}"
    STAGED_AS_TAR="${WORK_DIR}/config/includes.chroot/tmp/$(basename "${SRC_AS}")"
    echo "==> Staging Android Studio archive for chroot hook: $(basename "${SRC_AS}")"
    cp -f "${SRC_AS}" "${STAGED_AS_TAR}"
fi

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

# Stage cached Rust toolchain archive (if present) so chroot hooks skip slow/flaky CDN downloads
TOOLCHAIN_CACHE="${WORK_DIR}/cache/black-devin-toolchains"
mkdir -p "${TOOLCHAIN_CACHE}"
if [[ -f "${TOOLCHAIN_CACHE}/rust.tar.gz" ]]; then
    mkdir -p "${WORK_DIR}/config/includes.chroot/tmp"
    echo "==> Staging cached Rust toolchain for chroot hook: rust.tar.gz"
    cp -f "${TOOLCHAIN_CACHE}/rust.tar.gz" "${WORK_DIR}/config/includes.chroot/tmp/rust-toolchain-cache.tar.gz"
fi

# Pre-fetch, SHA256-verify, cache, and stage all locked upstream toolchains
fetch_verified_toolchain() {
    local fname="$1"
    local url="$2"
    local expected_sha="$3"
    local cache_path="${TOOLCHAIN_CACHE}/${fname}"
    local stage_path="${WORK_DIR}/config/includes.chroot/tmp/bd-toolchains/${fname}"

    if [[ -f "${cache_path}" ]]; then
        local got_sha
        got_sha="$(sha256sum "${cache_path}" | awk '{print $1}')"
        if [[ "${got_sha}" == "${expected_sha}" ]]; then
            echo "==> [cache hit] ${fname} (SHA256 verified)"
            cp -f "${cache_path}" "${stage_path}"
            return 0
        fi
        echo "WARN: Cached ${fname} SHA256 mismatch (${got_sha} != ${expected_sha}); re-downloading..." >&2
        rm -f "${cache_path}"
    fi

    echo "==> Downloading ${fname}..."
    curl -C - --retry 5 --retry-delay 5 --connect-timeout 30 -fL "${url}" -o "${cache_path}.part"
    local got_sha
    got_sha="$(sha256sum "${cache_path}.part" | awk '{print $1}')"
    if [[ "${got_sha}" != "${expected_sha}" ]]; then
        rm -f "${cache_path}.part"
        echo "ERROR: SHA256 mismatch for ${fname}! Expected ${expected_sha}, got ${got_sha}" >&2
        exit 1
    fi
    mv -f "${cache_path}.part" "${cache_path}"
    echo "==> Verified ${fname} (SHA256 OK)"
    cp -f "${cache_path}" "${stage_path}"
}

LOCK_FILE="${WORK_DIR}/config/toolchains.lock"
if [[ -f "${LOCK_FILE}" ]]; then
    echo "==> Syncing SHA256-locked upstream toolchains from config/toolchains.lock..."
    # shellcheck disable=SC1090
    source "${LOCK_FILE}"
    rm -rf "${WORK_DIR}/config/includes.chroot/tmp/bd-toolchains"
    mkdir -p "${WORK_DIR}/config/includes.chroot/tmp/bd-toolchains"
    cp -f "${LOCK_FILE}" "${WORK_DIR}/config/includes.chroot/tmp/bd-toolchains/toolchains.lock"
    if [[ -f "${WORK_DIR}/config/pip-tools.requirements.txt" ]]; then
        cp -f "${WORK_DIR}/config/pip-tools.requirements.txt" "${WORK_DIR}/config/includes.chroot/tmp/bd-toolchains/pip-tools.requirements.txt"
        PIP_REQ_SHA="$(sha256sum "${WORK_DIR}/config/pip-tools.requirements.txt" | awk '{print $1}')"
        if [[ -f "${TOOLCHAIN_CACHE}/venv-tools.tar.gz" && -f "${TOOLCHAIN_CACHE}/venv-tools.req.sha256" ]] \
            && [[ "$(cat "${TOOLCHAIN_CACHE}/venv-tools.req.sha256")" == "${PIP_REQ_SHA}" ]]; then
            echo "==> [cache hit] venv-tools.tar.gz (pip-tools.requirements.txt SHA256 matched)"
            cp -f "${TOOLCHAIN_CACHE}/venv-tools.tar.gz" "${WORK_DIR}/config/includes.chroot/tmp/bd-toolchains/venv-tools.tar.gz"
        fi
    fi
    fetch_verified_toolchain "${GO_FILE}" "${GO_URL}" "${GO_SHA256}"
    fetch_verified_toolchain "${ANDROID_CMDLINE_FILE}" "${ANDROID_CMDLINE_URL}" "${ANDROID_CMDLINE_SHA256}"
    fetch_verified_toolchain "${GHIDRA_FILE}" "${GHIDRA_URL}" "${GHIDRA_SHA256}"
    fetch_verified_toolchain "${JADX_FILE}" "${JADX_URL}" "${JADX_SHA256}"
    fetch_verified_toolchain "${APKTOOL_JAR_FILE}" "${APKTOOL_JAR_URL}" "${APKTOOL_JAR_SHA256}"
    fetch_verified_toolchain "${APKTOOL_WRAPPER_FILE}" "${APKTOOL_WRAPPER_URL}" "${APKTOOL_WRAPPER_SHA256}"
    fetch_verified_toolchain "${GITLEAKS_FILE}" "${GITLEAKS_URL}" "${GITLEAKS_SHA256}"
    fetch_verified_toolchain "${TRIVY_FILE}" "${TRIVY_URL}" "${TRIVY_SHA256}"
    fetch_verified_toolchain "${RADARE2_FILE}" "${RADARE2_URL}" "${RADARE2_SHA256}"
    fetch_verified_toolchain "${GEF_FILE}" "${GEF_URL}" "${GEF_SHA256}"
    fetch_verified_toolchain "${CYBERCHEF_FILE}" "${CYBERCHEF_URL}" "${CYBERCHEF_SHA256}"
    fetch_verified_toolchain "${UV_FILE}" "${UV_URL}" "${UV_SHA256}"
    fetch_verified_toolchain "${MISE_FILE}" "${MISE_URL}" "${MISE_SHA256}"
fi

# Build versioned black-devin-base .deb package into config/packages.chroot/
if [[ -f ./scripts/build-deb.sh ]]; then
    echo "==> Building black-devin-base .deb package into config/packages.chroot/..."
    if [[ -z "${GIT_COMMIT:-}" ]]; then
        _sha="$(git -c safe.directory="${SCRIPT_DIR}" -C "${SCRIPT_DIR}" rev-parse --short HEAD 2>/dev/null || echo unknown)"
        if [[ "${_sha}" != "unknown" ]] && [[ -n "$(git -c safe.directory="${SCRIPT_DIR}" -C "${SCRIPT_DIR}" status --porcelain 2>/dev/null)" ]]; then
            _sha="${_sha}-dirty"
        fi
        GIT_COMMIT="${_sha}"
    fi
    GIT_COMMIT="${GIT_COMMIT}" bash ./scripts/build-deb.sh "${WORK_DIR}/config/packages.chroot"
fi

echo "==> Starting lb build (output logged to ${BUILD_LOG})..."
set +e
lb build 2>&1 | tee "${BUILD_LOG}"
BUILD_RC=${PIPESTATUS[0]}
set -e

if [[ "${BUILD_RC}" -ne 0 ]]; then
    echo "ERROR: lb build failed with exit code ${BUILD_RC}. Check ${BUILD_LOG}." >&2
    exit "${BUILD_RC}"
fi

# Cache /opt/rust and /opt/adlab/venv-tools archives for faster/resilient future rebuilds
if [[ ! -f "${TOOLCHAIN_CACHE}/rust.tar.gz" && -x "${WORK_DIR}/chroot/opt/rust/cargo/bin/rustc" ]]; then
    mkdir -p "${TOOLCHAIN_CACHE}"
    echo "==> Caching /opt/rust toolchain for faster rebuilds: ${TOOLCHAIN_CACHE}/rust.tar.gz"
    tar -C "${WORK_DIR}/chroot/opt" -czf "${TOOLCHAIN_CACHE}/rust.tar.gz" rust || rm -f "${TOOLCHAIN_CACHE}/rust.tar.gz"
fi
if [[ -n "${PIP_REQ_SHA:-}" && -x "${WORK_DIR}/chroot/opt/adlab/venv-tools/bin/frida" ]]; then
    if [[ ! -f "${TOOLCHAIN_CACHE}/venv-tools.tar.gz" || ! -f "${TOOLCHAIN_CACHE}/venv-tools.req.sha256" || "$(cat "${TOOLCHAIN_CACHE}/venv-tools.req.sha256")" != "${PIP_REQ_SHA}" ]]; then
        mkdir -p "${TOOLCHAIN_CACHE}"
        echo "==> Caching /opt/adlab/venv-tools for faster rebuilds: ${TOOLCHAIN_CACHE}/venv-tools.tar.gz"
        if tar -C "${WORK_DIR}/chroot/opt/adlab" -czf "${TOOLCHAIN_CACHE}/venv-tools.tar.gz" venv-tools; then
            echo "${PIP_REQ_SHA}" > "${TOOLCHAIN_CACHE}/venv-tools.req.sha256"
        else
            rm -f "${TOOLCHAIN_CACHE}/venv-tools.tar.gz" "${TOOLCHAIN_CACHE}/venv-tools.req.sha256"
        fi
    fi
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

# Export package manifest & CycloneDX 1.5 SBOM
MANIFEST_OUT="${SCRIPT_DIR}/${ISO_NAME}.packages.txt"
SBOM_OUT="${SCRIPT_DIR}/${ISO_NAME}.sbom.cdx.json"
ISO_SHA="$(awk '{print $1}' "${SCRIPT_DIR}/${ISO_NAME}.sha256")"
if [[ -f "${WORK_DIR}/live-image-amd64.packages" ]]; then
    cp -f "${WORK_DIR}/live-image-amd64.packages" "${MANIFEST_OUT}"
    echo "==> Package manifest written: ${MANIFEST_OUT}"

    python3 - "${WORK_DIR}/live-image-amd64.packages" "${SBOM_OUT}" "${ISO_NAME}" "${ISO_SHA}" "${WORK_DIR}/config/includes.chroot/etc/black-devin-build.conf" <<'PYEOF'
import datetime, json, pathlib, sys, uuid

pkg_path, out_path, iso_name, iso_sha, conf_path = sys.argv[1:6]
meta = {"OS_NAME": "Black Devin", "OS_VERSION": "1.0.0", "PROFILE": "full", "DEBIAN_DIST": "trixie"}
if pathlib.Path(conf_path).is_file():
    for line in pathlib.Path(conf_path).read_text(encoding="utf-8").splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            meta[k.strip()] = v.strip().strip('"')

components = []
for raw in pathlib.Path(pkg_path).read_text(encoding="utf-8", errors="replace").splitlines():
    parts = raw.strip().split()
    if len(parts) >= 2:
        name, ver = parts[0], parts[1]
        base_name = name.split(":", 1)[0]
        arch = name.split(":", 1)[1] if ":" in name else "amd64"
        components.append({
            "type": "library",
            "name": name,
            "version": ver,
            "purl": f"pkg:deb/debian/{base_name}@{ver}?arch={arch}",
        })

sbom = {
    "bomFormat": "CycloneDX",
    "specVersion": "1.5",
    "serialNumber": f"urn:uuid:{uuid.uuid4()}",
    "version": 1,
    "metadata": {
        "timestamp": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "component": {
            "type": "operating-system",
            "name": meta["OS_NAME"],
            "version": meta["OS_VERSION"],
            "description": f"{meta['OS_NAME']} ({meta['DEBIAN_DIST']}, profile={meta['PROFILE']}) - {iso_name}",
            "hashes": [{"alg": "SHA-256", "content": iso_sha}],
        },
    },
    "components": components,
}
pathlib.Path(out_path).write_text(json.dumps(sbom, indent=2) + "\n", encoding="utf-8")
print(f"==> CycloneDX 1.5 SBOM written: {out_path} ({len(components)} components)")
PYEOF
fi

# Optional GPG detached signature when GPG_KEY_ID is provided
if [[ -n "${GPG_KEY_ID:-}" ]] && command -v gpg >/dev/null 2>&1; then
    SIG_OUT="${SCRIPT_DIR}/${ISO_NAME}.sha256.asc"
    echo "==> Signing ${ISO_NAME}.sha256 with GPG key ${GPG_KEY_ID}..."
    gpg --batch --yes --armor --detach-sign --local-user "${GPG_KEY_ID}" \
        --output "${SIG_OUT}" "${SCRIPT_DIR}/${ISO_NAME}.sha256"
    gpg --verify "${SIG_OUT}" "${SCRIPT_DIR}/${ISO_NAME}.sha256"
    echo "==> GPG signature verified: ${SIG_OUT}"
fi

# Copy ISO and release artifacts to optional EXPORT_DIR (e.g. Windows Downloads)
if [[ -n "${EXPORT_DIR}" && -d "${EXPORT_DIR}" ]]; then
    echo "==> Copying ISO and artifacts to export directory: ${EXPORT_DIR}/"
    cp -f "${ISO_FILE}" "${EXPORT_DIR}/${ISO_NAME}"
    cp -f "${SCRIPT_DIR}/${ISO_NAME}.sha256" "${EXPORT_DIR}/${ISO_NAME}.sha256"
    [[ -f "${MANIFEST_OUT}" ]] && cp -f "${MANIFEST_OUT}" "${EXPORT_DIR}/${ISO_NAME}.packages.txt"
    [[ -f "${SBOM_OUT}" ]] && cp -f "${SBOM_OUT}" "${EXPORT_DIR}/${ISO_NAME}.sbom.cdx.json"
    [[ -f "${SCRIPT_DIR}/${ISO_NAME}.sha256.asc" ]] && cp -f "${SCRIPT_DIR}/${ISO_NAME}.sha256.asc" "${EXPORT_DIR}/${ISO_NAME}.sha256.asc"
    echo "==> Done! ISO is ready at: ${EXPORT_DIR}/${ISO_NAME}"
else
    echo "==> Done! ISO is ready at: ${SCRIPT_DIR}/${ISO_NAME}"
fi
