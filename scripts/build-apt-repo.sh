#!/usr/bin/env bash
# Build a standard Debian APT repository for black-devin-base (GitHub Pages friendly)
# Usage: ./scripts/build-apt-repo.sh <DEB_DIR> <OUT_DIR> [DIST]
# Optional GPG signing: set APT_GPG_KEY_ID to generate Release.gpg, InRelease, and archive keyring.
set -euo pipefail

DEB_DIR="${1:-dist}"
OUT_DIR="${2:-apt-repo}"
DIST="${3:-trixie}"
ARCH="amd64"
COMPONENT="main"

if ! command -v dpkg-scanpackages >/dev/null 2>&1; then
    echo "ERROR: dpkg-scanpackages (dpkg-dev) is required." >&2
    exit 1
fi

shopt -s nullglob
DEBS=("${DEB_DIR}"/black-devin-base_*.deb)
shopt -u nullglob
if [[ ${#DEBS[@]} -eq 0 ]]; then
    echo "ERROR: No black-devin-base_*.deb found in ${DEB_DIR}." >&2
    exit 1
fi

POOL_DIR="${OUT_DIR}/pool/${COMPONENT}/b/black-devin-base"
BIN_DIR="${OUT_DIR}/dists/${DIST}/${COMPONENT}/binary-${ARCH}"
mkdir -p "${POOL_DIR}" "${BIN_DIR}"

cp -f "${DEBS[@]}" "${POOL_DIR}/"

(
    cd "${OUT_DIR}"
    dpkg-scanpackages --multiversion "pool/${COMPONENT}" > "dists/${DIST}/${COMPONENT}/binary-${ARCH}/Packages"
    gzip -9c "dists/${DIST}/${COMPONENT}/binary-${ARCH}/Packages" > "dists/${DIST}/${COMPONENT}/binary-${ARCH}/Packages.gz"
)

REL_FILE="${OUT_DIR}/dists/${DIST}/Release"
{
    echo "Origin: Black Devin"
    echo "Label: Black Devin"
    echo "Suite: ${DIST}"
    echo "Codename: ${DIST}"
    echo "Date: $(LC_ALL=C date -Ru)"
    echo "Architectures: amd64 all"
    echo "Components: ${COMPONENT}"
    echo "Description: Black Devin base system packages and control plane"
    echo "MD5Sum:"
    for f in "${BIN_DIR}/Packages" "${BIN_DIR}/Packages.gz"; do
        rel="${f#"${OUT_DIR}/dists/${DIST}/"}"
        printf " %s %16d %s\n" "$(md5sum "$f" | awk '{print $1}')" "$(wc -c < "$f")" "${rel}"
    done
    echo "SHA256:"
    for f in "${BIN_DIR}/Packages" "${BIN_DIR}/Packages.gz"; do
        rel="${f#"${OUT_DIR}/dists/${DIST}/"}"
        printf " %s %16d %s\n" "$(sha256sum "$f" | awk '{print $1}')" "$(wc -c < "$f")" "${rel}"
    done
} > "${REL_FILE}"

if [[ -n "${APT_GPG_KEY_ID:-}" ]] && command -v gpg >/dev/null 2>&1; then
    echo "==> Signing APT Release with GPG key ${APT_GPG_KEY_ID}..."
    PASS_FILE=""
    cleanup_gpg_pass() {
        [[ -n "${PASS_FILE}" && -f "${PASS_FILE}" ]] && rm -f "${PASS_FILE}" || true
    }
    trap cleanup_gpg_pass EXIT

    GPG_SIGN_OPTS=(--batch --yes --pinentry-mode loopback)
    if [[ -n "${APT_GPG_PASSPHRASE:-}" ]]; then
        PASS_FILE="$(mktemp /tmp/bd-gpg-pass-XXXXXX)"
        chmod 0600 "${PASS_FILE}"
        printf '%s' "${APT_GPG_PASSPHRASE}" > "${PASS_FILE}"
        GPG_SIGN_OPTS+=(--passphrase-file "${PASS_FILE}")
    else
        GPG_SIGN_OPTS+=(--passphrase "")
    fi

    gpg "${GPG_SIGN_OPTS[@]}" -u "${APT_GPG_KEY_ID}" -abs -o "${OUT_DIR}/dists/${DIST}/Release.gpg" "${REL_FILE}"
    gpg "${GPG_SIGN_OPTS[@]}" -u "${APT_GPG_KEY_ID}" --clearsign -o "${OUT_DIR}/dists/${DIST}/InRelease" "${REL_FILE}"
    gpg --batch --yes --export "${APT_GPG_KEY_ID}" > "${OUT_DIR}/black-devin-archive.gpg"
    cleanup_gpg_pass
    PASS_FILE=""
else
    echo "==> APT_GPG_KEY_ID not set; generated unsigned repo metadata (configure APT_GPG_PRIVATE_KEY secret for signed InRelease)."
fi

cat > "${OUT_DIR}/index.html" <<EOF
<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>Black Devin APT Repository</title></head>
<body style="font-family:system-ui,sans-serif;max-width:720px;margin:2rem auto;background:#0b1120;color:#e2e8f0;padding:1rem;">
<h1>Black Devin APT Repository</h1>
<p>Debian <strong>${DIST}</strong> repository for <code>black-devin-base</code>.</p>
<pre>sudo black-devin-ctl apt-repo enable</pre>
</body>
</html>
EOF

echo "==> APT repository generated at ${OUT_DIR} (${#DEBS[@]} package(s))."
