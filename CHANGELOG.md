# Changelog

All notable changes to **Black Devin** are documented in this file.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [2.2.1] - 2026-12-28

**Pre-Trusted Minisign Key, Cached PyPI Venv, Custom AppArmor Profiles, Container Upgrade CI & Bare-Metal Polish.**

### Added
- **Pre-trusted Minisign release public key (`/etc/black-devin/release-signing.pub`):** Bundled inside both the ISO and `black-devin-base` (`0644`, tracked in `conffiles`) so `sudo black-devin-ctl upgrade --full --require-sig` works out of the box.
- **Cached `/opt/adlab/venv-tools` archive (`build.sh` + `0320`):** Keyed by `config/pip-tools.requirements.txt` SHA256 to skip re-downloading 100+ PyPI wheels on rebuilds and support offline rebuilds.
- **3 Custom AppArmor profiles:** Added profiles for `black-devin-panic`, `black-devin-webapp`, and `adlab` (validated via `apparmor_parser -Q --preprocess` in CI and shipped in `black-devin-base`).
- **Live Debian 13 container upgrade test (`deb-upgrade-test` in `ci.yml`):** Tests fresh `dpkg -i`, `preinst`/`postinst`, `proc` group creation, permissions, and conffile-preserving upgrade inside `debian:trixie-slim`.
- **Bare-metal / real-hardware polish:**
  - Suspend-resume hook `/etc/systemd/system-sleep/99-black-devin-resume` (restores NetworkManager & flushes DNS cache while respecting `airgap` mode and Bluetooth `AutoEnable=false`).
  - Fingerprint PAM support (`fprintd`, `libpam-fprintd` — D-Bus on demand, zero idle RAM) via `sudo black-devin-ctl auth enable-fingerprint <user>`.
  - HiDPI & multi-monitor CLI (`black-devin-ctl display [status|scale <1|1.5|2>|arandr]`).
  - Bare-metal diagnostic (`black-devin-ctl hardware-check`) and [docs/HARDWARE_COMPATIBILITY.md](docs/HARDWARE_COMPATIBILITY.md).

### Fixed
- Includes the `ca64637` fixes: async Overview profile card in Control Center, unified `EXIT` trap & safe `rustup` download in `0300`, `adlab status` `uv`/`mise`/`vscode-insiders` clarity, `sync-tools` `v2.2+` banner, resilient OpenPGP key normalizer in `apt-repo.yml`, and synced docs.

## [2.2.0] - 2026-12-27

**Enterprise Hardening, Async UI, ISO Size Optimization & Supply-Chain Trust Edition (Tracks 1–3).**

### Added (Track 3 — Enterprise Features)
- **TPM 2.0 + LUKS2 & Recovery Key CLI (`black-devin-ctl disk-encrypt`):** Added `status`, `recovery-key <luks-dev>`, and `enroll-tpm2 <luks-dev>` (`--tpm2-pcrs=7`), backed by Debian 13 `systemd-cryptsetup`, `tpm2-tools`, and `mokutil`.
- **NVIDIA Secure Boot MOK enrollment helper:** `black-devin-setup nvidia` automatically detects Secure Boot via `mokutil --sb-state` and guides DKMS MOK import (`/var/lib/dkms/mok.pub`).
- **Signed GitHub Pages APT repository:** Added `scripts/build-apt-repo.sh`, `.github/workflows/apt-repo.yml` (publishes `dists/trixie` + optional GPG `InRelease`/`Release.gpg` to `gh-pages`), and `black-devin-ctl apt-repo [status|enable|disable]`.
- **Automated installer integrity check (`test-iso.sh verify-installer`):** Extracts and verifies Calamares configs, `policy-rc.d`, HTTPS APT sources, pre-`umount` drain, offline bootloader/LUKS pool (`grub-pc`, `grub-efi-amd64`, `shim-signed`, `cryptsetup-initramfs`), and executable `black-devin-base.{preinst,postinst}` directly from the built ISO SquashFS.

### Fixed & Optimized (Track 1 — Bug Fixes, Async UI, Upgrade Safety & ISO Size)
- **Zero-breakage `DEBIAN/preinst` & safe `dpkg` upgrade flags:** Added `packages/black-devin-base/DEBIAN/preinst` (`0755`) creating the `proc` group and adding `polkitd`/`lightdm`/`bd-oobe` *before* unpacking `10-hidepid.conf`, and passed `--force-confdef --force-confold` in `black-devin-ctl upgrade`.
- **Async GTK4 Control Center:** Moved toolchain/module probing off the GTK main thread onto daemon worker threads with `GLib.idle_add` + generation guard so startup and Refresh stay instant; fixed `get_release_info()` version fallback drift.
- **Security & privacy fixes:** `black-devin-panic` now flushes `ssh-add -D` and reloads `gpg-agent`; `black-devin-webapp` rejects control chars/whitespace/quotes and escapes `%` → `%%`; `black-devin-postinstall` writes `https://deb.debian.org` and `https://security.debian.org` sources; `hardware-privacy cam-off|cam-on` supports `--persist`.
- **ISO size & build-speed optimizations:** Lowered SquashFS `zstd` level `12` → `9`, moved `code-insiders` to opt-in module **`vscode-insiders`** (`26` modules total; AppArmor profile & telemetry-off defaults preserved), pruned `__pycache__` in `/opt/adlab/venv-tools`, and removed `/usr/share/doc/*/examples`.

### Hardened (Track 2 — Supply Chain & Automated Tests)
- **Pinned PyPI lockfile (`config/pip-tools.requirements.txt`):** Locked all 9 `/opt/adlab/venv-tools` packages (`frida`, `frida-tools`, `bandit`, `semgrep`, `locust`, `mitmproxy`, `ruff`, `schemathesis`, `volatility3`) to exact verified Debian 13 Python 3.13 versions.
- **Hardened `black-devin-setup` installers:** Replaced raw `curl | sh`/`bash` pipes for `rustup`, `helm`, and `ollama` with HTTPS TLS 1.2 download-to-`mktemp` + non-empty check + cleanup.
- **Optional bundled Minisign public key:** `scripts/build-deb.sh` automatically packages `/etc/black-devin/release-signing.pub` when present (never private keys).
- **`bats` CLI unit test suite (`tests/cli.bats`):** Wired into `.github/workflows/ci.yml` alongside `preinst`, `build-apt-repo.sh`, and `pip-tools.requirements.txt` validation.

## [2.1.1] - 2026-12-27

**Reliability, Upgrade-Safety & Polish Patch — Calamares `umount` Fix, `black-devin-base` `postinst`, `conffiles` Sync, Ollama Launcher & `sync-tools` Parity.**

