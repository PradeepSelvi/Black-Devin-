#!/usr/bin/env bash
# Black Devin Live ISO - QEMU BIOS, UEFI, Secure Boot & Automated Smoke Tester
# Usage:
#   ./test-iso.sh bios       [--iso PATH] [--disk PATH] [--ram MB]
#   ./test-iso.sh uefi       [--iso PATH] [--disk PATH] [--ram MB]
#   ./test-iso.sh secureboot [--iso PATH] [--disk PATH] [--ram MB]
#   ./test-iso.sh smoke            [--iso PATH] [--ram MB]
#   ./test-iso.sh smoke-gui        [--iso PATH] [--ram MB]
#   ./test-iso.sh verify-installer [--iso PATH]
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MODE="${1:-smoke}"
shift || true

ISO="${SCRIPT_DIR}/live-image-amd64.hybrid.iso"
DISK=""
RAM="4096"
CPUS="2"
TEST_DIR="/var/tmp/black-devin-test"

while [[ $# -gt 0 ]]; do
    case "$1" in
        --iso)
            ISO="$2"; shift 2 ;;
        --disk)
            DISK="$2"; shift 2 ;;
        --ram)
            RAM="$2"; shift 2 ;;
        --cpus)
            CPUS="$2"; shift 2 ;;
        -h|--help)
            sed -n '2,8p' "$0"; exit 0 ;;
        *)
            echo "ERROR: Unknown option: $1" >&2
            exit 1 ;;
    esac
done

if [[ ! -f "$ISO" ]]; then
    echo "ERROR: ISO not found: $ISO" >&2
    exit 1
fi

for cmd in qemu-system-x86_64 qemu-img; do
    if ! command -v "$cmd" >/dev/null 2>&1; then
        echo "ERROR: Missing required tool: $cmd" >&2
        exit 1
    fi
done

ACCEL_ARGS=(-cpu qemu64)
if [[ -r /dev/kvm && -w /dev/kvm ]]; then
    ACCEL_ARGS=(-enable-kvm -cpu host)
fi

OVMF_CODE="/usr/share/OVMF/OVMF_CODE_4M.fd"
OVMF_VARS="/usr/share/OVMF/OVMF_VARS_4M.fd"
OVMF_SB_CODE="/usr/share/OVMF/OVMF_CODE_4M.ms.fd"
OVMF_SB_VARS="/usr/share/OVMF/OVMF_VARS_4M.ms.fd"

prepare_disk() {
    if [[ -n "$DISK" && ! -f "$DISK" ]]; then
        echo "==> Creating 20G virtual disk: $DISK"
        qemu-img create -f qcow2 "$DISK" 20G
    fi
}

interactive_boot() {
    local fw="$1"
    mkdir -p "$TEST_DIR"
    prepare_disk

    local args=(
        "${ACCEL_ARGS[@]}"
        -m "$RAM"
        -smp "$CPUS"
        -cdrom "$ISO"
        -boot d
        -vga virtio
        -netdev user,id=net0
        -device virtio-net-pci,netdev=net0
    )

    if [[ -n "$DISK" ]]; then
        args+=(-drive "file=${DISK},if=virtio,format=qcow2")
    fi

    if [[ -n "${DISPLAY:-}" || -n "${WAYLAND_DISPLAY:-}" ]]; then
        args+=(-display gtk)
    else
        echo "==> No GUI display detected; starting VNC server on :1 (127.0.0.1:5901)."
        args+=(-vnc 127.0.0.1:1)
    fi

    case "$fw" in
        bios)
            echo "==> Booting $ISO in Legacy BIOS (SeaBIOS)..."
            ;;
        uefi)
            if [[ ! -f "$OVMF_CODE" || ! -f "$OVMF_VARS" ]]; then
                echo "ERROR: OVMF firmware not found at $OVMF_CODE" >&2
                exit 1
            fi
            cp -f "$OVMF_VARS" "${TEST_DIR}/OVMF_VARS.fd"
            args+=(
                -drive "if=pflash,format=raw,readonly=on,file=${OVMF_CODE}"
                -drive "if=pflash,format=raw,file=${TEST_DIR}/OVMF_VARS.fd"
            )
            echo "==> Booting $ISO in UEFI (OVMF)..."
            ;;
        secureboot)
            if [[ ! -f "$OVMF_SB_CODE" || ! -f "$OVMF_SB_VARS" ]]; then
                echo "ERROR: Secure Boot OVMF firmware not found at $OVMF_SB_CODE" >&2
                exit 1
            fi
            cp -f "$OVMF_SB_VARS" "${TEST_DIR}/OVMF_VARS.ms.fd"
            args+=(
                -machine q35,smm=on
                -global driver=cfi.pflash01,property=secure,value=on
                -drive "if=pflash,format=raw,readonly=on,file=${OVMF_SB_CODE}"
                -drive "if=pflash,format=raw,file=${TEST_DIR}/OVMF_VARS.ms.fd"
            )
            echo "==> Booting $ISO in UEFI Secure Boot (OVMF MS keys)..."
            ;;
    esac

    exec qemu-system-x86_64 "${args[@]}"
}

