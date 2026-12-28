# Black Devin

[![CI](https://github.com/PradeepSelvi/Black-Devin-/actions/workflows/ci.yml/badge.svg)](https://github.com/PradeepSelvi/Black-Devin-/actions/workflows/ci.yml)
[![Release](https://img.shields.io/badge/Release-v2.2.1-0ea5e9?logo=github)](https://github.com/PradeepSelvi/Black-Devin-/releases/tag/v2.2.1)
[![Debian 13](https://img.shields.io/badge/Debian-13%20(trixie)-A81D33?logo=debian&logoColor=white)](https://www.debian.org/)
[![Linux 6.12 LTS](https://img.shields.io/badge/Kernel-6.12%20LTS-FCC624?logo=linux&logoColor=black)](https://kernel.org/)
[![SBOM](https://img.shields.io/badge/SBOM-CycloneDX%201.5%20%E2%80%A2%203%2C273%20pkgs-16a34a)](SECURITY.md#verifying-build-artifacts)
[![License: MIT](https://img.shields.io/badge/License-MIT-0e7490.svg)](LICENSE)

**Black Devin** is a reproducible, privacy-hardened, user-sovereign **Debian 13 (`trixie`, `amd64`)** hybrid BIOS + UEFI Live & Installable OS built for **software engineering**, **QA testing**, **reverse engineering**, **OSINT/DFIR**, and **daily-driver productivity** — engineered with Debian `live-build`, zero Snap, zero telemetry defaults, zero `exim4` MTA, zero `geoclue-2.0`, offline-capable Calamares 3.3 installation, and a unified control plane.

**[Architecture](docs/ARCHITECTURE.md)** • **[CLI Reference](docs/CLI_REFERENCE.md)** • **[Hardware Guide](docs/HARDWARE_COMPATIBILITY.md)** • **[Security Policy](SECURITY.md)** • **[Contributing](CONTRIBUTING.md)** • **[Changelog](CHANGELOG.md)**

---

## Visual Showcase

| UEFI Boot Menu | First-Boot OOBE Kiosk (`v2.2.0`) | Centered Login Backdrop |
| :---: | :---: | :---: |
| ![Black Devin UEFI Boot Menu](docs/screenshots/uefi-boot.png) | ![Black Devin First-Boot OOBE Wizard](docs/screenshots/oobe-wizard.png) | ![Black Devin Login Backdrop](docs/screenshots/login-screen.png) |

---

## Architecture Overview

```mermaid
flowchart LR
    T["config/toolchains.lock<br/>(13 SHA256-locked upstreams)"] --> B["build.sh<br/>(ext4 staging + cache/)"]
    A["configure.sh<br/>(PROFILE / DESKTOP / DIST)"] --> B
    D["scripts/build-deb.sh<br/>(black-devin-base_*.deb)"] --> B
    B --> L["live-build<br/>(Debian 13 trixie)"]
    L --> I["Hybrid BIOS + UEFI ISO<br/>(Syslinux + GRUB + Plymouth)"]
    L --> S["Supply Chain Artifacts<br/>(SHA256 + Minisign + CycloneDX 1.5 SBOM)"]
    I --> Q["test-iso.sh<br/>(QEMU smoke + smoke-gui)"]
```

---

## Key Capabilities (`v2.2.1`)

- **Complete Dev, QA Testing, RE, Office & DFIR Workstation (~`5.8 GiB` ISO, `3,280` SBOM components):**
  - **Languages & IDEs:** VS Code (`code-insiders` opt-in via `black-devin-setup vscode-insiders`), `.NET 8`, Java 21 & 25, C/C++ (`gcc`, `clang`, `clangd`, `cmake`, `ninja`, `lldb`, `valgrind`), Python 3, **`uv 0.14.0` + `uvx`**, **`mise v2026.12.19`**, Node.js/npm, Rust (`/opt/rust`), Go `1.27.5`, `neovim`, `gh`, `lazygit`, `meld`, `sqlitebrowser`, `pgcli`, `mycli`, `mariadb-client`, `postgresql-client`, `redis-tools`, `buildah`, `openocd`/`picocom`, `adb`/`fastboot`.
  - **QA Testing & Static Analysis:** `afl++`, `bats`, `pytest-cov`/`xdist`/`hypothesis`, `schemathesis`, `locust`, `hyperfine`, `wrk`, `siege`, `iperf3`, `stress-ng`, `pre-commit`, `just`, `mkcert`, `yq`, `ruff`, `cppcheck`, `clang-tidy`, `clang-format`, `shfmt`, `mypy`, `flake8`, `lcov`, `gcovr`, `zzuf`, `ab`, `zoxide`, `ncdu`.
  - **Reverse Engineering, OSINT & Deep DFIR:** **Ghidra 12.2 (JDK 25)**, JADX, Apktool, `radare2`, `gdb-multiarch` + GEF, `frida-tools`, `binwalk`, `checksec`, `yara`, **Offline CyberChef `11.7.0`**, **`mitmproxy`/`mitmweb`**, `gitleaks`, `trivy`, `semgrep`, `bandit`, `testssl.sh`, `termshark`, `tcpflow`, `scapy`, `sherlock`, `sublist3r`, `recon-ng`, `dnsrecon`, `fierce`, `mediainfo`, `ewf-tools`, `afflib-tools`, `guymager`, `scalpel`, `hashdeep`, `ssdeep`, `reglookup`, `libhivex-bin`, `chntpw`, `pff-tools`, `pst-utils`, `dislocker`, `readpe`, `vbindiff`, `wxhexeditor`, `extundelete`, `ext4magic`, `volatility3`, `dc3dd`, `gddrescue`, `testdisk`, `wafw00f`, `smbclient`, `ldap-utils`, `hping3`, `netdiscover`, `clamav`, `suricata`, `usbguard`, `chkrootkit`, `rkhunter`.
  - **Office & Reporting:** LibreOffice (`writer`, `calc`, `impress`, `gtk3`), `pdfarranger`, `qpdf`, `poppler-utils`, `xournalpp`, `cherrytree`, `pandoc`, `tesseract-ocr`, `ocrmypdf`, `graphviz`.
  - **Multi-Arch Emulation & Labs:** `qemu-kvm`, `libvirt`, `virt-manager`, `qemu-system-arm`, `qemu-system-mips`, `qemu-system-misc`, `swtpm`/`swtpm-tools` (Windows 11 / vTPM 2.0), `podman`, `distrobox`, and isolated **Android AVD + Frida (`adlab-avd`)**.
- **Furious Glassmorphic Desktop & Control Center:**
  - Centered `1920x1080` `slick-greeter` login screen, `Orchis-Dark-Compact` + `Papirus-Dark` + `breeze_cursors`, `Inter` + `JetBrains Mono`, `picom`, floating dock, **Rofi Spotlight** (`Super + Space`), Windows-11 snap shortcuts, Starship prompt, and **VMware/SPICE/QEMU guest tools**.
  - Dark-glass GTK4/Libadwaita **`black-devin-center` Control Center GUI** (`Overview`, `Security`, `Dev & Labs`, `Auth & RBAC`, `Modules`).
  - **10 Kali-style Whisker Menu categories (`01`–`10`)** with **75** custom `bd-*.desktop` launchers (incl. **Ollama Local AI**) + Thunar right-click **`mat2` Metadata Sanitizer** and **ExifTool** actions.
- **Daily-Driver Essentials & Safety Net:** `gnome-software` + Flatpak GUI App Store (autostart disabled for lean RAM), **automatic pre-upgrade Timeshift snapshots** (`black-devin-pre-upgrade-snapshot`), isolated **Web-App Builder (`black-devin-webapp`)**, `blueman` (privacy default `AutoEnable=false`), `libspa-0.2-bluetooth` PipeWire audio, `ffmpeg` & GStreamer codecs, opt-in `cups`/`system-config-printer`, `arandr`, `redshift-gtk` (no geolocation daemon), `flameshot`, `evince`, `ristretto`, `mpv`, `xarchiver`, `xclip`, `rfkill`, `libnotify-bin`, laptop **battery charge cap (`battery-cap`)**, **Quick Repair**, and encrypted `/home` backups (`borgbackup`, `vorta`, `restic`).
- **Pre-Desktop First-Boot OOBE & Declarative Provisioning:**
  - Isolated fullscreen 9-step setup wizard (`bd-oobe`) creates your personal owner account, removes default live `user` & passwordless `sudo`, locks `bd-oobe`, and transitions straight to your personalized desktop.
  - **26 synced `black-devin-setup` modules** (incl. opt-in **`vscode-insiders`**, **`local-ai` Ollama**, **`nvidia`** w/ Secure Boot MOK helper, and **`gaming` Steam/Proton**) + **5 role presets** (`minimal`, `developer`, `cyber-pro`, `full-workstation`, `custom`) persisted in `/var/lib/black-devin/software-profile.json`.
  - Background root provisioner (`black-devin-provision.service`) installs selected apps with **zero password prompts**; anything skipped/offline/failed catches up automatically on **`sudo black-devin-ctl upgrade --full`**.
- **P0–P2 Privacy, Security & User Sovereignty:**
  - **Zero telemetry defaults:** `DO_NOT_TRACK=1`, `DOTNET_CLI_TELEMETRY_OPTOUT=1`, `GOTELEMETRY=off`, `GOTOOLCHAIN=local`, `SEMGREP_SEND_METRICS=off`, `TRIVY_DISABLE_TELEMETRY=true`, `NEXT_TELEMETRY_DISABLED=1`, plus user-editable VS Code / Insiders telemetry-off `settings.json`.
  - **Network & browser privacy:** MAC randomization, DHCP hostname leak blocked, NM connectivity pings disabled, DNS-over-TLS (`systemd-resolved`), hardened Firefox ESR (`SearchSuggest`/WebRTC/Total Cookie Protection/uBlock Origin), `avahi`/`tor`/`opensnitch`/`usbguard`/`clamav`/`suricata` off by default.
  - **Kernel, DMA, mount & MTA hardening:** `init_on_alloc=1 init_on_free=1 intel_iommu=on amd_iommu=on iommu=pt slab_nomerge pti=on vsyscall=none randomize_kstack_offset=on`, `thunderbolt` & FireWire blacklists, `/dev/shm` `noexec,nosuid,nodev`, `/proc` `hidepid=invisible,gid=proc` (`polkitd`/`logind`/`lightdm`/`bd-oobe` drop-ins), **zero `exim4` MTA**, **zero `geoclue-2.0`**, AIDE baseline (installed OS), and `sudo-io` logrotate retention.
  - **Sovereignty controls:** `mode airgap`, `vpn-killswitch`, safe `usbguard-init`, `hardware-privacy` (cam/mic), `privacy-audit`, **`black-devin-panic` (`Super + Shift + L`)**, 4-tier RBAC + TOTP/FIDO2 MFA, and **Minisign cryptographic release signing**.

---

## Build Profiles

| Profile | Included Stack | Use Case |
| --- | --- | --- |
| `core` | Hardened XFCE 4.20 desktop, privacy/DNS/firewall, backups, daily-driver apps, offline Calamares | Lean privacy workstation |
| `dev` | `core` + Podman/Distrobox, QEMU/KVM/libvirt, compilers, build/profiling tools, DB clients, modern CLI | Software & systems engineering |
| `cyber` | `core` + Wireshark/tshark, recon/web/credential auditing, RE/binary analysis, forensics, `lynis`/`auditd`, `firefox-lab` | Authorized security & DFIR labs |
| `full` *(default)* | `core` + `dev` + `cyber` + Office + OSINT/DFIR + QA Testing + Multi-Arch QEMU (**~`5.8 GiB` ISO**) | Complete all-in-one workstation |
| `DESKTOP=cli` | Headless minimal CLI build (with chosen `PROFILE`) | Servers, CI runners & sandboxes |

---

## Quick Start

### In-Place Upgrade (Existing Installed VMs)

Upgrade from `v1.8+` without reinstalling or losing `/home` files:

```bash
sudo black-devin-ctl upgrade --full          # Base .deb + core APT/venv packs + pending profile modules + Flatpak
black-devin-ctl privacy-audit                # Verify P0-P2 privacy, telemetry, mounts & signing key
```

### Build the ISO (Linux or Ubuntu WSL2)

```bash
sudo apt-get update && sudo apt-get install -y \
  live-build debootstrap xorriso squashfs-tools isolinux \
  syslinux-utils grub-efi-amd64-bin grub-pc-bin dosfstools \
  mtools rsync dpkg qemu-system-x86 qemu-utils ovmf shellcheck

sudo ./build.sh                       # Default: Debian 13 (trixie), PROFILE=full, XFCE
sudo ./build.sh --purge               # Full clean rebuild including APT/debootstrap cache
sudo PROFILE=dev ./build.sh           # Dev-only ISO
sudo DESKTOP=cli PROFILE=core ./build.sh
```

`build.sh` automatically stages builds on native ext4 (`/var/tmp/black-devin-build`) when run from `/mnt/*`, caches & SHA256-verifies all 14 upstream toolchain archives in `cache/black-devin-toolchains/`, builds `black-devin-base_*.deb`, and exports the ISO, `.sha256`, `.packages.txt`, and CycloneDX 1.5 `.sbom.cdx.json`.

### Automated QEMU Verification (`test-iso.sh`)

```bash
sudo ./test-iso.sh smoke                          # 8 checks: BIOS, UEFI, Secure Boot, GRUB cmdline, serial boot, 0 failed units
sudo ./test-iso.sh smoke-gui                      # 4 checks: graphical.target, LightDM/OOBE kiosk, 0 failed units
sudo ./test-iso.sh uefi --disk ./install.qcow2    # Interactive UEFI + virtual disk for Calamares tests
sudo ./test-iso.sh secureboot                     # Interactive UEFI Secure Boot (OVMF MS keys)
```

---

## Control Plane Quickstart

See **[docs/CLI_REFERENCE.md](docs/CLI_REFERENCE.md)** for the full command handbook.

```bash
black-devin-ctl status                                   # System & security dashboard
black-devin-ctl doctor                                   # Disk, failed units, nftables & toolchains
black-devin-ctl privacy-audit                            # Telemetry, leaks, mounts, ports & signing audit
sudo black-devin-ctl mode <daily|lab|tor|airgap>         # Firewall / anonymity / zero-outbound switch
sudo black-devin-ctl vpn-killswitch enable wg0           # Outbound kill-switch bound to VPN interface
sudo black-devin-ctl usbguard-init                       # Safe USB allowlist from connected devices
sudo black-devin-ctl profile set-preset full-workstation # Set declarative software preset
sudo black-devin-ctl profile apply                       # Install pending optional modules
black-devin-ctl panic                                    # Drop sudo, scrub clipboard, unmount vaults & lock
```

---

## Verifying Releases & Artifacts

```bash
# Verify ISO checksum
sha256sum -c live-image-amd64.hybrid.iso.sha256

# Optional Minisign cryptographic verification on black-devin-base releases
minisign -V -p /etc/black-devin/release-signing.pub -m SHA256SUMS -x SHA256SUMS.minisig
# Or enforce strictly during upgrade:
sudo black-devin-ctl upgrade --full --require-sig
```

---

## Repository Structure

```text
.
├── .github/                  # CI, Release + Minisign signing, Dependabot, CODEOWNERS, templates
├── docs/
│   ├── ARCHITECTURE.md       # 3-plane isolation, OOBE lifecycle, supply chain & hook order
│   └── CLI_REFERENCE.md      # Full operator handbook & keyboard shortcuts
├── config/
│   ├── bootloaders/          # Branded GRUB (UEFI) & Syslinux (BIOS) menus + splashes
│   ├── hooks/normal/         # Chroot hooks (0100..0330)
│   ├── includes.chroot/      # Rootfs overlays (XFCE, Plymouth, Calamares, CLIs, hardening)
│   ├── package-lists/        # 9 modular Debian 13 package lists
│   ├── preseed/              # Non-interactive debconf preseeds
│   ├── profiles/             # Modular dev.list & cyber.list
│   └── toolchains.lock       # 13 SHA256-pinned upstream toolchain archives
├── packages/black-devin-base/# Debian package metadata & conffiles
├── scripts/build-deb.sh      # Builds versioned black-devin-base_*.deb
├── build.sh                  # Reproducible build wrapper + cache + SBOM/manifest export
├── configure.sh              # live-build config & PROFILE/DESKTOP/DIST toggles
├── test-iso.sh               # QEMU BIOS / UEFI / Secure Boot / smoke & smoke-gui tester
├── VERSION                   # Semantic release version (2.2.1)
├── CHANGELOG.md              # Release history
├── CODE_OF_CONDUCT.md        # Contributor Covenant v2.1
├── CONTRIBUTING.md           # Standards & local CI validation guide
├── SECURITY.md               # Security architecture & private disclosure policy
└── LICENSE                   # MIT License
```

## License

Licensed under the [MIT License](LICENSE) — Copyright (c) 2026 PradeepKumar.