### Fixed
- **Calamares final `umount` failure (`Could not unmount the root of the target system`):**
  - `black-devin-bootloader-config` now installs a tagged temporary `${ROOT}/usr/sbin/policy-rc.d` (`exit 101`) and disables APT `Post-Invoke-Success` hooks against the offline pool so daemons (`packagekit`, `gpg-agent`, etc.) cannot spawn inside `${ROOT}` during install steps.
  - `black-devin-postinstall` now includes `proc` in the fallback `bd-oobe` account, removes the tagged temporary `policy-rc.d`, flushes buffers (`sync` + `udevadm settle`), terminates only stray processes rooted inside `${ROOT}`, and lazily unmounts leftover `os-prober`/`tmp` submounts before Calamares `umount`.
- **Upgraded `< v2.0.0` VMs dropping to `tty1` (`216/GROUP` missing `proc` group):** Added `packages/black-devin-base/DEBIAN/postinst` (`0755`) to idempotently create the `proc` system group, add `polkitd`/`lightdm`/`bd-oobe`, normalize permissions, keep Bluetooth `AutoEnable=false`, remove `gnome-software` autostart, reload systemd, and enable Black Devin services without killing active graphical sessions.
- **`black-devin-base` `DEBIAN/conffiles` sync (`26` → `44` `/etc/` files):** Added all user-configurable `/etc/` files shipped by `build-deb.sh` (excluding `/etc/black-devin-release`) plus CI assertions for both `DEBIAN/postinst` executability and 100% `conffiles` coverage.
- **In-place `sync-tools` parity:** `black-devin-ctl upgrade --full` (`sync-tools`) now also installs SHA256-verified `uv 0.14.0` and `mise v2026.12.19` when missing on older systems.

### Added
- **Ollama (`local-ai`) Discoverability:** Added `bd-ollama-ai.desktop` (`01 - Development`, searchable as `ollama`/`ai`/`llm`/`local-ai`), Control Center **Dev & Labs** button & toolchain matrix row, `black-devin-ctl doctor` status line, and an explicit `ollama` CLI hint when `black-devin-setup local-ai` skips as already installed.

## [2.1.0] - 2026-12-26

**Developer & Mainstream Adoption Pack — Auto-Rollback Snapshots, GUI App Store, `uv` + `mise`, Opt-In Local AI / NVIDIA / Gaming, Quick Repair & Visual Showcase.**

### Added
- **SHA256-locked `uv 0.14.0` & `mise v2026.12.19` (`config/toolchains.lock` — `13` pins):** Installed system-wide into `/usr/local/bin/{uv,uvx,mise}` via `0300-languages-rust-go.hook.chroot` with `bd-uv-mise.desktop`.
- **Automatic pre-upgrade Timeshift snapshots (`black-devin-pre-upgrade-snapshot` + `80-black-devin-timeshift-autosnap`):** Safely snapshots configured Timeshift hosts before `apt` upgrades and `black-devin-ctl upgrade` (debounced 30m, silently skipped on Live ISOs or unconfigured Timeshift).
- **GUI App Store, PipeWire Bluetooth Audio, Media Codecs & Opt-In Printing (`ides-desktop.list.chroot`):** Added `gnome-software`, `gnome-software-plugin-flatpak` (autostart removed for lean RAM), `libspa-0.2-bluetooth`, `ffmpeg`, `gstreamer1.0-libav`, `gstreamer1.0-plugins-good`, `cups`, and `system-config-printer` (`cups.*` disabled at boot).
- **Isolated Web-App Builder (`black-devin-webapp` + `bd-webapp-builder.desktop`):** Turns websites into lightweight cookie-isolated Firefox ESR desktop apps (zero Electron bloat).
- **3 New Opt-In `black-devin-setup` Modules (`25` total, synced across OOBE & Control Center):** `local-ai` (Ollama, disabled at boot), `nvidia` (Debian 13 `non-free` driver + CUDA/Vulkan), and `gaming` (Flathub Steam + ProtonUp-Qt).
- **Laptop Ergonomics & Quick Repair:** Added `black-devin-ctl battery-cap [status|set <60|80|100>]`, `black-devin-ctl repair [network|audio|disk|printing-on|printing-off]`, and a **Quick Repair & Daily Tools** card inside Control Center Overview.
- **Visual Showcase:** Real screenshots added to `docs/screenshots/` and embedded in `README.md`.

## [2.0.0] - 2026-12-26

**Privacy, Sovereignty, Cryptographic Trust & Daily-Driver Essentials Edition (All P0–P2 Hardening Implemented).**

### Added / Hardened (P0 — Zero-Telemetry, Browser/Network Privacy & Cryptographic Signing)
- **System-wide zero-telemetry env (`etc/environment.d/60-black-devin-privacy.conf`):** `DO_NOT_TRACK=1`, `DOTNET_CLI_TELEMETRY_OPTOUT=1`, `GOTELEMETRY=off`, `GOTOOLCHAIN=local`, `SEMGREP_SEND_METRICS=off`, `TRIVY_DISABLE_TELEMETRY=true`, `NEXT_TELEMETRY_DISABLED=1`, `POWERSHELL_TELEMETRY_OPTOUT=1`, `HOMEBREW_NO_ANALYTICS=1`, `SAM_CLI_TELEMETRY=0`.
- **VS Code & VS Code Insiders default privacy settings:** Disabled telemetry, experiments, RedHat telemetry, and release notes in `/etc/skel/.config/Code{, - Insiders}/User/settings.json` (user-editable).
- **NetworkManager privacy:** Disabled DHCP hostname broadcasting (`ipv4/ipv6.dhcp-send-hostname=false`) and periodic connectivity pings (`30-disable-connectivity-check.conf`).
- **Firefox ESR policy upgrade:** Disabled SearchSuggest & NetworkPrediction, protected WebRTC local IP leakage, enabled Total Cookie Protection (default), allowed user-choice Firefox Accounts, and added user-removable uBlock Origin policy.
- **Minisign cryptographic release signing:** Added `minisign`, `black-devin-ctl signing-key [status|generate|trust]`, optional `--require-sig` verification in `black-devin-ctl upgrade`, and GitHub Actions signing hook in `release.yml`.

### Added / Hardened (P1 — Zero-MTA, Kernel/DMA/Mount Hardening & Sovereignty Controls)
- **Zero `exim4` MTA & zero `geoclue-2.0`:** Moved `chkrootkit` (alongside `rkhunter` and `redshift-gtk`) to `--no-install-recommends` in `0100-custom-setup.hook.chroot`.
- **Boot & DMA hardening:** Added `init_on_free=1 intel_iommu=on amd_iommu=on iommu=pt` (VMware/QEMU-safe) to GRUB & Live cmdline and blacklisted `thunderbolt`.
- **Safe runtime mount hardening (`black-devin-mount-harden` + `black-devin-mount-hardening.service`):** Remounts `/dev/shm` `nodev,nosuid,noexec`, standalone `/tmp` `nodev,nosuid`, and `/proc` `hidepid=invisible,gid=proc` with `polkitd`/`systemd-logind`/`lightdm`/`bd-oobe` `proc` group drop-ins.
- **New `black-devin-ctl` sovereignty commands & Control Center buttons:**
  - `mode airgap` (default-deny IN & OUT + `rfkill block all`)
  - `vpn-killswitch [status | enable <iface> | disable]`
  - `usbguard-init` (safe policy generation from connected devices before enabling)
  - `hardware-privacy [status | cam-off | cam-on | mic-mute | mic-unmute]`
  - `privacy-audit` (live telemetry, network, mount, `exim4`, encryption, port & signing report)
  - `black-devin-panic` (`Super+Shift+L` & Control Center button: drop `sudo`, clear clipboard/clipman, unmount FUSE vaults, lock screen)