run_smoke() {
    if ! command -v xorriso >/dev/null 2>&1; then
        echo "ERROR: xorriso is required for smoke test." >&2
        exit 1
    fi
    rm -rf "$TEST_DIR"
    mkdir -p "$TEST_DIR"

    echo "==> [Smoke 1/3] Legacy BIOS bootloader screenshot (SeaBIOS)..."
    qemu-system-x86_64 \
        "${ACCEL_ARGS[@]}" -m 1024 -smp 2 \
        -cdrom "$ISO" -boot d -vga std -display none \
        -monitor "unix:${TEST_DIR}/bios.mon,server,nowait" \
        -daemonize -pidfile "${TEST_DIR}/bios.pid"
    sleep 6
    python3 - "${TEST_DIR}/bios.mon" "${TEST_DIR}/bios-menu.ppm" <<'PYEOF'
import socket, sys, time
sock_path, out_ppm = sys.argv[1], sys.argv[2]
s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
s.connect(sock_path)
time.sleep(0.3)
s.sendall(f"screendump {out_ppm}\n".encode())
time.sleep(1.5)
s.sendall(b"quit\n")
s.close()
PYEOF
    sleep 1
    rm -f "${TEST_DIR}/bios.mon" "${TEST_DIR}/bios.pid"

    echo "==> [Smoke 2/3] UEFI bootloader screenshot (OVMF)..."
    if [[ ! -f "$OVMF_CODE" || ! -f "$OVMF_VARS" ]]; then
        echo "ERROR: OVMF firmware not found at $OVMF_CODE" >&2
        exit 1
    fi
    cp -f "$OVMF_VARS" "${TEST_DIR}/OVMF_VARS.fd"
    qemu-system-x86_64 \
        "${ACCEL_ARGS[@]}" -m 1024 -smp 2 \
        -drive "if=pflash,format=raw,readonly=on,file=${OVMF_CODE}" \
        -drive "if=pflash,format=raw,file=${TEST_DIR}/OVMF_VARS.fd" \
        -cdrom "$ISO" -boot d -vga std -display none \
        -monitor "unix:${TEST_DIR}/uefi.mon,server,nowait" \
        -daemonize -pidfile "${TEST_DIR}/uefi.pid"
    python3 - "${TEST_DIR}/uefi.mon" "${TEST_DIR}/uefi-menu.ppm" <<'PYEOF'
import os, socket, sys, time
sock_path, out_ppm = sys.argv[1], sys.argv[2]
s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
s.connect(sock_path)
captured = False
for t in range(1, 16):
    time.sleep(1.0)
    if t in (4, 6, 8):
        s.sendall(b"sendkey down\n")
    s.sendall(f"screendump {out_ppm}\n".encode())
    time.sleep(0.3)
    if os.path.isfile(out_ppm):
        data = open(out_ppm, "rb").read()
        if len(data) > 100000:
            tail = data[-300000:]
            cols = {tail[i:i+3] for i in range(0, len(tail) - 2, 300)}
            if len(cols) >= 20:
                captured = True
                break
if not captured:
    s.sendall(f"screendump {out_ppm}\n".encode())
    time.sleep(1.0)
s.sendall(b"quit\n")
s.close()
PYEOF
    sleep 1
    rm -f "${TEST_DIR}/uefi.mon" "${TEST_DIR}/uefi.pid"

    echo "==> [Smoke 2b/4] UEFI Secure Boot bootloader screenshot (OVMF MS keys)..."
    if [[ ! -f "$OVMF_SB_CODE" || ! -f "$OVMF_SB_VARS" ]]; then
        echo "ERROR: Secure Boot OVMF firmware not found at $OVMF_SB_CODE" >&2
        exit 1
    fi
    cp -f "$OVMF_SB_VARS" "${TEST_DIR}/OVMF_VARS.ms.fd"
    qemu-system-x86_64 \
        "${ACCEL_ARGS[@]}" -m 1024 -smp 2 \
        -machine q35,smm=on \
        -global driver=cfi.pflash01,property=secure,value=on \
        -drive "if=pflash,format=raw,readonly=on,file=${OVMF_SB_CODE}" \
        -drive "if=pflash,format=raw,file=${TEST_DIR}/OVMF_VARS.ms.fd" \
        -cdrom "$ISO" -boot d -vga std -display none \
        -monitor "unix:${TEST_DIR}/sb.mon,server,nowait" \
        -daemonize -pidfile "${TEST_DIR}/sb.pid"
    python3 - "${TEST_DIR}/sb.mon" "${TEST_DIR}/secureboot-menu.ppm" <<'PYEOF'
import os, socket, sys, time
sock_path, out_ppm = sys.argv[1], sys.argv[2]
s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
s.connect(sock_path)
captured = False
for t in range(1, 21):
    time.sleep(1.0)
    if t in (5, 7, 9):
        s.sendall(b"sendkey down\n")
    s.sendall(f"screendump {out_ppm}\n".encode())
    time.sleep(0.3)
    if os.path.isfile(out_ppm):
        data = open(out_ppm, "rb").read()
        if len(data) > 100000:
            tail = data[-300000:]
            cols = {tail[i:i+3] for i in range(0, len(tail) - 2, 300)}
            if len(cols) >= 20:
                captured = True
                break
if not captured:
    s.sendall(f"screendump {out_ppm}\n".encode())
    time.sleep(1.0)
s.sendall(b"quit\n")
s.close()
PYEOF
    sleep 1
    rm -f "${TEST_DIR}/sb.mon" "${TEST_DIR}/sb.pid"

    echo "==> [Smoke 3/4] Verify GRUB kernel hardening cmdline inside ISO..."
    xorriso -osirrox on -indev "$ISO" \
        -extract /boot/grub/grub.cfg "${TEST_DIR}/iso-grub.cfg" >/dev/null 2>&1 || true

    echo "==> [Smoke 4/4] Headless Live OS boot via serial console..."
    xorriso -osirrox on -indev "$ISO" \
        -extract /live/vmlinuz "${TEST_DIR}/vmlinuz" \
        -extract /live/initrd.img "${TEST_DIR}/initrd.img" >/dev/null 2>&1

    python3 - "$ISO" "${TEST_DIR}/vmlinuz" "${TEST_DIR}/initrd.img" "${TEST_DIR}/boot-serial.log" "$RAM" <<'PYEOF'
import os, subprocess, sys, time

iso, vmlinuz, initrd, log_path, ram = sys.argv[1:6]
accel = ["-enable-kvm", "-cpu", "host"] if os.access("/dev/kvm", os.R_OK | os.W_OK) else ["-cpu", "qemu64"]
cmd = [
    "qemu-system-x86_64",
    *accel,
    "-m", ram,
    "-smp", "2",
    "-cdrom", iso,
    "-kernel", vmlinuz,
    "-initrd", initrd,
    "-append", "boot=live components hostname=black-devin username=user apparmor=1 security=apparmor console=ttyS0,115200 systemd.unit=multi-user.target",
    "-nographic",
    "-no-reboot",
    "-netdev", "user,id=net0",
    "-device", "virtio-net-pci,netdev=net0",
]

deadline = time.time() + 120
buf = bytearray()
with open(log_path, "wb") as lf:
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    try:
        import select
        fd = proc.stdout.fileno()
        while time.time() < deadline:
            if proc.poll() is not None:
                break
            r, _, _ = select.select([fd], [], [], 1.0)
            if r:
                chunk = os.read(fd, 4096)
                if not chunk:
                    break
                lf.write(chunk)
                lf.flush()
                buf.extend(chunk)
                if b"black-devin login:" in buf or b"Kernel panic" in buf:
                    time.sleep(1.0)
                    break
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
PYEOF

    echo "==> Verifying smoke test results..."
    python3 - "$TEST_DIR" <<'PYEOF'
import os, re, sys

td = sys.argv[1]
failed = False

def check_ppm(name):
    p = os.path.join(td, name)
    if not os.path.isfile(p) or os.path.getsize(p) < 1000:
        print(f"  FAIL: {name} missing or too small")
        return False
    data = open(p, "rb").read()
    # Parse P6 header
    idx = 0
    tokens = []
    while len(tokens) < 4:
        while data[idx:idx+1] in (b" ", b"\t", b"\n", b"\r"):
            idx += 1
        if data[idx:idx+1] == b"#":
            idx = data.index(b"\n", idx) + 1
            continue
        end = idx
        while data[end:end+1] not in (b" ", b"\t", b"\n", b"\r"):
            end += 1
        tokens.append(data[idx:end].decode())
        idx = end
    w, h = int(tokens[1]), int(tokens[2])
    pixels = data[idx+1:]
    # Sample unique colors across image
    step = max(3, (len(pixels) // 3 // 2000) * 3)
    colors = {pixels[i:i+3] for i in range(0, len(pixels)-2, step)}
    ok = len(colors) >= 10
    status = "PASS" if ok else "FAIL"
    print(f"  {status}: {name} ({w}x{h}, {len(colors)} sampled colors)")
    return ok

if not check_ppm("bios-menu.ppm"):
    failed = True
if not check_ppm("uefi-menu.ppm"):
    failed = True
if not check_ppm("secureboot-menu.ppm"):
    failed = True

grub_cfg = os.path.join(td, "iso-grub.cfg")
if os.path.isfile(grub_cfg):
    gtxt = open(grub_cfg, "r", encoding="utf-8", errors="replace").read()
    req_flags = ["apparmor=1", "init_on_alloc=1", "slab_nomerge", "pti=on", "vsyscall=none", "randomize_kstack_offset=on"]
    missing = [f for f in req_flags if f not in gtxt]
    if missing:
        print(f"  FAIL: GRUB cmdline missing hardening flags: {missing}")
        failed = True
    else:
        print("  PASS: GRUB cmdline includes all CIS/KSPP hardening flags")
else:
    print("  FAIL: Could not extract /boot/grub/grub.cfg from ISO")
    failed = True

log_path = os.path.join(td, "boot-serial.log")
log = open(log_path, "r", encoding="utf-8", errors="replace").read()
if "Kernel panic" in log:
    print("  FAIL: Kernel panic detected in boot-serial.log")
    failed = True
else:
    print("  PASS: No kernel panic")

if "Linux version 6.12" in log:
    print("  PASS: Booted Linux 6.12 kernel")
else:
    print("  WARN: Linux 6.12 banner not matched in log")

if "black-devin login:" in log:
    print("  PASS: Reached 'black-devin login:' prompt")
else:
    print("  FAIL: Did not reach 'black-devin login:' prompt")
    failed = True

bad_units = [line.strip() for line in log.splitlines() if "[FAILED]" in line]
if bad_units:
    print(f"  WARN: {len(bad_units)} [FAILED] systemd line(s):")
    for u in bad_units:
        print(f"        {u}")
else:
    print("  PASS: Zero [FAILED] systemd units")

if failed:
    raise SystemExit(1)
print("==> ALL SMOKE CHECKS PASSED! Artifacts saved in:", td)
PYEOF
}

run_smoke_gui() {
    if ! command -v xorriso >/dev/null 2>&1; then
        echo "ERROR: xorriso is required for smoke-gui test." >&2
        exit 1
    fi
    rm -rf "$TEST_DIR"
    mkdir -p "$TEST_DIR"

    echo "==> [Smoke-GUI] Extracting kernel & initrd from ISO..."
    xorriso -osirrox on -indev "$ISO" \
        -extract /live/vmlinuz "${TEST_DIR}/vmlinuz" \
        -extract /live/initrd.img "${TEST_DIR}/initrd.img" >/dev/null 2>&1

    echo "==> [Smoke-GUI] Booting Live OS into graphical.target (pre-desktop OOBE kiosk)..."
    qemu-system-x86_64 \
        "${ACCEL_ARGS[@]}" -m "$RAM" -smp "$CPUS" \
        -cdrom "$ISO" \
        -kernel "${TEST_DIR}/vmlinuz" \
        -initrd "${TEST_DIR}/initrd.img" \
        -append "boot=live components hostname=black-devin username=user apparmor=1 security=apparmor init_on_alloc=1 slab_nomerge pti=on vsyscall=none randomize_kstack_offset=on console=ttyS0,115200" \
        -vga virtio -display none \
        -serial "file:${TEST_DIR}/gui-serial.log" \
        -monitor "unix:${TEST_DIR}/gui.mon,server,nowait" \
        -netdev user,id=net0 \
        -device virtio-net-pci,netdev=net0 \
        -daemonize -pidfile "${TEST_DIR}/gui.pid"

    python3 - "${TEST_DIR}/gui.mon" "${TEST_DIR}/oobe-gui.ppm" "${TEST_DIR}/gui-serial.log" <<'PYEOF'
import os, re, socket, sys, time

sock_path, out_ppm, serial_log = sys.argv[1], sys.argv[2], sys.argv[3]
s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
s.connect(sock_path)

captured = False
deadline = time.time() + 110
time.sleep(10)
while time.time() < deadline:
    s.sendall(f"screendump {out_ppm}\n".encode())
    time.sleep(2.5)
    if os.path.isfile(out_ppm) and os.path.getsize(out_ppm) > 500000:
        data = open(out_ppm, "rb").read()
        # Sample evenly across the framebuffer to confirm a rich graphical UI (not blank/black/console)
        idx = 0
        toks = []
        while len(toks) < 4:
            while data[idx:idx+1] in (b" ", b"\t", b"\n", b"\r"):
                idx += 1
            if data[idx:idx+1] == b"#":
                idx = data.index(b"\n", idx) + 1
                continue
            end = idx
            while data[end:end+1] not in (b" ", b"\t", b"\n", b"\r"):
                end += 1
            toks.append(data[idx:end].decode())
            idx = end
        w, h = int(toks[1]), int(toks[2])
        px = data[idx+1:]
        step = max(3, (len(px) // 3 // 4000) * 3)
        cols = {px[i:i+3] for i in range(0, len(px) - 2, step)}
        log_raw = open(serial_log, "r", encoding="utf-8", errors="replace").read() if os.path.isfile(serial_log) else ""
        log_txt = re.sub(r"\x1b\[[0-9;]*m", "", log_raw)
        if w >= 800 and h >= 600 and len(cols) >= 25 and ("Starting lightdm.service" in log_txt or "Started lightdm.service" in log_txt or "Reached target graphical.target" in log_txt):
            # Allow 6s more for GTK4 OOBE window to finish fullscreen layout & paint
            time.sleep(6)
            s.sendall(f"screendump {out_ppm}\n".encode())
            time.sleep(1.0)
            captured = True
            break
s.sendall(b"quit\n")
s.close()
if not captured:
    print("WARN: Did not confirm full graphical.target + rich framebuffer before timeout.")
PYEOF
    sleep 1
    rm -f "${TEST_DIR}/gui.mon" "${TEST_DIR}/gui.pid"

    echo "==> Verifying smoke-gui results..."
    python3 - "$TEST_DIR" <<'PYEOF'
import os, re, sys

td = sys.argv[1]
failed = False
p = os.path.join(td, "oobe-gui.ppm")
if not os.path.isfile(p) or os.path.getsize(p) < 10000:
    print("  FAIL: oobe-gui.ppm missing or too small")
    failed = True
else:
    data = open(p, "rb").read()
    idx = 0
    toks = []
    while len(toks) < 4:
        while data[idx:idx+1] in (b" ", b"\t", b"\n", b"\r"):
            idx += 1
        if data[idx:idx+1] == b"#":
            idx = data.index(b"\n", idx) + 1
            continue
        end = idx
        while data[end:end+1] not in (b" ", b"\t", b"\n", b"\r"):
            end += 1
        toks.append(data[idx:end].decode())
        idx = end
    w, h = int(toks[1]), int(toks[2])
    px = data[idx+1:]
    step = max(3, (len(px) // 3 // 4000) * 3)
    cols = {px[i:i+3] for i in range(0, len(px) - 2, step)}
    ok = w >= 800 and h >= 600 and len(cols) >= 20
    print(f"  {'PASS' if ok else 'FAIL'}: oobe-gui.ppm ({w}x{h}, {len(cols)} sampled colors)")
    if not ok:
        failed = True

log = re.sub(r"\x1b\[[0-9;]*m", "", open(os.path.join(td, "gui-serial.log"), "r", encoding="utf-8", errors="replace").read())
if "Kernel panic" in log:
    print("  FAIL: Kernel panic detected in gui-serial.log")
    failed = True
else:
    print("  PASS: No kernel panic")

if "Starting lightdm.service" in log or "Started lightdm.service" in log or "Reached target graphical.target" in log:
    print("  PASS: LightDM / graphical.target started")
else:
    print("  FAIL: LightDM / graphical.target not observed in gui-serial.log")
    failed = True

bad_units = [line.strip() for line in log.splitlines() if "[FAILED]" in line]
if bad_units:
    print(f"  WARN: {len(bad_units)} [FAILED] systemd line(s):")
    for u in bad_units:
        print(f"        {u}")
else:
    print("  PASS: Zero [FAILED] systemd units")

if failed:
    raise SystemExit(1)
print("==> ALL SMOKE-GUI CHECKS PASSED! Artifacts saved in:", td)
PYEOF
}

run_verify_installer() {
    for cmd in xorriso unsquashfs; do
        if ! command -v "$cmd" >/dev/null 2>&1; then
            echo "ERROR: Missing required tool for verify-installer: $cmd" >&2
            exit 1
        fi
    done
    local tmp_vi
    tmp_vi="$(mktemp -d /tmp/bd-verify-inst-XXXXXX)"
    trap 'rm -rf "${tmp_vi}"' RETURN

    echo "==> [verify-installer] Extracting live/filesystem.squashfs from ${ISO}..."
    xorriso -osirrox on -indev "$ISO" -extract /live/filesystem.squashfs "${tmp_vi}/filesystem.squashfs" >/dev/null 2>&1

    echo "==> [verify-installer] Extracting installer configs, scripts & offline pool metadata..."
    unsquashfs -n -f -d "${tmp_vi}/fs" "${tmp_vi}/filesystem.squashfs" \
        etc/calamares/settings.conf \
        etc/calamares/modules/shellprocess_bootloader_setup.conf \
        etc/calamares/modules/shellprocess_postinstall.conf \
        etc/calamares/modules/welcome.conf \
        etc/calamares/modules/packages.conf \
        usr/local/sbin/black-devin-bootloader-config \
        usr/local/sbin/black-devin-postinstall \
        var/lib/black-devin-calamares-pool/Packages \
        var/lib/dpkg/info/black-devin-base.preinst \
        var/lib/dpkg/info/black-devin-base.postinst >/dev/null

    local fs="${tmp_vi}/fs"
    local failed=0
    check_file() {
        if [[ -f "${fs}/$1" ]]; then
            echo "  PASS: /$1 present"
        else
            echo "  FAIL: /$1 missing"
            failed=1
        fi
    }
    check_grep() {
        if grep -qF "$2" "${fs}/$1" 2>/dev/null; then
            echo "  PASS: /$1 contains '$2'"
        else
            echo "  FAIL: /$1 missing '$2'"
            failed=1
        fi
    }

    for f in \
        etc/calamares/settings.conf \
        etc/calamares/modules/shellprocess_bootloader_setup.conf \
        etc/calamares/modules/shellprocess_postinstall.conf \
        etc/calamares/modules/welcome.conf \
        etc/calamares/modules/packages.conf \
        var/lib/black-devin-calamares-pool/Packages; do
        check_file "$f"
    done

    check_grep usr/local/sbin/black-devin-bootloader-config "black-devin-calamares-temp-policy-rcd"
    check_grep usr/local/sbin/black-devin-postinstall "https://deb.debian.org"
    check_grep usr/local/sbin/black-devin-postinstall "terminate_chroot_procs"
    check_grep usr/local/sbin/black-devin-postinstall "netdev,video,audio,proc"

    for pkg in grub-pc grub-efi-amd64 shim-signed cryptsetup-initramfs; do
        if grep -q "^Package: ${pkg}\$" "${fs}/var/lib/black-devin-calamares-pool/Packages"; then
            echo "  PASS: offline Calamares pool contains ${pkg}"
        else
            echo "  FAIL: offline Calamares pool missing ${pkg}"
            failed=1
        fi
    done

    for m in preinst postinst; do
        if [[ -x "${fs}/var/lib/dpkg/info/black-devin-base.${m}" ]]; then
            echo "  PASS: black-devin-base.${m} installed & executable"
        else
            echo "  FAIL: black-devin-base.${m} missing or not executable"
            failed=1
        fi
    done

    [[ "$failed" -eq 0 ]] || exit 1
    echo "==> ALL VERIFY-INSTALLER CHECKS PASSED!"
}

case "$MODE" in
    bios|uefi|secureboot)
        interactive_boot "$MODE" ;;
    smoke)
        run_smoke ;;
    smoke-gui)
        run_smoke_gui ;;
    verify-installer)
        run_verify_installer ;;
    *)
        echo "ERROR: Unknown mode '$MODE'. Use: bios | uefi | secureboot | smoke | smoke-gui | verify-installer" >&2
        exit 1 ;;
esac
