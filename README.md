# Black Devin — Custom Debian 13 (trixie) Live ISO

Reproducible hybrid BIOS + UEFI bootable Live ISO project built with Debian `live-build` (no Cubic, no Snap).

- **Base OS:** Debian 13 (`trixie`, `amd64`, Linux 6.12 LTS)
- **Branding:** Black Devin by PradeepKumar (GRUB, Syslinux, Plymouth, LightDM, XFCE 4.20, Calamares 3.3, `fastfetch`)
- **Default Hostname:** `black-devin` (override with `OS_HOSTNAME=...`)
- **Desktop:** Curated XFCE 4.20 + LightDM + offline-capable Calamares 3.3 installer (toggle to CLI-only with `DESKTOP=cli`)
- **Archives:** `main`, `contrib`, `non-free-firmware`

## Prerequisites (inside Ubuntu WSL)

Install `live-build` and supporting tools once:

```bash
sudo apt-get update && sudo apt-get install -y \
  live-build debootstrap xorriso squashfs-tools isolinux \
  syslinux-utils grub-efi-amd64-bin grub-pc-bin dosfstools mtools rsync
```

## Build the ISO

From the project directory in Ubuntu WSL:

```bash
cd "/mnt/c/Users/prade/Music/Custom ISO"
sudo ./build.sh
```

`build.sh` automatically:
1. Stages the build on native Linux ext4 (`/var/tmp/black-devin-build`) when run from `/mnt/*`, normalizing NTFS file permissions via `rsync --chmod`.
2. Runs `lb clean` (preserving `cache/` for faster rebuilds; automatically purges when `DEBIAN_DIST` changes, or pass `--purge` to wipe manually) and `configure.sh`.
3. Runs `lb build 2>&1 | tee build.log`.
4. Verifies the `.iso` exists, generates a portable basename-only `.sha256`, and validates it after copying back.
5. Copies the `.iso` and `.sha256` to this directory and `/mnt/c/Users/prade/Downloads/`.

### Build Variants

```bash
# Full clean rebuild including APT/debootstrap cache
sudo ./build.sh --purge

# Minimal CLI-only image (no XFCE/LightDM/Calamares)
sudo DESKTOP=cli ./build.sh

# Modular build profiles (default: PROFILE=full)
sudo PROFILE=core  ./build.sh   # Lightweight hardened desktop
sudo PROFILE=dev   ./build.sh   # + Podman/Distrobox, QEMU/KVM, compilers, debuggers, modern CLI
sudo PROFILE=cyber ./build.sh   # + Wireshark, recon/web/RE/forensics, auditd, Firefox Lab proxy
sudo PROFILE=full  ./build.sh   # Dev + Cyber Lab combined

# Custom hostname or Windows username
sudo OS_HOSTNAME=my-host WIN_USER=prade ./build.sh
```

## Modular Profiles (Dev & Cyber Lab)

- **`dev` profile** ([config/profiles/dev.list](config/profiles/dev.list)): Rootless containers (`podman`, `podman-compose`, `skopeo`, `distrobox`), virtualization (`qemu-system-x86`, `libvirt-daemon-system`, `virt-manager`, `ovmf`), build/debug tools (`cmake`, `ninja-build`, `gdb`, `valgrind`, `ltrace`, `linux-perf`, `pipx`, `shellcheck`, DB clients), and modern CLI (`neovim`, `zsh`, `fzf`, `bat`, `eza`, `btop`, `git-delta`, `httpie`, `direnv`).
- **`cyber` profile** ([config/profiles/cyber.list](config/profiles/cyber.list)): Non-root packet capture (`wireshark`, `tshark`), recon/pivoting (`masscan`, `socat`, `proxychains4`, `arp-scan`, `ngrep`), web/AppSec (`sqlmap`, `gobuster`, `ffuf`, `sslscan`, `whatweb`, `hydra`, `john`, `aircrack-ng`), reverse engineering (`gdb-multiarch`, `binwalk`, `elfutils`, `patchelf`, `nasm`, `checksec`, `python3-pwntools`), forensics/auditing (`yara`, `sleuthkit`, `foremost`, `exiftool`, `lynis`, `auditd`), and secrets (`keepassxc`, `age`).
- **Dual Firefox ESR Profiles:** Default profile stays hardened for daily browsing; launch `firefox-lab` (or **Firefox Cyber Lab (Proxy :8080)** in the app menu) for an isolated `black-devin-lab` profile pre-wired to `127.0.0.1:8080`.

## Control Plane & On-Demand Setup