### Added (P2 — Encrypted User Backups, Integrity Init & Daily-Driver Essentials)
- **Encrypted `/home` backups:** `borgbackup`, `vorta` (GUI), and `restic` (with Vorta in menu & Control Center).
- **Daily-driver essentials:** `blueman` (with privacy default `AutoEnable=false` in `/etc/bluetooth/main.conf`), `arandr`, `redshift-gtk` (no geolocation daemon), `xclip`, `rfkill`, `libnotify-bin`.
- **AIDE baseline & `sudo-io` retention:** `black-devin-aide-init.service` (installed OS only, skipped on Live ISO) and `/etc/logrotate.d/black-devin-sudo-io` (4-week log rotation + 14-day I/O pruning).
- **New menu launchers:** `bd-privacy-audit.desktop` and `bd-panic-lock.desktop`.

## [1.9.1] - 2026-12-25

**Setup-Time Root Provisioning & Declarative Upgrade Reconciliation — Fixes All 3 OOBE/Upgrade Software Gaps (Option 2).**

### Fixed
- **Gap 1 — OOBE Step 8 synced with all 22 `black-devin-setup` modules:** Expanded `SETUP_MODULES_META`, `_is_module_installed()`, and `black-devin-oobe-apply` `ALLOWED_MODULES` from 12 → 22 modules, added `SYSTEM_PATH` probing, disabled Pango markup on Apps rows, and collapsed already-preinstalled ISO modules cleanly.
- **Gap 2 — Zero-password-prompt setup-time provisioning:** Replaced the fragile `sudo black-devin-setup` post-login terminal handoff with `black-devin-provision.service` + `/usr/local/sbin/black-devin-provision` (runs as root, writes readable progress to `/var/log/black-devin-provision.log`, handles offline/partial mirrors cleanly with 0 failed systemd units, and watches live progress without blocking login).
- **Gap 3 — Persistent desired/pending software reconciliation on upgrade:** Added `/var/lib/black-devin/software-profile.json` written by OOBE and updated automatically on manual `black-devin-setup` installs; `black-devin-ctl upgrade` and `upgrade --full` now automatically install any skipped/offline/pending modules and new preset additions (plus `flatpak update -y` on `--full`).

### Added
- **OOBE Step 8 & Control Center Role Presets:** `minimal`, `developer`, `cyber-pro`, `full-workstation`, and `custom` presets.
- **`black-devin-ctl profile [status | set-preset <p> | apply]`:** Manage and reconcile your declarative software profile anytime (with bash completions).
- **Control Center Overview & Modules integration:** Shows live Software Profile status (ready / pending / background provisioning) with **Install Pending Now**, **View Provision Log**, and one-click preset buttons.

## [1.9.0] - 2026-12-25

**Complete Office & Reporting Suite, Digital Footprint (OSINT) & Deep DFIR, Privacy Upgrade Pack, Dev Static Analysis/Coverage & Multi-Arch QEMU + vTPM 2.0.**

### Added (Track 1 — Office, Reporting & Document Utilities)
- **`office-docs.list.chroot`:** Added `libreoffice-writer`, `libreoffice-calc`, `libreoffice-impress`, `libreoffice-gtk3`, `pdfarranger`, `qpdf`, `poppler-utils`, `xournalpp`, `cherrytree`, `pandoc`, `tesseract-ocr`, `tesseract-ocr-eng`, `ocrmypdf`, and `graphviz`.
- **`09 - Office & Reporting` Whisker Menu category** with `bd-pandoc-report`, `bd-ocrmypdf`, and `bd-mat2-sanitize` launchers.

### Added (Track 2 — Digital Footprint / OSINT, Deep DFIR & Authorized Auditing)
- **`dfir-osint.list.chroot`:** Added `sherlock`, `sublist3r`, `recon-ng`, `mediainfo`, `ewf-tools`, `afflib-tools`, `guymager`, `scalpel`, `hashdeep`, `ssdeep`, `reglookup`, `libhivex-bin`, `chntpw`, `pff-tools`, `pst-utils`, `dislocker`, `readpe`, `vbindiff`, `wxhexeditor`, `extundelete`, `ext4magic`, `wafw00f`, `smbclient`, `ldap-utils`, `hping3`, and `netdiscover`.
- **`rkhunter` without MTA bloat:** Installed via `--no-install-recommends` in `0100-custom-setup.hook.chroot` (zero `exim4` pulled into the ISO) with cron alerts disabled.
- **`10 - OSINT & Forensics (DFIR)` Whisker Menu category** with 9 new `bd-*.desktop` launchers and a 1-click **Kali Isolated Lab** button in Control Center.

### Added (Track 3 — Privacy Upgrade Pack)
- **Encrypted vaults, anonymous sharing & outbound app firewall (`custom.list.chroot`):** Added `gocryptfs`, `cryfs`, `sirikali`, `onionshare`, `nyx`, `seahorse`, `pass`, `opensnitch`, and `python3-opensnitch-ui` (`opensnitch`/`opensnitchd` disabled by default at boot and autostart desktop removed so users opt in via Control Center → Security).
- **Thunar right-click actions (`etc/skel/.config/Thunar/uca.xml`):** Added **Sanitize Metadata (mat2)** and **Inspect Metadata (ExifTool)** right alongside **Open Terminal Here**.

### Added (Track 4 — Dev Static Analysis, QA Coverage & Multi-Arch Emulation)
- **`dev-testing.list.chroot`:** Added `cppcheck`, `clang-tidy`, `clang-format`, `shfmt`, `python3-mypy`, `python3-flake8`, `lcov`, `gcovr`, `zzuf`, `apache2-utils`, `mariadb-client`, `mycli`, `buildah`, `zoxide`, and `ncdu`.
- **`lab-runtime.list.chroot`:** Added `qemu-system-arm`, `qemu-system-mips`, `qemu-system-misc`, `swtpm`, and `swtpm-tools` (Windows 11 / measured-boot vTPM 2.0 + ARM/AArch64/MIPS/RISC-V full-system emulation).
- **6 new `black-devin-setup` on-demand modules (`22` total):** `osint-pro` (`maigret`, `theHarvester`), `dfir-pro` (`plaso`, `autopsy`), `tor-browser`, `wine`, `dbeaver`, and `creative` (`gimp`, `inkscape`, `libreoffice-draw`).
- **Upgraded `black-devin-ctl sync-tools` / `upgrade --full` & `doctor`:** Syncs all `v1.9` packs in-place onto existing VMs with zero daemon bloat.

