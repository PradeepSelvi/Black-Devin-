#!/usr/bin/env bats
# Black Devin CLI & packaging regression tests (non-destructive, runs unprivileged in CI)

REPO_ROOT="$(cd "${BATS_TEST_DIRNAME}/.." && pwd)"
CTL="${REPO_ROOT}/config/includes.chroot/usr/local/bin/black-devin-ctl"
SETUP="${REPO_ROOT}/config/includes.chroot/usr/local/bin/black-devin-setup"
WEBAPP="${REPO_ROOT}/config/includes.chroot/usr/local/bin/black-devin-webapp"
AUTOSNAP="${REPO_ROOT}/config/includes.chroot/usr/local/sbin/black-devin-pre-upgrade-snapshot"
PREINST="${REPO_ROOT}/packages/black-devin-base/DEBIAN/preinst"
POSTINST="${REPO_ROOT}/packages/black-devin-base/DEBIAN/postinst"

setup() {
    TMP_HOME="$(mktemp -d /tmp/bd-bats-XXXXXX)"
}

teardown() {
    rm -rf "${TMP_HOME}"
}

@test "black-devin-ctl --help succeeds and lists enterprise commands" {
    run bash "${CTL}" --help
    [ "$status" -eq 0 ]
    [[ "$output" == *"disk-encrypt"* ]]
    [[ "$output" == *"apt-repo"* ]]
    [[ "$output" == *"privacy-audit"* ]]
    [[ "$output" == *"battery-cap"* ]]
}

@test "black-devin-ctl upgrade uses safe non-interactive dpkg conffile flags" {
    run grep -q -- '--force-confdef' "${CTL}"
    [ "$status" -eq 0 ]
    run grep -q -- '--force-confold' "${CTL}"
    [ "$status" -eq 0 ]
}

@test "black-devin-ctl rejects conflicting upgrade flags and invalid arguments" {
    run bash "${CTL}" upgrade --check --full
    [ "$status" -ne 0 ]

    run bash "${CTL}" mode invalid-mode
    [ "$status" -ne 0 ]

    run bash "${CTL}" battery-cap set 99
    [ "$status" -ne 0 ]

    run bash "${CTL}" repair bogus
    [ "$status" -ne 0 ]
}

@test "black-devin-ctl disk-encrypt --help and apt-repo status work unprivileged" {
    run bash "${CTL}" disk-encrypt --help
    [ "$status" -eq 0 ]
    [[ "$output" == *"enroll-tpm2"* ]]
    [[ "$output" == *"recovery-key"* ]]

    run bash "${CTL}" apt-repo status
    [ "$status" -eq 0 ]
}

@test "black-devin-setup list advertises all 26 modules including opt-in vscode-insiders" {
    run bash "${SETUP}" list
    [ "$status" -eq 0 ]
    [[ "$output" == *"vscode-insiders"* ]]
    [[ "$output" == *"local-ai"* ]]
    [[ "$output" == *"nvidia"* ]]
    [[ "$output" == *"gaming"* ]]
    local count
    count="$(printf '%s\n' "$output" | grep -cE '^  [a-z0-9-]+[[:space:]]+\[(available|installed)\]')"
    [ "$count" -eq 26 ]
}

@test "black-devin-webapp escapes percent signs and rejects unsafe URLs" {
    run env HOME="${TMP_HOME}" bash "${WEBAPP}" create "Test App" "https://example.com/search?q=a%20b"
    [ "$status" -eq 0 ]
    local df="${TMP_HOME}/.local/share/applications/bd-webapp-test-app.desktop"
    [ -f "$df" ]
    run grep -F 'https://example.com/search?q=a%%20b' "$df"
    [ "$status" -eq 0 ]

    run env HOME="${TMP_HOME}" bash "${WEBAPP}" list
    [ "$status" -eq 0 ]
    [[ "$output" == *"Test App"* ]]

    run env HOME="${TMP_HOME}" bash "${WEBAPP}" remove "Test App"
    [ "$status" -eq 0 ]
    [ ! -f "$df" ]

    run env HOME="${TMP_HOME}" bash "${WEBAPP}" create "Bad" "ftp://example.com"
    [ "$status" -ne 0 ]

    run env HOME="${TMP_HOME}" bash "${WEBAPP}" create "Bad" "https://example.com/a b"
    [ "$status" -ne 0 ]

    run env HOME="${TMP_HOME}" bash "${WEBAPP}" create "Bad" 'https://example.com/"x'
    [ "$status" -ne 0 ]
}

@test "black-devin-pre-upgrade-snapshot honors BLACK_DEVIN_SKIP_AUTOSNAP=1" {
    run env BLACK_DEVIN_SKIP_AUTOSNAP=1 bash "${AUTOSNAP}"
    [ "$status" -eq 0 ]
}

@test "DEBIAN preinst and postinst are valid POSIX sh and safe no-ops on unknown action" {
    run sh -n "${PREINST}"
    [ "$status" -eq 0 ]
    run sh -n "${POSTINST}"
    [ "$status" -eq 0 ]
    run sh "${PREINST}" bogus
    [ "$status" -eq 0 ]
    run sh "${POSTINST}" bogus
    [ "$status" -eq 0 ]
}

@test "black-devin-ctl display, hardware-check, and auth enable-fingerprint guards work" {
    run bash "${CTL}" display --help
    [ "$status" -eq 0 ]
    [[ "$output" == *"scale <1|1.5|2>"* ]]

    run bash "${CTL}" hardware-check
    [ "$status" -eq 0 ]
    [[ "$output" == *"Bare-Metal Hardware Check"* ]]

    run bash "${CTL}" auth enable-fingerprint
    [ "$status" -ne 0 ]
}

@test "bundled Minisign public key and suspend-resume hook are valid" {
    local pub="${REPO_ROOT}/config/includes.chroot/etc/black-devin/release-signing.pub"
    local resume="${REPO_ROOT}/config/includes.chroot/etc/systemd/system-sleep/99-black-devin-resume"
    [ -f "$pub" ]
    run grep -qE '^RW[A-Za-z0-9+/=]{50,}$' "$pub"
    [ "$status" -eq 0 ]
    run sh -n "$resume"
    [ "$status" -eq 0 ]
}