- **`black-devin-ctl`** — unified CLI for security posture, networking, labs, auditing, and snapshots:
  ```bash
  black-devin-ctl status                       # Security, DNS, auditd, zram, KVM, MAC summary
  sudo black-devin-ctl mode daily|lab|tor      # Switch strict daily / lab subnet / opt-in Tor mode
  sudo black-devin-ctl mac refresh wlan0       # Randomize MAC address on demand
  black-devin-ctl lab create triage --image alpine --isolated  # Air-gapped (--network=none) Podman lab
  black-devin-ctl lab create kali --image kali # Distrobox lab container
  black-devin-ctl lab enter triage             # Enter lab container
  sudo black-devin-ctl net start|stop|status   # Manage air-gapped KVM lab-isolated (10.99.0.0/24)
  sudo black-devin-ctl audit                   # AppArmor, auditd events, Lynis quick audit
  sudo black-devin-ctl snapshot create "pre-update"  # Timeshift snapshot (Btrfs @ / @home via Calamares)
  ```
- **`black-devin-setup`** — keep the ISO lean and install heavy toolchains on demand:
  ```bash
  black-devin-setup list
  sudo black-devin-setup flathub vscodium rust go node docker mitmproxy ghidra burp zaproxy seclists
  ```

## Test the ISO (QEMU)

```bash
# Automated headless smoke test (BIOS menu + UEFI menu + serial Live OS boot)
sudo ./test-iso.sh smoke

# Interactive boot tests (with optional 20G virtual disk for Calamares install tests)
sudo ./test-iso.sh bios
sudo ./test-iso.sh uefi --disk ./test-install.qcow2
sudo ./test-iso.sh secureboot
```

## Installer (Offline-Capable Calamares)

- Branded **Black Devin** Calamares installer launched via `/usr/local/bin/install-black-devin` (handles live-build's stale `/etc/fstab` safely, HiDPI scaling, and X11 access).
- Bundles a local offline APT pool (`/var/lib/black-devin-calamares-pool`) containing `grub-pc`, `grub-efi-amd64`, `grub-efi-amd64-signed`, `shim-signed`, `efibootmgr`, `os-prober`, `cryptsetup-initramfs`, and `keyutils` so BIOS, UEFI, Secure Boot, and LUKS installs work completely offline.
- Post-install cleanup writes clean `main contrib non-free-firmware` APT sources, removes the temporary offline pool, removes the live installer shortcut, and ensures no live `NOPASSWD` sudoers drop-in leaks to the installed system.

## Privacy, Security & Kernel Defaults

- **Sudo model:** Live sessions get passwordless `sudo` strictly via Debian `live-config` (`/etc/sudoers.d/live`). Installed systems keep standard password-authenticated `sudo` (`%sudo ALL=(ALL:ALL) ALL`).
- **MAC & Kernel Hardening:** Boots with `apparmor=1 security=apparmor`, includes `apparmor-profiles` and `apparmor-profiles-extra`, plus `kernel.kptr_restrict=2`, `kernel.unprivileged_bpf_disabled=1`, `kernel.yama.ptrace_scope=1`, `net.ipv4.tcp_syncookies=1`, and `fs.suid_dumpable=0`.
- **Network Privacy:** NetworkManager randomizes MAC addresses on Wi-Fi scans, Wi-Fi connections, and Ethernet, with IPv6 privacy extensions enabled. `systemd-resolved` enables DNS-over-TLS (`opportunistic`) with Quad9 fallback and disables LLMNR/mDNS.
- **No Unwanted Broadcasts:** `avahi-daemon` and `tor` are disabled by default on boot (`tor` remains ready for opt-in use via `sudo systemctl start tor` / `torsocks`).
- **Firewall & Browser:** UFW enabled (deny incoming, allow outgoing); Firefox ESR disables telemetry, studies, Pocket, sponsored tiles, form history, enables HTTPS-Only Mode + tracking/fingerprinting protection, and symlinks `/etc/firefox/policies` to `/etc/firefox-esr/policies`.
- **Firmware & Hardware:** Targeted x86 desktop/laptop firmware (`firmware-misc-nonfree`, `firmware-amd-graphics`, `firmware-intel-graphics`, `firmware-intel-sound`, `firmware-sof-signed`, `firmware-iwlwifi`, `firmware-realtek`, `firmware-atheros`, `firmware-brcm80211`, `firmware-mediatek`) plus `intel-microcode` and `amd64-microcode` (drops unused server/ARM firmware like `firmware-netronome` and `firmware-qcom-soc`).
- **Tooling:** Includes `linux-headers-amd64`, `dkms`, `build-essential`, `fastfetch`, `7zip`, `strace`, `tcpdump`, `nmap`, `nftables`, `ufw`, `apparmor`, `firejail`, `wireguard-tools`, `openvpn`, `tor`, `torsocks`, `macchanger`, `bleachbit`, and `mat2`.