## [1.8.1] - 2026-12-25

**Live-VM Polish Release — Centered LightDM Login Screen, Dark Control Center UI, Non-Root CLI Fixes, System-Wide Rust/Go GUI Env & One-Command Tool Sync.**

### Fixed
- **`black-devin-ctl` non-root PATH & AppArmor crash:** Exported `/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin` so `ufw` and `aa-enabled` resolve cleanly for standard users, guarded `/sys/kernel/security/apparmor/profiles` reads to root (`EUID -eq 0`), and passed `RUSTUP_HOME`/`CARGO_HOME` in `cmd_doctor`.
- **`black-devin-center` dark theme & Pango markup warnings:** Forced `Adw.ColorScheme.FORCE_DARK`, styled headerbar/boxed-lists/buttons/progressbars in dark glass matching OOBE, disabled Pango markup on every `Adw.ActionRow` (`&` no longer triggers `Gtk-WARNING`), filtered non-zero command stderr out of toolchain versions, passed `SYSTEM_PATH` + Rust env to probes, and quoted terminal wrapper commands with `shlex.quote`.
- **GUI & shell Rust/Go toolchain visibility:** Added `/etc/environment.d/50-black-devin-toolchains.conf` exporting `RUSTUP_HOME`, `CARGO_HOME`, and `PATH` for systemd/graphical sessions.

### Added
- **Centered, branded LightDM login screen (`slick-greeter`):** Added `content-align=center`, `enable-hidpi=auto`, dark `#070d19` fallback, `other-monitors-logo`, and a custom `1920x1080` `black-devin-login.png` backdrop with upper-center logo and subtle glass login card stage.
- **`black-devin-ctl sync-tools` & `upgrade --full`:** One command installs/syncs the `v1.8+` QA testing & DFIR APT packages (disabling heavy background daemons immediately) and `ruff`/`schemathesis`/`volatility3` inside `/opt/adlab/venv-tools`, wired into Control Center buttons and bash completions (`playwright`, `bruno`, `k6`, `k8s`, `doctor`, `upgrade`, `sync-tools`, `grub-password`).
- **Packaged in `black-devin-base_1.8.1_all.deb`:** Existing `v1.8.0` VMs receive the centered login screen, dark Control Center fixes, env file, and `sync-tools` automatically via `sudo black-devin-ctl upgrade && sudo black-devin-ctl sync-tools`.

## [1.8.0] - 2026-12-25

**Complete Developer, QA Testing & Kali-Class Security Pro Edition + Track C (`black-devin-center` GTK4 Control Center GUI & `black-devin-ctl upgrade`) + CI Fix.**

### Fixed
- **CI `SC2148` failure on `config/toolchains.lock`:** Added `# shellcheck shell=bash` and `# shellcheck disable=SC2034` directives so GitHub Actions ShellCheck passes cleanly.

### Added (Part B — QA Testing, Kali-Class DFIR, Menu & CI Guards)
- **Software Testing & Developer Ergonomics (`dev-testing.list.chroot`):** Added `afl++`, `bats`, `python3-pytest-cov`, `python3-pytest-xdist`, `python3-hypothesis`, `hyperfine`, `wrk`, `siege`, `iperf3`, `stress-ng`, `pre-commit`, `just`, `mkcert`, `yq`, and `pgcli`, plus `ruff`, `schemathesis`, and `volatility3` in `/opt/adlab/venv-tools` (fail-fast verified in `0320`).
- **Kali-Class DFIR & Network Auditing (`security-observability.list.chroot`):** Added `testssl.sh`, `termshark`, `tcpflow`, `ssldump`, `python3-scapy`, `traceroute`, `dnsrecon`, `fierce`, `nbtscan`, `snmp`, `arpwatch`, `dc3dd`, `gddrescue`, `testdisk`, `clamav`, `suricata`, and `usbguard` (heavy/opt-in daemons disabled at boot for lean idle RAM and 0 failed units).
- **On-Demand `black-devin-setup` Modules:** Added `playwright` (+ Chromium), `bruno` (offline Git-native API client), `k6` (Grafana load testing), and `k8s` (`kubectl`, `helm`, `k9s`).
- **`08 - Software Testing & QA` Menu Category (`55` custom launchers total):** Added `black-devin-08-testing.directory`, 14 new `bd-*.desktop` launchers, and `black-devin-center.desktop` under `07 - Black Devin Control & Auth`.
- **Automated Calamares & Installer Regression Guards in CI:** Added checks verifying zero `@@ROOT@@` placeholders, `${ROOT}` in both `shellprocess_*.conf`, `try_remove` in `packages.conf`, `requiredStorage >= 32`, `TMPDIR=/tmp`, and `NEEDRESTART_SUSPEND=1`.

### Added (Part C — Control Center GUI & In-Place OS Upgrader)
- **`black-devin-center` (GTK4 / Libadwaita GUI):** Sleek dark-glass Control Center with 5 interactive pages (**Overview & Health**, **Security & Modes**, **Dev/QA & Labs**, **Auth & RBAC**, **Software Modules**), Polkit policy `org.blackdevin.ctl.policy`, desktop launcher, and `--check` headless self-test.
- **`black-devin-ctl upgrade [--check]`:** Checks GitHub Releases, downloads `black-devin-base_*.deb` + `SHA256SUMS`, strictly verifies SHA256 checksum, and upgrades installed machines in-place without reinstalling the ISO.
- **Expanded `black-devin-ctl doctor`:** Now reports `afl++`, `ruff`, `schemathesis`, `vol3`, `testssl`, and `black-devin-center` readiness.

## [1.7.0] - 2026-12-25

**Track A (Daily-Driver Software Pack + Offline CyberChef + Pre-Wired `mitmproxy` Lab)** & **Track B (SHA256 Supply-Chain Lock + Cached Toolchains)**.

