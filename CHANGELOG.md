# Changelog

All notable changes to **Black Devin** are documented in this file.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-12-23

First production release of **Black Devin** based on **Debian 13 (`trixie`, Linux 6.12 LTS, `amd64`)**.

### Added
- **Packaging & Release Engineering (M4):**
  - Semantic versioning via `VERSION` (`1.0.0`) and `/etc/black-devin-release` metadata.
  - Versioned `black-devin-base_1.0.0_all.deb` package built by `scripts/build-deb.sh` and installed via `config/packages.chroot/` (with `conffiles` preserving user edits).
  - Automatic package manifest (`*.packages.txt`), **CycloneDX 1.5 JSON SBOM** (`*.sbom.cdx.json`), and optional GPG detached signatures (`GPG_KEY_ID=...`).
  - USB **Persistence** boot entries (`persistence`) in both Legacy BIOS (Syslinux) and UEFI (GRUB).
  - GitHub Actions CI workflow (`.github/workflows/ci.yml`), issue/PR templates, `SECURITY.md`, `CONTRIBUTING.md`, and `CHANGELOG.md`.
- **Control Plane & Cyber Range (M3):**
  - `black-devin-ctl`: unified CLI for `status`, `mode daily|lab|tor`, `mac`, `lab` (Distrobox & air-gapped `--network=none` Podman sandboxes), `net` (on-demand `lab-isolated` `10.99.0.0/24` KVM network), `audit` (AppArmor/auditd/Lynis), and `snapshot` (Timeshift).
  - `black-devin-setup`: on-demand installer for Flathub, VSCodium, VS Code, Rust, Go, Node.js, Docker, mitmproxy, Ghidra, Burp Suite Community, OWASP ZAP, and SecLists.
  - `timeshift`, `flatpak`, bash completions, and Calamares Btrfs `@`/`@home` + `compress=zstd:1` layout.
- **Modular Dev & Cyber Lab Profiles (M2):**
  - `PROFILE=core|dev|cyber|full` modular build system (`config/profiles/dev.list`, `config/profiles/cyber.list`).
  - Rootless Podman/Distrobox, QEMU/KVM/libvirt/virt-manager, debuggers/build tools, modern CLI (`neovim`, `zsh`, `fzf`, `bat`, `eza`, `btop`, `git-delta`).
  - Non-root Wireshark/tshark (`dumpcap cap_net_admin,cap_net_raw=eip`), recon/web/RE/forensics tools, `auditd` baseline rules, and live/Calamares group wiring (`kvm`, `libvirt`, `wireshark`).
  - Dual Firefox ESR profiles (`default-esr` hardened daily + `black-devin-lab` `127.0.0.1:8080` proxy via `firefox-lab`).
- **Desktop UX, Installed GRUB, Resilience & QEMU Testing (M1):**
  - `Arc-Dark` GTK/XFWM4 theme, `Papirus-Dark` icons, `JetBrains Mono 10`, single-bar 32px dark XFCE 4.20 top panel with Whisker Menu, dark slate/cyan terminal, matching LightDM greeter.
  - Branded installed-system GRUB2 theme (`/boot/grub/themes/black-devin/` + `99-black-devin.cfg`).
  - `zram-tools` (`zstd`, 50%), `tlp`, `thermald`, `smartmontools`, `nvme-cli`, `unattended-upgrades`, `needrestart`, and Calamares password policy (`minLength: 8`, `minclass=2`).
  - `test-iso.sh` supporting `bios`, `uefi`, `secureboot`, and automated headless `smoke` tests (screenshots + serial boot verification).
- **Debian 13 (`trixie`) & Core Hardening (Phases 1 & 3):**
  - Upgraded base from Debian 12 (`bookworm`) to Debian 13 (`trixie`) with Linux `6.12` LTS, XFCE `4.20`, PipeWire `1.4`, Calamares `3.3`, `fastfetch`, `7zip`, and targeted x86 firmware + Intel/AMD microcode.
  - Offline-capable, branded Calamares 3.3 installer with bundled 14-`.deb` BIOS/UEFI/Secure Boot/LUKS APT pool.
  - Privacy & kernel hardening: AppArmor + extra profiles, UFW default-deny, `systemd-resolved` DNS-over-TLS (`opportunistic`, Quad9 fallback, no LLMNR/mDNS), NetworkManager MAC randomization, hardened `sysctl`, Firefox ESR policies, `avahi-daemon` & `tor` disabled at boot, live-only passwordless `sudo`.
