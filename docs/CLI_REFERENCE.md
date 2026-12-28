# Black Devin CLI & Operator Reference

Complete command reference for **Black Devin `v2.2.1`** — unified control plane, on-demand software provisioning, privacy/sovereignty tools, defensive labs, and desktop shortcuts.

---

## 1. Unified Control Plane (`black-devin-ctl`)

### System Status, Health & Upgrades

| Command | Privilege | Description |
| --- | --- | --- |
| `black-devin-ctl status` | User | OS release, mode, UFW, AppArmor, DNS-over-TLS, `auditd`, zram, Tor/Avahi, KVM/Podman, MACs |
| `black-devin-ctl doctor` | User / `sudo` | Extended diagnostics: disk usage, failed systemd units, `nftables` egress table, and toolchain versions |
| `black-devin-ctl privacy-audit` | User / `sudo` | Verifies zero-telemetry env, VS Code defaults, NM DHCP/connectivity privacy, DoT, Firefox uBlock, Bluetooth policy, `/dev/shm` `noexec`, `/proc` `hidepid`, zero `exim4`, Minisign key, disk encryption & listening ports |
| `black-devin-ctl upgrade --check` | User | Checks GitHub Releases for a newer `black-devin-base` version and displays pending profile modules |
| `sudo black-devin-ctl upgrade` | `sudo` | Downloads latest `black-devin-base_*.deb` + `SHA256SUMS` (+ optional Minisign sig), installs in-place, and reconciles pending profile modules |
| `sudo black-devin-ctl upgrade --full` | `sudo` | Same as `upgrade`, plus runs `sync-tools` and `flatpak update -y` |
| `sudo black-devin-ctl upgrade --full --require-sig` | `sudo` | Strictly requires a valid Minisign signature against `/etc/black-devin/release-signing.pub` |
| `sudo black-devin-ctl sync-tools` | `sudo` | Installs/syncs all `v1.8`–`v2.1` APT, Python venv, and SHA256-pinned `uv`/`mise` tool packs while keeping opt-in daemons disabled |

### Declarative Software Profile (`profile`)

| Command | Privilege | Description |
| --- | --- | --- |
| `black-devin-ctl profile status` | User | Shows active preset, desired modules, installed modules, and pending modules |
| `sudo black-devin-ctl profile set-preset <preset>` | `sudo` | Sets preset (`minimal`, `developer`, `cyber-pro`, `full-workstation`) in `/var/lib/black-devin/software-profile.json` |
| `sudo black-devin-ctl profile apply` | `sudo` | Runs `/usr/local/sbin/black-devin-provision` immediately |

### Firewall Modes, VPN Kill-Switch & Privacy Controls

| Command | Privilege | Description |
| --- | --- | --- |
| `sudo black-devin-ctl mode daily` | `sudo` | Strict default-deny IN, allow OUT, lab subnets closed, Tor stopped, radios unblocked |
| `sudo black-devin-ctl mode lab` | `sudo` | External deny, allows local lab subnets `10.99.0.0/24` and `192.168.122.0/24` |
| `sudo black-devin-ctl mode tor` | `sudo` | Starts opt-in Tor SOCKS5 proxy on `127.0.0.1:9050` |
| `sudo black-devin-ctl mode airgap` | `sudo` | Zero-outbound isolation: default-deny IN & OUT, Tor stopped, `rfkill block all` |
| `black-devin-ctl vpn-killswitch status` | User | Shows whether outbound VPN kill-switch is active |
| `sudo black-devin-ctl vpn-killswitch enable <iface>` | `sudo` | Restricts outbound traffic strictly to `<iface>` (e.g., `wg0` or `tun0`), loopback & RFC1918 LAN |
| `sudo black-devin-ctl vpn-killswitch disable` | `sudo` | Removes kill-switch rules and restores normal outbound traffic |
| `sudo black-devin-ctl mac refresh <iface>` | `sudo` | Randomizes MAC address on `<iface>` via `macchanger` |
| `sudo black-devin-ctl usbguard-init` | `sudo` | Generates USB allowlist from currently connected devices (non-empty check) and enables `usbguard` |
| `black-devin-ctl hardware-privacy [status\|cam-off [--persist]\|cam-on [--persist]\|mic-mute\|mic-unmute]` | User / `sudo` | Toggles `uvcvideo` webcam driver (optional `--persist` blacklist) and default microphone mute |
| `black-devin-ctl disk-encrypt [status\|recovery-key <dev>\|enroll-tpm2 <dev>]` | User / `sudo` | Manages LUKS2 recovery keys and TPM 2.0 PCR 7 auto-unlock (`systemd-cryptenroll`) |
| `black-devin-ctl apt-repo [status\|enable [--url <url>]\|disable]` | User / `sudo` | Opt-in signed GitHub Pages APT repository for `black-devin-base` updates |
| `black-devin-ctl panic` | User | Runs `black-devin-panic` (drop `sudo`, clear clipboard, unmount FUSE vaults, lock screen) |
| `black-devin-ctl battery-cap [status\|set <60\|80\|100>]` | User / `sudo` | Manages laptop battery charge threshold via TLP drop-in |
| `black-devin-ctl repair [network\|audio\|disk\|printing-on\|printing-off]` | User / `sudo` | One-command Quick Repair for Wi-Fi/DNS, PipeWire audio, disk cleanup & opt-in CUPS printing |