### Added (Track A — Software, AppSec & Menu Completeness)
- **Web / Git / GUI Dev / Embedded packages:** `nodejs`, `npm`, `gh`, `lazygit`, `meld`, `sqlitebrowser`, `picocom`, `minicom`, and `openocd` (`dev-languages.list.chroot`).
- **Daily desktop & reporting pack:** `flameshot`, `xfce4-clipman`, `xfce4-clipman-plugin`, `evince`, `ristretto`, `mpv`, and `xarchiver` (`ides-desktop.list.chroot`).
- **Pre-wired `mitmproxy` / `mitmweb` AppSec proxy:** Added `mitmproxy` into `/opt/adlab/venv-tools` with `/usr/local/bin/{mitmproxy,mitmweb,mitmdump}` symlinks and 1-click launchers pairing directly with auto-proxy **Firefox Cyber Lab (`:8080`)**.
- **Air-gapped Offline CyberChef `11.7.0`:** Extracted to `/opt/cyberchef` with `/usr/local/bin/cyberchef` launcher opening offline in Firefox ESR.
- **Kali-style menu expansion (`41` custom launchers):** Added `bd-lazygit`, `bd-gh-cli`, `bd-node-shell`, `bd-uart-openocd`, `bd-checksec`, `bd-forensics`, `bd-cyberchef`, `bd-sslscan`, `bd-mitmweb`, and `bd-mitmproxy`, plus menu entries for `meld`, `sqlitebrowser`, and `KeePassXC`.
- **Doctor check expansion:** Added `node`, `mitmproxy`, and `cyberchef` status lines to `black-devin-ctl doctor`.

### Added / Hardened (Track B — Supply-Chain Lock & Fast Cached Rebuilds)
- **Pinned `config/toolchains.lock`:** Locked **11 upstream artifacts** (Go `1.27.5`, Android `cmdline-tools 17093898`, Ghidra `12.2`, JADX `1.5.7`, Apktool `3.0.3` JAR + wrapper, Gitleaks `8.30.1`, Trivy `0.77.0`, `radare2 6.2.6`, GEF pinned commit, and CyberChef `11.7.0`) with exact verified SHA256 checksums — eliminating GitHub API rate-limit failures and unverified `latest` fetches.
- **Reusable host-side toolchain cache in `build.sh`:** Pre-fetches, SHA256-verifies, caches in `cache/black-devin-toolchains/`, and stages all 11 locked archives for fast, resilient offline-friendly rebuilds (removing `/tmp/bd-toolchains` before SquashFS packing).
- **Fail-fast verification in `0300`/`0310`/`0320`:** Removed silent `|| echo WARN` swallowing for `pip` & Android SDK tools and added an end-of-hook assertion verifying all 15 RE/testing/AppSec binaries + GEF + Offline CyberChef.
- **CI lockfile validation:** Added `config/toolchains.lock` syntax and 11-entry 64-hex SHA256 verification to `.github/workflows/ci.yml`.

## [1.6.4] - 2026-12-25

Auto-proxy Firefox Cyber Lab, Ghidra 12.2 JDK 25 fix, VSCodium/VSCode APT keyring permission fix, and Lynis hardening upgrade.

### Fixed
- **NSA Ghidra 12.2 launch failure (`application.java.min=25`):** Installed official Debian 13 `openjdk-25-jdk` alongside `openjdk-21-jdk`, pinned `JAVA_HOME_OVERRIDE=/usr/lib/jvm/java-25-openjdk-amd64` in `${GHIDRA_DIR}/support/launch.properties`, and wired Ghidra's real icon into `ghidra.desktop` under `02 - Reverse Engineering`.
- **Firefox dock confusion & Cyber Lab proxy refusal:** Moved normal direct-internet `firefox-esr.desktop` (orange Firefox logo) onto dock slot `plugin-23`, gave `Firefox Cyber Lab (Auto-Proxy :8080)` a distinct `security-medium` shield icon, and upgraded `firefox-lab` to auto-detect whether `127.0.0.1:8080` is listening — proxying automatically when Burp/ZAP/`mitmproxy` runs and falling back cleanly to Direct mode otherwise.
- **`black-devin-setup` APT keyring `os error 13`:** Explicitly set `chmod 0755 /etc/apt/keyrings` and `chmod 0644` on generated `.gpg` and `.list` files in `install_vscodium` and `install_vscode` so hardened `umask 027` never blocks `_apt`.
- **UFW `log_martians` override (`KRNL-6000`):** Updated `/etc/ufw/sysctl.conf` to set `net/ipv4/conf/{all,default}/log_martians=1`.

### Added / Hardened (Lynis Audit)
- **Audit, integrity & rootkit tooling:** Added `debsums`, `apt-show-versions`, `apt-listchanges`, `acct`, `sysstat` (enabled), `chkrootkit`, `aide`, and `fail2ban` (configured with `backend = systemd` and `[sshd] enabled = false` for zero boot errors).
- **Permissions, banners, aging & umask:** Restricted `/etc/sudoers.d` (`0750`), `/etc/cron.*` (`0700`), and `/etc/crontab` (`0600`); configured `PASS_MAX_DAYS=365`, `PASS_MIN_DAYS=1`, `PASS_WARN_AGE=14`, `SHA_CRYPT_MIN_ROUNDS=10000`, `SHA_CRYPT_MAX_ROUNDS=50000` in `/etc/login.defs`; added explicit `umask 027` to `/etc/profile` & `/etc/bash.bashrc`; added authorized-use banners to `/etc/issue` & `/etc/issue.net`.
- **Systemd unit sandboxing & CLI helpers:** Sandboxed `black-devin-adlab-isolation.service` and `black-devin-oobe-cleanup.service`; added `black-devin-ctl doctor` and `black-devin-ctl grub-password` (interactive PBKDF2 GRUB superuser setup).

## [1.6.3] - 2026-12-25

Disk-full/GRUB black-screen prevention, VMware/QEMU display integration, VS Code Insiders AppArmor profile, Firefox ESR skel cleanup, low-disk alert, and Kali-style categorized Applications Menu.

### Fixed
- **Disk-full (`ENOSPC`) / post-GRUB black screen & Firefox `Profile Missing`:** Added `config/includes.chroot/etc/calamares/modules/welcome.conf` enforcing `requiredStorage: 32` GiB and `requiredRam: 2.0` GiB so Calamares blocks undersized 20 GiB disks (uncompressed OS is ~15 GiB). *(Expand VMware virtual disks to 40–50 GiB before installing.)*
- **GRUB-to-KMS black screen handoff:** Removed `GRUB_GFXPAYLOAD_LINUX="keep"` from `99-black-devin.cfg` so `vmwgfx`/Intel/AMD KMS drivers take over cleanly after GRUB on VMware BIOS/UEFI and bare metal.
- **VS Code Insiders AppArmor `userns` profile:** Added `/etc/apparmor.d/code-insiders` mirroring Debian 13's `/etc/apparmor.d/code` unconfined `userns` grant.
- **Firefox ESR default profile cleanup:** Replaced empty `/etc/skel/.mozilla/firefox/default-esr/.keep` with a valid `prefs.js` (`0644`).

### Added
- **Kali-style Categorized Applications Menu:** Merged `black-devin.menu` into XFCE Whisker Menu with 7 numbered top-level categories (`01 - Development & IDEs` through `07 - Black Devin Control & Auth`), 7 `.directory` descriptors, 31 `bd-*.desktop` launchers, and improved Whisker Menu dimensions (`600x620`, unsorted numbered order).
- **VM Guest Display & Integration:** Installed `open-vm-tools-desktop`, `spice-vdagent`, and `qemu-guest-agent`.
- **Proactive Low-Disk Warning:** Added a red `⚠ DISK XX%` alert in `black-devin-panel-status` whenever root `/` reaches ≥90% usage, plus free-space readout in the tooltip and click dialog.

