# Black Devin Bare-Metal & Hardware Compatibility Guide

Use this checklist and built-in diagnostic command when installing **Black Devin `v2.2.1+`** on physical laptops, desktops, or workstations.

```bash
black-devin-ctl hardware-check
```

---

## 1. Wi-Fi, Bluetooth & Suspend/Resume

- **Resume hook:** `/etc/systemd/system-sleep/99-black-devin-resume` automatically restores NetworkManager networking and flushes DNS-over-TLS caches after suspend/hibernate — while respecting `airgap` mode and keeping Bluetooth silent (`AutoEnable=false`).
- **Quick recovery:**
  ```bash
  sudo black-devin-ctl repair network
  black-devin-ctl repair audio
  ```
- **Check sleep mode (S3 deep vs s2idle):**
  ```bash
  cat /sys/power/mem_sleep
  ```

---

## 2. Multi-Monitor & HiDPI Scaling

- **GUI Monitor Layout:** Press `Super + P` or launch `arandr`.
- **HiDPI Scaling CLI:**
  ```bash
  black-devin-ctl display status
  black-devin-ctl display scale 1.5   # 1, 1.5, or 2 (log out/in for Qt/Electron apps)
  ```
- Persists XFCE `xsettings` (`/Gdk/WindowScalingFactor`, `/Xft/DPI`) and `~/.config/environment.d/60-black-devin-hidpi.conf`.

---

## 3. Fingerprint (`fprintd`) & FIDO2 Hardware Key PAM

`fprintd` and `libpam-fprintd` are pre-installed and D-Bus activated on demand (**zero idle RAM** when unused).

- **Enroll Fingerprint:**
  ```bash
  sudo black-devin-ctl auth enable-fingerprint "$USER"
  ```
- **Enroll FIDO2 / YubiKey:**
  ```bash
  sudo black-devin-ctl auth enable-fido2 "$USER"
  ```
- **Enroll TOTP 2FA:**
  ```bash
  sudo black-devin-ctl auth enable-totp "$USER"
  ```
- Always keep your strong login password as a recovery factor.

---

## 4. Battery Health & Charge Cap (Supported Laptops)

```bash
black-devin-ctl battery-cap status
sudo black-devin-ctl battery-cap set 80    # 60, 80, or 100
```

Works via TLP on ThinkPad, Framework, Dell, ASUS, and other laptops exposing charge-threshold sysfs endpoints.

---

## 5. Encrypted USB Persistence (Live ISO)

1. Flash `live-image-amd64.hybrid.iso` to a USB drive.
2. Create an ext4 (or LUKS2-encrypted ext4) partition labeled **`persistence`**.
3. Mount it and write `/union` to `persistence.conf`:
   ```bash
   echo "/ union" | sudo tee /mnt/persistence/persistence.conf
   ```
4. Boot the Live USB using the **Persistent** boot menu entry. Verify with `black-devin-ctl hardware-check`.

---

## 6. Bare-Metal Validation Checklist

- [ ] `black-devin-ctl hardware-check` shows expected CPU virtualization (`/dev/kvm`), GPU (`/dev/dri`), TPM 2.0 (`/dev/tpmrm0`), and Secure Boot state
- [ ] Wi-Fi connects cleanly with MAC randomization (`black-devin-ctl mac status`) and reconnects after suspend/resume
- [ ] Bluetooth audio pairs on demand via `blueman` / PipeWire (`AutoEnable=false` on boot)
- [ ] External monitor layout & HiDPI scaling applied (`black-devin-ctl display status`)
- [ ] Battery charge threshold applied (laptops)
- [ ] Fingerprint and/or FIDO2 key tested on `sudo` and lock screen
- [ ] Release signing key verified (`black-devin-ctl signing-key status` & `sudo black-devin-ctl upgrade --full --require-sig`)