### Authentication, Auditing, Signing, Snapshots & Labs

| Command | Privilege | Description |
| --- | --- | --- |
| `black-devin-ctl auth status` | User / `sudo` | Displays `pwquality`, `faillock`, `su`, `sudo`, Polkit, MFA status, and RBAC tier memberships |
| `sudo black-devin-ctl auth unlock <user>` | `sudo` | Resets `pam_faillock` lockout counter |
| `sudo black-devin-ctl auth enable-totp <user>` | `sudo` | Enrolls TOTP 2FA via `google-authenticator` |
| `sudo black-devin-ctl auth enable-fido2 <user>` | `sudo` | Enrolls FIDO2/YubiKey hardware key via `pam_u2f` |
| `black-devin-ctl display [status\|scale <1\|1.5\|2>\|arandr]` | User | Multi-monitor & HiDPI scaling helper (XFCE `xsettings` + `environment.d`) |
| `black-devin-ctl hardware-check` | User | Bare-metal hardware check: KVM, TPM 2.0, UEFI/SB, GPU, Wi-Fi/BT, sleep, battery, `fprintd`, persistence |
| `sudo black-devin-ctl auth enable-fingerprint <user>` | `sudo` | Enrolls fingerprint via `fprintd` and enables `pam_fprintd` on demand |
| `black-devin-ctl user list` | User | Lists users and RBAC tiers (`Tier 1 Admin`, `Tier 2 Operator`, `Tier 3 Standard`) |
| `sudo black-devin-ctl user create <name> --tier <standard\|operator\|admin>` | `sudo` | Creates a user with `0750` home and tier-scoped groups |
| `sudo black-devin-ctl grub-password` | `sudo` | Configures interactive PBKDF2 password protection for GRUB superuser `root` |
| `sudo black-devin-ctl audit` | `sudo` | Verifies CIS/KSPP sysctls, bootflags (`init_on_free=1`), PAM/login.defs, `bd-oobe` lock, AppArmor, `auditd`, and runs `lynis` |
| `black-devin-ctl signing-key [status\|generate\|trust <pubkey>]` | User / `sudo` | Manages trusted Minisign release key at `/etc/black-devin/release-signing.pub` |
| `sudo black-devin-ctl snapshot <create [comment]\|list>` | `sudo` | Creates or lists Timeshift OS snapshots |
| `black-devin-ctl lab create <name> [--image kali\|debian\|ubuntu\|alpine] [--isolated]` | User | Creates a rootless Distrobox or air-gapped (`--network=none`) Podman sandbox |
| `black-devin-ctl lab enter <name>` / `list` / `destroy <name> [--purge]` | User | Enter, list, or destroy lab containers |
| `sudo black-devin-ctl net <status\|start\|stop>` | `sudo` | Controls the air-gapped KVM network `lab-isolated` (`10.99.0.0/24`) |
| `black-devin-ctl oobe [--reset]` | User | Re-opens or resets the First-Boot OOBE wizard |