## [1.6.2] - 2026-12-24

Calamares `libpam-tmpdir` (`TMPDIR=/tmp/user/0`) chroot isolation fix and end-to-end installer hardening.

### Fixed
- **`grub-pc.postinst` `mktemp` crash (`TMPDIR=/tmp/user/0`):** `libpam-tmpdir` set `TMPDIR=/tmp/user/0` for `root`, which Calamares leaked into chroot subprocesses where `/tmp/user/0` does not exist. Sanitized `TMPDIR`/`TMP`/`TEMP`/`TEMPDIR=/tmp` across `install-black-devin`, the `app.py` fallback launcher, `black-devin-bootloader-config`, and `black-devin-postinstall`, and guaranteed `${ROOT}/tmp` exists with mode `1777`.
- **Chroot interactive/needrestart suppression:** Exported `DEBIAN_FRONTEND=noninteractive`, `NEEDRESTART_SUSPEND=1`, `NEEDRESTART_MODE=l`, and `APT_LISTCHANGES_FRONTEND=none` across the launcher and all `chroot` invocations so `needrestart`, `debconf`, and `apt-listchanges` never stall or scan host `/proc` during installs.
- **`grub-pc` noninteractive BIOS preseed:** Preseeded `grub-pc grub-pc/install_devices_empty boolean true` inside `$ROOT` on Legacy BIOS installs so `grub-pc.postinst` never aborts before Calamares's `bootloader` step runs `grub-install`.
- **Offline APT `Translation-en` noise:** Added `-o "Acquire::Languages=none"` to offline `apt-get update` in `black-devin-bootloader-config`.
- **Direct Calamares bypass & fallback depth:** Removed stock `/usr/share/applications/calamares.desktop` in `0100-custom-setup.hook.chroot`, cleaned stale `debian-live-media.list` in `black-devin-postinstall`, and increased fallback `calamares-root-*` search depth from `-maxdepth 1` to `-maxdepth 3`.
- **Resilient Rust toolchain install & local cache:** Hardened `0300-languages-rust-go.hook.chroot` with `RUSTUP_USE_CURL=1`, `RUSTUP_DOWNLOAD_TIMEOUT=180`, 3-attempt retry with `rsproxy.cn` fallback when `static.rust-lang.org` stalls, and reusable local `cache/black-devin-toolchains/rust.tar.gz` staging/saving in `build.sh`.

## [1.6.1] - 2026-12-24

Calamares 3.3 disk installer hotfix (`${ROOT}` placeholder expansion, resilient mountpoint auto-detection, and safe `try_remove` package cleanup).

### Fixed
- **Calamares 3.3 `shellprocess` `@@ROOT@@` failure:** Replaced removed Calamares 3.2 `@@ROOT@@` placeholder with `${ROOT}` in `shellprocess_bootloader_setup.conf` and `shellprocess_postinstall.conf` so `black-devin-bootloader-config` and `black-devin-postinstall` receive the real target root path during disk installation.
- **Resilient target-root resolution:** Added trailing-slash normalization and fallback auto-detection of the active `/tmp/calamares-root-*` mountpoint (via the mount table `/proc` entry and `/tmp` scan) in `black-devin-bootloader-config` and `black-devin-postinstall`.
- **Calamares `packages.conf` offline removal failure:** Switched `operations` from `remove` to `try_remove` and dropped non-installed `live-task-localisation` and `live-task-recommended` entries to prevent `apt-get` exit code `100` failures during offline installs.

## [1.6.0] - 2026-12-24

OOBE persistence safeguards, NTP/TLS clock sync & resilient toolchain runner, top-bar genmon status pill fix, and industrial OS process/memory/I/O optimization.

### Fixed
- **HTTPS/Flathub `[60] SSL peer certificate` failure:** Installed and enabled `systemd-timesyncd` so clocks sync automatically before HTTPS/Flathub/APT calls.
- **First-login `Black Devin Toolchain Setup` abort & UX:** Rewrote `black-devin-setup` to sync NTP, run `apt-get update` once, retry Flathub once, detect pre-installed system toolchains (`/opt/rust`, `/usr/local/go`, `/usr/local/bin/ghidraRun`), and continue past any single failed module; replaced `--hold` terminal invocation with a clean wrapper that auto-closes on success.
- **OOBE Persistence Safeguard:** Added `os.sync()` before LightDM handoff, boot-time `black-devin-oobe-cleanup.service` (removes any lingering first-boot drop-ins & ensures `bd-oobe` stays locked whenever `/var/lib/black-devin/oobe-complete` exists), and clear **RAM-ONLY / LIVE RAM** notices on OOBE Steps 1 & 9 when booted from a non-persistent Live ISO.
- **Top-Bar `(genmon)XXX` Bug:** Added `genmon-6.rc` under `/etc/skel/.config/xfce4/panel/` and `/etc/xdg/xfce4/panel/` so XFCE 4.20 renders the clickable **`● DAILY` / `● LAB` / `● TOR`** glass status pill immediately.

### Added / Optimized
- **Industrial OS Process, Memory, I/O & Boot Tuning:**
  - `sysctl.d/99-black-devin-perf.conf` (`vm.swappiness=100`, `page-cluster=0` for ZRAM, `vfs_cache_pressure=50`, `dirty_background_ratio=5`, `dirty_ratio=15`, `kernel.sched_autogroup_enabled=1`).
  - `earlyoom` with IDE/desktop protection (`--avoid` desktop/DM, `--prefer` heavy tabs/compilers) to prevent total UI freezes under memory pressure.
  - `udev/rules.d/60-black-devin-iosched.rules` (`none` for NVMe, `mq-deadline` for SSD, `bfq` for HDD).
  - Bounded `journald` (`SystemMaxUse=200M`, `MaxRetentionSec=14day`) and fast systemd timeouts (`15s` start / `10s` stop / `1048576` `NOFILE`).
  - Switched KVM (`libvirtd`/`virtlockd`/`virtlogd`) to **on-demand socket activation** and disabled unnecessary datacenter/legacy services (`open-iscsi`, `iscsid.socket`, `nvmefc-boot-connections`, `nvmf-autoconnect`, `ModemManager`, `openvpn`, `NetworkManager-wait-online`, `networking`).

## [1.5.0] - 2026-12-24

Phase 1 Full Dev, IDE, Reverse Engineering, Defensive Testing & Isolated Android AVD + Frida QA Lab release (`zstd` SquashFS).

