#!/usr/bin/env bash
# Black Devin Live ISO - QEMU BIOS, UEFI, Secure Boot & Automated Smoke Tester
# Usage:
#   ./test-iso.sh bios       [--iso PATH] [--disk PATH] [--ram MB]
#   ./test-iso.sh uefi       [--iso PATH] [--disk PATH] [--ram MB]
#   ./test-iso.sh secureboot [--iso PATH] [--disk PATH] [--ram MB]
#   ./test-iso.sh smoke      [--iso PATH] [--ram MB]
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

    echo "==> [Smoke 3/3] Headless Live OS boot via serial console..."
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
import os, sys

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

case "$MODE" in
    bios|uefi|secureboot)
        interactive_boot "$MODE" ;;
    smoke)
        run_smoke ;;
    *)
        echo "ERROR: Unknown mode '$MODE'. Use: bios | uefi | secureboot | smoke" >&2
        exit 1 ;;
esac
