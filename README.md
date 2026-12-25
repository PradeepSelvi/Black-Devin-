# Black Devin

[![CI](https://github.com/PradeepSelvi/Black-Devin-/actions/workflows/ci.yml/badge.svg)](https://github.com/PradeepSelvi/Black-Devin-/actions/workflows/ci.yml)
[![Debian 13](https://img.shields.io/badge/Debian-13%20(trixie)-A81D33?logo=debian&logoColor=white)](https://www.debian.org/)
[![Linux 6.12 LTS](https://img.shields.io/badge/Kernel-6.12%20LTS-FCC624?logo=linux&logoColor=black)](https://kernel.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-0e7490.svg)](LICENSE)

**Black Devin** is a reproducible, privacy-hardened **Debian 13 (`trixie`)** hybrid BIOS + UEFI Live & Installable OS built for **software development** and **cybersecurity labs** — engineered with Debian `live-build`, zero Snap, offline-capable Calamares 3.3 installation, modular profiles, and a unified CLI control plane.

---

## Architecture Overview

```mermaid
flowchart LR
    A["configure.sh<br/>(PROFILE / DESKTOP / DIST)"] --> B["scripts/build-deb.sh<br/>(black-devin-base.deb)"]
    A --> C["live-build<br/>(Debian 13 trixie)"]
    B --> C
    C --> D["Hybrid BIOS + UEFI ISO<br/>(Syslinux + GRUB + Plymouth)"]
    C --> E["Release Artifacts<br/>(SHA256 + CycloneDX SBOM + Manifest + GPG)"]
    D --> F["test-iso.sh<br/>(QEMU SeaBIOS / OVMF / Secure Boot / Serial)"]
```

---

## Highlights

- **Modern Base OS:** Debian 13 (`trixie`, `amd64`), **Linux 6.12 LTS**, **XFCE 4.20**, **PipeWire 1.4**, **Calamares 3.3**, `fastfetch`, `7zip`, and targeted x86 GPU/Wi-Fi/audio firmware + Intel/AMD CPU microcode.
- **Full Dev, QA Testing, RE & Kali-Class Security Pro Stack (`v1.8.0`):** Pre-bundles VS Code, VS Code Insiders, `.NET 8`, Java 21 & 25, C/C++, Python, Node.js/npm, Rust & Go, **`gh`, `lazygit`, `meld`, `sqlitebrowser`, `flameshot`, `evince`, `mpv`, `openocd`/`picocom`**, **QA & Dev Ergonomics (`afl++`, `pytest-cov`/`xdist`/`hypothesis`, `schemathesis`, `ruff`, `pre-commit`, `bats`, `hyperfine`, `wrk`, `siege`, `iperf3`, `stress-ng`, `just`, `mkcert`, `yq`, `pgcli`)**, **DFIR & Network Auditing (`testssl.sh`, `termshark`, `tcpflow`, `scapy`, `dnsrecon`, `fierce`, `volatility3`, `dc3dd`, `testdisk`, `clamav`, `suricata`, `usbguard`)**, **Android SDK CLI + isolated KVM AVD/Frida lab**, **Ghidra 12.2 (JDK 25)**, JADX, Apktool, GEF, `radare2`, **Offline CyberChef `11.7.0`**, **`mitmproxy`/`mitmweb`**, `semgrep`/`bandit`/`gitleaks`/`trivy`/`locust`/`frida-tools`, plus on-demand `playwright`/`bruno`/`k6`/`k8s`.
- **Furious Glassmorphic UI, Control Center & Kali-Style Menu (`v1.8.0`):** Frosted `slick-greeter` login screen, `Orchis-Dark-Compact` + `Papirus-Dark` + `breeze_cursors`, `Inter 10` + `JetBrains Mono 10`, `picom` compositor, translucent top bar with live `[DAILY]/[LAB]/[TOR]` pill & low-disk alert (`≥90%`), **GTK4 `black-devin-center` Control Center GUI**, **`black-devin-ctl upgrade`** in-place SHA256-verified upgrader, **8 numbered Kali-style Whisker Menu categories (`01`–`08`, incl. `08 - Software Testing & QA`)** with **55** custom tool launchers, floating glass dock, **Rofi Spotlight** (`Super + Space`), Windows-11 snap shortcuts, VM guest display tools, and **Starship** prompt.
- **Pre-Desktop First-Boot OOBE Kiosk (`black-devin-oobe`):** Just like Windows 11 OOBE and Ubuntu OEM (`gnome-initial-setup --mode=new-user`), fresh boots (both Live ISO and installed disk) launch directly into an **isolated fullscreen 9-step setup wizard** under a hidden system account (`bd-oobe`, zero default Debian `user` desktop behind it) covering Live/Install choice, language/keyboard/timezone, live Wi-Fi + MAC/DNS-over-TLS privacy, storage/ZRAM/Timeshift, `daily|lab|tor` firewall mode, **mandatory personal account & hostname creation** (RBAC tier + `pwquality`), theme/dock/shell, and optional dev/cyber toolchains — then removes the default live `user`, permanently locks `bd-oobe`, and transitions straight into your personalized desktop.
- **Enterprise 4-Tier Authentication:** **Tier 1 (`bd-admin`/`sudo`)**, scoped **Tier 2 (`bd-operator`)**, **Tier 3 (`bd-standard`, `pam_wheel` blocks `su`)**, Windows-UAC-style non-cached Polkit prompts, `sudo` `timestamp_timeout=5` + full I/O logging, `pam_faillock` brute-force lockout (5 tries / 15m), `libpam-pwquality` (`minlen=12, minclass=3`), `libpam-tmpdir`, `umask 027`, `YESCRYPT`, and one-command **TOTP** & **FIDO2/YubiKey** MFA enrollment.
- **Offline-Capable Installer (`v1.6.3`):** Branded Calamares 3.3 (**32 GiB minimum disk / 2 GiB RAM guard**, `${ROOT}` expansion, sanitized `TMPDIR=/tmp` against `libpam-tmpdir`, suppressed `needrestart`/`debconf` in chroot, BIOS `grub-pc` preseed, and safe `try_remove` cleanup) with a bundled 14-`.deb` offline APT pool (`/var/lib/black-devin-calamares-pool`) for BIOS, UEFI, Secure Boot (`shim-signed`), and LUKS installs, plus Btrfs `@` / `@home` (`compress=zstd:1`) subvolumes for **Timeshift** snapshots.
- **Privacy & Kernel Hardening (`v1.6.4`):** AppArmor + extra profiles, default-deny UFW, `systemd-resolved` DNS-over-TLS (`opportunistic`, Quad9 fallback, no LLMNR/mDNS), NetworkManager MAC randomization, IPv6 privacy extensions, hardened `sysctl` (incl. `log_martians=1`), `auditd`, `acct`, `sysstat`, `fail2ban`, `chkrootkit`, `aide`, `debsums`, `apt-listchanges`, `apt-show-versions`, authorized-use banners, hardened `login.defs` aging/rounds, sandboxed custom systemd units, `black-devin-ctl doctor` & `grub-password`, auto-proxy **Firefox Cyber Lab**, **Ghidra 12.2 on OpenJDK 25**, Firefox ESR privacy policies, `avahi-daemon` & `tor` disabled at boot, and live-only passwordless `sudo`.
- **Reliability & Process Optimization (`v1.6.0`):** `systemd-timesyncd` automatic NTP clock sync, `earlyoom` desktop freeze protection, ZRAM-tuned VM sysctls (`swappiness=100`, `page-cluster=0`, `sched_autogroup_enabled=1`), NVMe/SSD/HDD udev I/O schedulers, bounded `journald`, fast systemd start/stop timeouts, on-demand KVM socket activation, trimmed boot services, `tlp`, `thermald`, `smartmontools`, `nvme-cli`, `unattended-upgrades`, and `needrestart`.
- **Supply Chain & Packaging:** Versioned `black-devin-base_*.deb` package (with `conffiles`), `/etc/black-devin-release`, package manifest, **CycloneDX 1.5 JSON SBOM**, portable SHA256 checksums, and optional GPG detached signatures.

---

## Build Profiles

| Profile | Included Stack | Use Case |
| --- | --- | --- |
| `core` | Hardened XFCE 4.20 desktop, privacy/DNS/firewall, `zram`, `tlp`, `timeshift`, `flatpak`, offline Calamares | Lean everyday privacy workstation |
| `dev` | `core` + rootless **Podman/Distrobox**, **QEMU/KVM/libvirt/virt-manager**, `cmake`/`ninja`/`gdb`/`valgrind`/`linux-perf`, DB clients, `neovim`/`zsh`/`fzf`/`bat`/`eza`/`btop`/`git-delta`/`httpie`/`direnv` | Software & systems engineering |
| `cyber` | `core` + non-root **Wireshark/tshark**, `masscan`/`socat`/`proxychains4`, `sqlmap`/`gobuster`/`ffuf`/`sslscan`/`whatweb`/`hydra`/`john`/`aircrack-ng`, `gdb-multiarch`/`binwalk`/`checksec`/`pwntools`, `yara`/`sleuthkit`/`exiftool`/`lynis`/`auditd`, `keepassxc`/`age`, **Firefox Cyber Lab** proxy profile | Penetration testing, RE & forensics labs |
| `full` *(default)* | `core` + `dev` + `cyber` (**~2.12 GiB ISO**) | Complete Dev & Cybersecurity Lab OS |

---

## Prerequisites & Build (Linux or Ubuntu WSL2)

Install build dependencies once:

```bash
sudo apt-get update && sudo apt-get install -y \
  live-build debootstrap xorriso squashfs-tools isolinux \
  syslinux-utils grub-efi-amd64-bin grub-pc-bin dosfstools \
  mtools rsync dpkg qemu-system-x86 qemu-utils ovmf
```

Build the ISO:

```bash
sudo ./build.sh                       # Default: Debian 13 (trixie), PROFILE=full, XFCE
sudo ./build.sh --purge               # Full clean rebuild including APT/debootstrap cache
sudo PROFILE=dev ./build.sh           # Dev-only image
sudo PROFILE=cyber ./build.sh         # Cyber Lab-only image
sudo DESKTOP=cli PROFILE=core ./build.sh  # Minimal headless CLI image
sudo GPG_KEY_ID=<KEY> ./build.sh      # Also emit detached GPG signature (.sha256.asc)
```

`build.sh` automatically stages builds on native ext4 (`/var/tmp/black-devin-build`) when invoked from `/mnt/*`, normalizes NTFS permissions, builds `black-devin-base_*.deb` into `config/packages.chroot/`, preserves APT cache between rebuilds (auto-purging if `DEBIAN_DIST` changes), verifies the portable SHA256 checksum, and exports:
- `live-image-amd64.hybrid.iso`
- `live-image-amd64.hybrid.iso.sha256`
- `live-image-amd64.hybrid.iso.packages.txt`
- `live-image-amd64.hybrid.iso.sbom.cdx.json` (CycloneDX 1.5)
- `live-image-amd64.hybrid.iso.sha256.asc` (when `GPG_KEY_ID` is set)

---

## Testing with QEMU (`test-iso.sh`)

```bash
sudo ./test-iso.sh smoke                          # 8-check BIOS + UEFI + Secure Boot + GRUB + serial boot
sudo ./test-iso.sh smoke-gui                      # Headless graphical.target + LightDM/OOBE kiosk check
sudo ./test-iso.sh bios                           # Interactive Legacy BIOS (SeaBIOS)
sudo ./test-iso.sh uefi --disk ./install.qcow2    # Interactive UEFI + 20G virtual disk for Calamares tests
sudo ./test-iso.sh secureboot                     # Verify UEFI Secure Boot (OVMF MS keys + shim-signed)
```

---

## Control Plane (`black-devin-ctl`) & On-Demand Setup (`black-devin-setup`)

```bash
# System & security status dashboard
black-devin-ctl status

# Switch operational firewall/network mode
sudo black-devin-ctl mode daily      # Strict firewall, lab subnets closed, Tor stopped
sudo black-devin-ctl mode lab        # External deny, lab subnets (10.99.0.0/24, 192.168.122.0/24) allowed
sudo black-devin-ctl mode tor        # Start opt-in Tor SOCKS5 proxy (127.0.0.1:9050)

# Disposable Podman / Distrobox lab containers
black-devin-ctl lab create triage --image alpine --isolated   # Air-gapped (--network=none)
black-devin-ctl lab create kali --image kali                  # Distrobox Kali container
black-devin-ctl lab enter triage
black-devin-ctl lab list
black-devin-ctl lab destroy triage [--purge]

# On-demand air-gapped KVM cyber range network (10.99.0.0/24, no internet forward)
sudo black-devin-ctl net start|stop|status

# MAC randomization, security audit & Timeshift snapshots
sudo black-devin-ctl mac refresh wlan0
sudo black-devin-ctl audit
sudo black-devin-ctl snapshot create "pre-upgrade"

# 4-Tier Auth, RBAC users & MFA (TOTP / FIDO2 hardware key)
black-devin-ctl auth status
sudo black-devin-ctl auth unlock alice
sudo black-devin-ctl auth enable-totp alice
sudo black-devin-ctl auth enable-fido2 alice
black-devin-ctl user list
sudo black-devin-ctl user create alice --tier operator

# Dual Firefox ESR profiles
firefox-esr   # Hardened daily browsing (default-esr)
firefox-lab   # Isolated AppSec proxy profile (127.0.0.1:8080)

# Launch / reset the First-Boot OOBE setup wizard anytime
black-devin-ctl oobe
black-devin-ctl oobe --reset

# Unified defensive dev/SAST/SCA & air-gapped lab CLI (adlab) + isolated Android AVD/Frida lab
adlab status
adlab init-net && adlab demo-up
adlab test ./my-project
adlab capture 30
adlab android status|init|start|frida-setup

# Install heavy optional toolchains on demand
black-devin-setup list
sudo black-devin-setup flathub vscodium vscode rust go node docker mitmproxy ghidra burp zaproxy seclists
```

---

## USB Persistence Setup

Both BIOS and UEFI boot menus include **`Boot Black Devin (amd64 persistent USB)`** (`persistence` kernel parameter). To enable persistence on a USB drive written with the ISO:

1. Create an `ext4` partition on the remaining free USB space with label `persistence`.
2. Mount it and write `/ union` to `persistence.conf`:
   ```bash
   sudo mkfs.ext4 -L persistence /dev/sdX3
   sudo mount /dev/sdX3 /mnt
   echo "/ union" | sudo tee /mnt/persistence.conf
   sudo umount /mnt
   ```
3. Boot the USB and select **persistent USB**.

---

## Verifying Artifacts

```bash
sha256sum -c live-image-amd64.hybrid.iso.sha256
# Optional, if signed with GPG_KEY_ID:
gpg --verify live-image-amd64.hybrid.iso.sha256.asc live-image-amd64.hybrid.iso.sha256
```

---

## Repository Structure

```text
.
├── .github/                  # CI workflow, issue forms & PR template
├── config/
│   ├── bootloaders/          # Branded GRUB (UEFI) & Syslinux (BIOS) menus + splashes
│   ├── hooks/normal/         # Chroot customization & offline Calamares pool hook
│   ├── includes.chroot/      # Rootfs overlays (XFCE, Plymouth, Calamares, CLIs, hardening)
│   ├── package-lists/        # Core package list (custom.list.chroot)
│   ├── preseed/              # Non-root Wireshark debconf preseed
│   └── profiles/             # Modular dev.list & cyber.list
├── packages/black-devin-base/# Debian package control & conffiles metadata
├── scripts/build-deb.sh      # Builds versioned black-devin-base_*.deb
├── build.sh                  # Reproducible build wrapper + SBOM/manifest/GPG export
├── configure.sh              # live-build configuration + PROFILE/DESKTOP/DIST toggles
├── test-iso.sh               # QEMU BIOS / UEFI / Secure Boot / headless smoke tester
├── VERSION                   # Semantic release version (1.6.0)
├── CHANGELOG.md              # Release notes
├── CONTRIBUTING.md           # Contributor & validation guide
├── SECURITY.md               # Security architecture & disclosure policy
└── LICENSE                   # MIT License
```

## License

Licensed under the [MIT License](LICENSE) — Copyright (c) 2026 PradeepKumar.