### Added
- **Fast `zstd` SquashFS Compression** (`--chroot-squashfs-compression-type zstd --chroot-squashfs-compression-level 12` in `configure.sh`).
- **Official Microsoft Debian 13 (`trixie`) Repositories & Non-Interactive Preseeds:**
  - `code`, `code-insiders`, and `dotnet-sdk-8.0` with dearmored Microsoft RSA-2048 signing keys (`config/archives/`) and debconf preseeds (zero Kali repos added).
- **5 Modular Dev/IDE/Runtime/RE/Observability Package Lists (`76/76` verified in Debian 13 `trixie` + MS repos):**
  - C/C++, Java 21 (`openjdk-21-jdk`, `maven`, `gradle`), Python, `.NET 8`, `adb`/`fastboot`, VS Code + Insiders, Podman/Distrobox/KVM, `radare2`/`gdb-multiarch`/`binwalk`/`yara`/`patchelf`/`qemu-user*`, `nftables`/`apparmor`/`auditd`/`lynis`/`bpftrace`/`tshark`.
- **Automated Toolchain, RE & Mobile QA Hooks:**
  - `0300-languages-rust-go.hook.chroot`: system-wide Rust (`/opt/rust` w/ `clippy`, `rustfmt`, `rust-analyzer`), latest Go (`/usr/local/go`), `/etc/profile.d/rust-go.sh`.
  - `0310-android-studio.hook.chroot`: pre-installs official Android SDK `commandlinetools-linux_latest.zip` (`/opt/android-sdk/cmdline-tools/latest`), `/etc/profile.d/android-sdk.sh`, `kvm` default group, offline Android Studio extraction when `assets/android-studio-*.tar.gz` is staged (or `BUNDLE_ANDROID_STUDIO=1`), and resumable `install-android-studio --download` updater.
  - `0320-re-and-testing-tools.hook.chroot`: Ghidra, JADX, Apktool, `/opt/adlab/venv-tools` (`frida-tools`, `bandit`, `semgrep`, `locust`), `gitleaks`, `trivy`, and GEF (`/opt/gef/gef.py`).
  - `0330-adlab-hardening.hook.chroot`: rootless Podman `/etc/subuid` & `/etc/subgid` + UFW-compatible `black-devin-adlab-isolation.service` (`table inet black_devin_adlab_egress` blocking `10.99.0.0/24` outbound forwarding).
- **Isolated Android AVD + Frida Mobile QA Lab (`adlab-avd` / `adlab android`):**
  - KVM-accelerated AVD creation (`status`, `init`, `start` with loopback DNS `-dns-server 127.0.0.1`, and `frida-setup` deploying matching `frida-server` bound to `127.0.0.1:27042`).
- **Forensic Boot Mode (`noswap noautomount`)**, **Plane 2 Demo Target** (`/opt/adlab/demo-target`), `inotify` watcher limits (`524288`), and unified defensive **`adlab` CLI** (`status`, `init-net`, `demo-up`, `up`, `test`, `capture`, `audit`, `android`, `reset`).

## [1.4.0] - 2026-12-24

Industrial production hardening (CIS Workstation + KSPP), audit defect closure, Secure Boot & graphical OOBE E2E verification, and automated release workflow.

### Added
- **CIS Workstation + KSPP Hardening Baseline:**
  - Extended `sysctl` hardening (`kernel.dmesg_restrict=1`, `kexec_load_disabled=1`, `perf_event_paranoid=2`, `sysrq=0`, `fs.protected_fifos=2`, `fs.protected_regular=2`, `tcp_rfc1337=1`, `log_martians=1`, `bpf_jit_harden=2`, `dev.tty.ldisc_autoload=0`, `vm.mmap_rnd_bits=32`, `vm.mmap_rnd_compat_bits=16`).
  - Kernel boot hardening flags on both Live and installed GRUB (`init_on_alloc=1`, `slab_nomerge`, `pti=on`, `vsyscall=none`, `randomize_kstack_offset=on`).
  - Kernel module attack-surface reduction (`99-black-devin-hardening.conf`: blacklists `dccp`, `sctp`, `rds`, `tipc`, `cramfs`, `freevxfs`, `jffs2`, `hfs`, `hfsplus`, `udf`, and FireWire DMA modules).
  - Core dump disabling (`limits.d/99-black-devin-hardening.conf` + `systemd/coredump.conf.d/10-black-devin.conf`).
  - Defense-in-depth `sshd` drop-in (`99-black-devin-hardening.conf`) and expanded non-locked `auditd` rules (PAM, Polkit, LightDM, cron, systemd, `sudo`/`su` exec, UFW/AppArmor/sysctl/modprobe, GRUB, and login logs).
  - Built-in CIS/KSPP baseline scorecard inside `black-devin-ctl audit`.
- **Industrial E2E QA & Release Automation:**
  - `test-iso.sh smoke` now runs **8 checks** including automated **UEFI Secure Boot** (`OVMF_CODE_4M.ms.fd`) and ISO GRUB hardening cmdline verification.
  - Added `test-iso.sh smoke-gui` to verify headless `graphical.target` + LightDM + pre-desktop OOBE kiosk rendering (`oobe-gui.ppm`).
  - Added `.github/workflows/release.yml` to verify tag/`VERSION` parity, run OOBE self-tests, and publish versioned `black-devin-base_*.deb` + `SHA256SUMS` on GitHub Releases.

### Fixed
- Fixed `gparted` & `timeshift-gtk` `SETENV:` sudoers authorization during isolated `--first-boot` OOBE.
- Replaced `sed` loop on `/etc/login.defs` with idempotent Python updater (eliminates duplicate `PASS_MIN_DAYS` line).
- Added `-dirty` git commit detection in `build.sh` and removed hardcoded `WIN_USER` default (auto-derives WSL path or uses optional `EXPORT_DIR`).

## [1.3.0] - 2026-12-24

True pre-desktop First-Boot OOBE kiosk & seamless owner-account handoff (Windows 11 / Ubuntu OEM architecture).

### Added
- **Isolated Pre-Desktop OOBE Kiosk Session:**
  - Dedicated hidden system user `bd-oobe` (`UID < 1000`, invisible in `slick-greeter`) running `/usr/share/xsessions/black-devin-oobe.desktop` + `black-devin-oobe-session` (`xfwm4 --compositor=off` + fullscreen `black-devin-oobe --first-boot` — zero default Debian desktop/panel/dock behind the wizard).
  - Live-config hook (`9992-black-devin-oobe`) arms the kiosk session on fresh live boots (stripping `0100-lightdm` overrides in `/etc/lightdm/lightdm.conf`) and scopes temporary Wi-Fi/OOBE-apply/Calamares/GParted/power permissions strictly to `bd-oobe`.
  - Required **Create Your Account** step (Full Name with live username suggestion, Username, Hostname, Password enforcing `pwquality` `minlen=12, minclass=3`, and RBAC Privilege Tier defaulting to Tier 1 Admin).
  - Clean **Power Controls** (`Restart` / `Shut Down`) in the kiosk header bar and close-guard loop so users cannot accidentally exit to a blank screen.