---

## 2. On-Demand Modules (`black-devin-setup`)

Run `black-devin-setup list` to view live status, or `sudo black-devin-setup <mod1> [mod2 ...]`:

| Category | Modules (`26` total) |
| --- | --- |
| **App Store & IDEs** | `flathub`, `vscodium`, `vscode`, `vscode-insiders`, `dbeaver` |
| **Dev Toolchains, QA & Cloud** | `rust`, `go`, `node`, `docker`, `playwright`, `bruno`, `k6`, `k8s` (`kubectl`, `helm`, `k9s`) |
| **Cybersecurity, OSINT & DFIR** | `mitmproxy`, `ghidra`, `burp`, `zaproxy`, `seclists`, `osint-pro` (`maigret`, `theHarvester`), `dfir-pro` (`plaso`, `autopsy`) |
| **Privacy, Compatibility & Creative** | `tor-browser`, `wine`, `creative` (`gimp`, `inkscape`, `libreoffice-draw`) |
| **AI, GPU & Gaming (Opt-In)** | `local-ai` (Ollama, disabled at boot), `nvidia` (Debian non-free driver), `gaming` (Flathub Steam + ProtonUp-Qt) |

---

## 3. Standalone Utilities & GUI Tools

| Tool | Description |
| --- | --- |
| `black-devin-center` | Dark-glass GTK4 / Libadwaita Control Center GUI (Overview, Security, Dev & Labs, Auth & RBAC, Modules) |
| `black-devin-oobe` | 9-step First-Boot OOBE Setup Wizard (also runs as isolated `bd-oobe` kiosk on fresh installs) |
| `black-devin-provision [--status]` | Background root provisioner reconciling `/var/lib/black-devin/software-profile.json` |
| `black-devin-panic` | Drops `sudo -K`, scrubs X11/clipman clipboards, unmounts user FUSE vaults, locks screen |
| `black-devin-webapp create\|list\|remove` | Builds lightweight cookie-isolated Firefox ESR desktop web apps (no Electron bloat) |
| `black-devin-pre-upgrade-snapshot` | Automatic debounced Timeshift pre-upgrade snapshot hook for `apt` and `black-devin-ctl upgrade` |
| `uv` / `uvx` & `mise` | Fast Python package manager (`uv 0.14.0`) & polyglot version manager (`mise v2026.12.19`) |
| `gnome-software` | GUI App Store with Flathub Flatpak integration (autostart removed for lean RAM) |
| `adlab status\|init-net\|demo-up\|up\|test\|capture\|audit\|reset` | Unified defensive dev, SAST/SCA & air-gapped lab orchestrator |
| `adlab-avd status\|init\|start\|frida-setup` | Isolated Android AVD + Frida dynamic analysis lab |
| `firefox-lab` | Isolated Firefox ESR profile auto-detecting local proxy `127.0.0.1:8080` |
| `cyberchef` | Air-gapped Offline CyberChef `11.7.0` launched in Firefox ESR |

---

## 4. Essential Keyboard Shortcuts

| Shortcut | Action |
| --- | --- |
| `Super` *(tap)* | Whisker Application Menu (`01`–`10` categorized) |
| `Super + Space` | Rofi Spotlight Command Palette |
| `Super + Tab` | Window Switcher (Rofi) |
| `Super + T` / `Ctrl + Alt + T` | Terminal Emulator |
| `Super + E` | File Manager (Thunar, with `mat2` & `ExifTool` right-click actions) |
| `Super + L` | Lock Screen |
| `Super + Shift + L` | **Panic Lock & Scrub** (`black-devin-panic`) |
| `Super + Shift + S` | Region Screenshot |
| `Super + Left / Right / Up / Down` | Snap Left / Right / Maximize / Minimize |
| `Super + P` | Display Settings |