- **Seamless One-Shot Handoff & Account Cleanup:**
  - `black-devin-oobe-apply` provisions the owner's personal account & hostname, removes the default live Debian `user` and passwordless `/etc/sudoers.d/live`, stages one-shot first-login theme/dock/compositor/`black-devin-setup` preferences, permanently locks/expires `bd-oobe` (`/usr/sbin/nologin`), deletes temporary first-boot sudoers/Polkit rules, and restarts LightDM straight into the owner's new desktop.
  - `black-devin-oobe-handoff-cleanup` (`session-setup-script`) immediately removes the one-shot autologin drop-in so every subsequent boot/logout shows `slick-greeter` with **only the owner's account**.
- **Calamares OEM Disk Installer Flow:**
  - Calamares now runs purely as a disk/LUKS/Btrfs partitioner & OS installer (`welcome` → `partition` → `summary` → `finished`); `black-devin-postinstall` arms the pre-desktop OOBE kiosk so freshly installed disks launch straight into the 9-step onboarding wizard on first boot.

## [1.2.0] - 2026-12-24

Ubuntu 24.04 + Windows-11-grade First-Boot Out-Of-Box Experience (OOBE) onboarding wizard.

### Added
- **First-Boot OOBE Wizard (`black-devin-oobe`):**
  - Native **Python 3 + GTK4 + Libadwaita (`Adw 1.7`)** 9-step onboarding wizard styled in Black Devin's dark-slate/cyan glassmorphic theme (`Orchis-Dark` palette, Cairo GSK renderer fallback for VMs without DRI render nodes).
  - Automatically runs on first graphical login via `/etc/xdg/autostart/black-devin-oobe.desktop` (tracks completion in `~/.config/black-devin/oobe-done`); re-launchable anytime via **Black Devin Setup Wizard** menu entry or `black-devin-ctl oobe [--reset]`.
  - Complete end-to-end onboarding flow inspired by Ubuntu 24.04 (`ubuntu-desktop-provision`) & Windows 11 OOBE:
    1. **Welcome & Live/Install Choice** — System telemetry card (CPU, RAM, UEFI/BIOS, kernel) + prominent **Install to Disk (Calamares)** CTA when booted Live.
    2. **Region, Keyboard & Time** — Locale picker, keyboard layout selector with live test entry box (`setxkbmap`), searchable timezone dropdown, and NTP toggle.
    3. **Network, Wi-Fi & DNS Privacy** — Live `nmcli` device status, async Wi-Fi scanner with passphrase dialog, connectivity test, MAC randomization toggle, and DNS-over-TLS (`opportunistic|yes|no`).
    4. **Storage, Disks & Snapshots** — Live `lsblk` drive & mount inventory, ZRAM swap & `fstrim.timer` status, Timeshift readiness + baseline snapshot toggle, and GParted launcher.
    5. **Security Posture & Mode** — Live AppArmor/UFW/auditd badges, `daily|lab|tor` mode selector, `unattended-upgrades`, Avahi mDNS, and KVM `lab-isolated` autostart toggles.
    6. **Account, RBAC Tiers & MFA** — Current tier badge, one-click terminal launchers for TOTP 2FA, FIDO2/YubiKey, and password change, plus optional new RBAC user creation with live `pwquality` validation.
    7. **Appearance & Shell** — Live preview theme selector (`Orchis-Dark-Compact`, `Orchis-Dark`, `Arc-Dark`), floating dock autohide mode, `picom` compositor toggle, and default shell (`Bash` / `Zsh` + Starship).
    8. **Dev & Cyber Apps** — Categorized checkboxes backed by `black-devin-setup` (pre-detects installed modules, launches guided terminal installer on finish).
    9. **Review & Finish** — Full summary, essential shortcuts cheat sheet, and single-prompt privileged apply.
- **Single-Prompt Polkit Helper (`black-devin-oobe-apply` + `org.blackdevin.oobe.policy`):**
  - Strictly validates all JSON fields via regexes/allowlists (zero `shell=True`, `chpasswd` via stdin, path traversal protection) so users authenticate once instead of seeing multiple prompts.

### Fixed
- Baked in the M5 post-build fixes: single clean `pam_wheel.so group=sudo` line in `/etc/pam.d/su`, `--system` GIDs for `bd-admin`/`bd-operator`/`bd-standard`, and real `GIT_COMMIT` metadata in `/etc/black-devin-release`.

## [1.1.0] - 2026-12-24

Furious Windows-11-class glassmorphic UI & Enterprise 4-Tier Authentication upgrade.

### Added
- **Furious Glassmorphic Desktop UI:**
  - Frosted `slick-greeter` login screen (`Orchis-Dark-Compact`, `Papirus-Dark`, `breeze_cursors`, `Inter 10`).
  - Dual-bar Windows-11 / Cyber Workstation XFCE 4.20 layout: translucent top glass status bar with live clickable security mode pill (`[DAILY]` / `[LAB]` / `[TOR]` via `genmon`), live CPU/RAM monitor, centered clock, plus a centered floating rounded glass bottom dock with pinned Dev/Cyber apps.
  - `picom` compositor (`xrender` backend for universal VM + GPU safety, shadows, fades, 10px rounded corners).
  - Rofi Spotlight command palette (`Super + Space`), Windows-key menu tap (`xcape`), Windows-11 window snapping (`Super + Left/Right/Up/Down/D/L/E/T/Shift+S`), and `starship` prompt across both Bash and Zsh (with autosuggestions & syntax highlighting).
- **Enterprise 4-Tier Authentication & Privilege System:**
  - RBAC tier groups: **Tier 1 (`bd-admin` / `sudo`)**, **Tier 2 (`bd-operator` scoped sudo)**, **Tier 3 (`bd-standard` no `su`/`sudo`)**.
  - Windows-UAC-style Polkit rules (`50-black-devin-tiers.rules`) enforcing non-cached `AUTH_ADMIN` prompts on sensitive GUI actions.
  - Hardened `sudo` policy (`use_pty`, `passwd_tries=3`, `timestamp_timeout=5`, full I/O session logging to `/var/log/sudo.log` & `/var/log/sudo-io/`, authorization banner).
  - `pam_faillock` brute-force lockout (5 attempts / 15 min) via Debian `pam-auth-update` profiles, `libpam-pwquality` (`minlen=12`, `minclass=3`), `pam_wheel` `su` restriction, `libpam-tmpdir`, `umask 027`, and hardened `/etc/login.defs` (`YESCRYPT`).
  - Ready-to-enroll **TOTP** (`libpam-google-authenticator`) & **FIDO2/YubiKey** (`libpam-u2f`) MFA via `black-devin-ctl auth` and RBAC user creation via `black-devin-ctl user`.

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
