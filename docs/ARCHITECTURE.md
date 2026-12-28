# Black Devin Architecture Reference

This document describes the internal engineering architecture of **Black Devin `v2.2.0`** — built on **Debian 13 (`trixie`, `amd64`)**, **Linux 6.12 LTS**, **XFCE 4.20**, **Calamares 3.3**, and Debian `live-build`.

---

## 1. 3-Plane Isolation Architecture

Black Devin separates daily work, lab targets, and untrusted workloads into three distinct planes:

```mermaid
flowchart TB
    subgraph P1["Plane 1 — Hardened Host OS (Debian 13 trixie)"]
        H["XFCE 4.20 • AppArmor • UFW • auditd<br/>/proc hidepid • /dev/shm noexec • Zero Telemetry<br/>Zero exim4 MTA • Zero geoclue-2.0"]
    end
    subgraph P2["Plane 2 — Air-Gapped Lab Bridge (10.99.0.0/24)"]
        N["nftables table inet black_devin_adlab_egress<br/>Drops ALL traffic leaving 10.99.0.0/24 externally<br/>(coexists cleanly with UFW)"]
        D["Demo Target / User Apps<br/>(adlab demo-up / adlab up)"]
        KVM["KVM lab-isolated Network & Multi-Arch QEMU<br/>(arm / aarch64 / mips / riscv64 + swtpm vTPM 2.0)"]
    end
    subgraph P3["Plane 3 — Disposable Rootless Sandboxes"]
        C["Podman / Distrobox Containers<br/>(black-devin-ctl lab create --image kali --isolated)"]
        AVD["Isolated Android AVD + Frida Lab<br/>(adlab-avd)"]
    end
    H --> N
    N --> D
    N --> KVM
    H --> C
    H --> AVD
```

- **Host OS (`Plane 1`)** keeps heavy/risky offensive daemons out of boot (`opensnitch`, `usbguard`, `clamav`, `suricata`, `arpwatch`, `tor`, `avahi` are disabled by default) and enforces default-deny incoming UFW + strict kernel/mount hardening.
- **Lab Network (`Plane 2`)** uses a dedicated `nftables` table (`inet black_devin_adlab_egress`) loaded by `black-devin-adlab-isolation.service` that drops forwarded packets originating from `10.99.0.0/24` destined outside the lab subnet.
- **Sandboxes (`Plane 3`)** run rootless Podman/Distrobox containers (including `--network=none` air-gapped triage boxes or isolated Kali containers) without polluting the Debian 13 host APT state.

---

## 2. First-Boot OOBE Kiosk & One-Shot Handoff Lifecycle

Fresh boots (both Live ISO and Calamares-installed disk) launch directly into an isolated fullscreen 9-step setup wizard (`black-devin-oobe`) before any default user desktop appears:

```mermaid
sequenceDiagram
    participant LDM as LightDM
    participant OOBE as bd-oobe Kiosk (UID < 1000)
    participant APP as black-devin-oobe-apply (root)
    participant PROV as black-devin-provision.service
    participant DESK as Owner XFCE 4.20 Desktop

    LDM->>OOBE: Autologin hidden bd-oobe session (99-black-devin-oobe.conf)
    OOBE->>OOBE: User completes 9 steps (Locale, Net/Privacy, Storage, Mode, Account, Theme, Apps, Summary)
    OOBE->>APP: Validated JSON payload (strict allowlist/regex, no shell=True)
    APP->>APP: Create owner account + RBAC tier, remove live 'user' & NOPASSWD sudo
    APP->>APP: Save /var/lib/black-devin/software-profile.json + lock bd-oobe permanently
    APP->>PROV: Enable & trigger --no-block root provisioning (zero password prompt)
    APP->>LDM: Arm one-shot autologin handoff + restart lightdm.service
    LDM->>DESK: Launch owner's personalized desktop + non-privileged live log watcher
    DESK->>DESK: black-devin-oobe-handoff-cleanup removes 99-black-devin-oobe.conf
```

- **Fail-safe safeguard:** `black-devin-oobe-cleanup.service` runs on subsequent boots whenever `/var/lib/black-devin/oobe-complete` exists, guaranteeing the setup wizard never loops.
- **Zero-password background provisioning:** Closing the progress log terminal never interrupts `black-devin-provision.service`.

---

## 3. Declarative Software Profile & Upgrade Reconciliation

Instead of bloating the base ISO to 9–10 GB, optional heavy suites live in `black-devin-setup` (**26 modules**) and are tracked declaratively in `/var/lib/black-devin/software-profile.json`:

```json
{
  "preset": "developer",
  "owner": "pradeep",
  "desired_modules": ["docker", "vscodium", "bruno"],
  "updated_at": "2026-12-26T10:00:00+00:00"
}
```

- **Presets (`5`):** `minimal`, `developer`, `cyber-pro`, `full-workstation`, `custom`.
- **Offline resilience:** If offline or an upstream mirror fails during initial setup, `black-devin-provision` logs to `/var/log/black-devin-provision.log`, exits `0` (**zero `[FAILED]` systemd units**), and leaves unfinished modules automatically detected as **pending**.
- **Manual installs stay synced:** Running `sudo black-devin-setup <mod>` automatically records `<mod>` into `desired_modules`.
- **Upgrade reconciliation:** Running `sudo black-devin-ctl upgrade --full`:
  1. Checks GitHub Releases, verifies `SHA256SUMS` (and **`SHA256SUMS.minisig`** when a public key is trusted at `/etc/black-devin/release-signing.pub`, or strictly enforced via `--require-sig`).
  2. Installs the new `black-devin-base_*.deb` in-place (preserving `/home`, owner account, and OOBE completion state).
  3. Runs `black-devin-ctl sync-tools` to pull newly added core APT/venv packages (disabling opt-in daemons immediately).
  4. Runs `/usr/local/sbin/black-devin-provision` to install any pending or newly added preset modules.
  5. Runs `flatpak update -y` for any installed Flatpak applications.

---

## 4. Build Pipeline & Chroot Hook Execution Order

```mermaid
flowchart LR
    T["config/toolchains.lock<br/>(13 SHA256-locked archives)"] --> B["build.sh<br/>(ext4 staging + cache/)"]
    C["configure.sh<br/>(PROFILE / DESKTOP / DIST)"] --> B
    D["scripts/build-deb.sh<br/>(black-devin-base_*.deb)"] --> B
    B --> H["live-build Chroot Hooks<br/>0100 -> 0290 -> 0300 -> 0310 -> 0320 -> 0330"]
    H --> I["Hybrid BIOS + UEFI ISO<br/>(zstd-9 SquashFS)"]
    I --> S["Artifacts:<br/>SHA256 + Packages + CycloneDX 1.5 SBOM"]
```

| Hook | Responsibility |
| --- | --- |
| `0100-custom-setup.hook.chroot` | Branding, RBAC tiers, `bd-oobe` account, PAM/sudo hardening, `proc` group, `chkrootkit`/`rkhunter`/`redshift-gtk` (`--no-install-recommends`), `exim4*` purge, Bluetooth `AutoEnable=false`, UFW defaults, offline Calamares pool |
| `0290-microsoft-packages.hook.chroot` | Official Microsoft Debian 13 repos (`code`, `dotnet-sdk-8.0`; `code-insiders` opt-in via `vscode-insiders`) with separate keyrings & non-interactive debconf preseed |
| `0300-languages-rust-go.hook.chroot` | System-wide Rust (`/opt/rust`, cached) & SHA256-locked Go (`/usr/local/go`), `uv`, and `mise` + `/etc/profile.d/rust-go.sh` |
| `0310-android-studio.hook.chroot` | SHA256-locked Android CLI SDK + optional bundled Android Studio tarball + `/usr/local/bin/install-android-studio` |
| `0320-re-and-testing-tools.hook.chroot` | Ghidra 12.2 (JDK 25 override), JADX, Apktool, `radare2`, GEF, Offline CyberChef `11.7.0`, `gitleaks`, `trivy`, pinned `/opt/adlab/venv-tools` (`config/pip-tools.requirements.txt`) with fail-fast checks |
| `0330-adlab-hardening.hook.chroot` | Enables `nftables`, `apparmor`, `auditd`, `black-devin-adlab-isolation.service`, and rootless Podman `/etc/subuid` + `/etc/subgid` ranges |

### Package Lists (`config/package-lists/`)
- `custom.list.chroot` — Core OS, privacy, backups (`borgbackup`, `vorta`, `restic`), `opensnitch`, `sirikali`, `onionshare`, `minisign`, `systemd-cryptsetup`, `tpm2-tools`, `mokutil`, `xclip`, `rfkill`, `libnotify-bin`, VM guest tools, auditing
- `dev-languages.list.chroot` — C/C++, Java 21 & 25, Python, Node.js, Git/GitHub (`gh`, `lazygit`), DB clients, embedded (`openocd`, `picocom`), `adb`/`fastboot`
- `dev-testing.list.chroot` — `afl++`, `bats`, `pytest-*`, `hyperfine`, `wrk`, `siege`, `iperf3`, `stress-ng`, `cppcheck`, `clang-tidy`, `clang-format`, `shfmt`, `mypy`, `flake8`, `lcov`, `gcovr`, `zzuf`, `ab`, `mariadb-client`, `mycli`, `buildah`, `zoxide`, `ncdu`
- `ides-desktop.list.chroot` — `gvfs`, `xfce4-terminal`, `flameshot`, `evince`, `ristretto`, `mpv`, `xarchiver`, `blueman`, `arandr`, `gnome-software`, `gnome-software-plugin-flatpak`, `libspa-0.2-bluetooth`, `ffmpeg`, `cups`, `system-config-printer`
- `lab-runtime.list.chroot` — `podman`, `distrobox`, `qemu-kvm`, `libvirt`, `virt-manager`, `qemu-system-arm`, `qemu-system-mips`, `qemu-system-misc`, `swtpm`, `swtpm-tools`
- `office-docs.list.chroot` — LibreOffice (`writer`, `calc`, `impress`, `gtk3`), `pdfarranger`, `qpdf`, `poppler-utils`, `xournalpp`, `cherrytree`, `pandoc`, `tesseract-ocr`, `ocrmypdf`, `graphviz`
- `reverse-engineering.list.chroot` — `gdb`, `gdb-multiarch`, `binutils-multiarch`, `qemu-user-static`, `patchelf`, `binwalk`, `strace`, `ltrace`, `exiftool`, `yara`
- `security-observability.list.chroot` — `nftables`, `apparmor`, `auditd`, `lynis`, `bpftrace`, `tshark`, `testssl.sh`, `termshark`, `tcpflow`, `scapy`, `dnsrecon`, `fierce`, `dc3dd`, `testdisk`, `clamav`, `suricata`, `usbguard`
- `dfir-osint.list.chroot` — `sherlock`, `sublist3r`, `recon-ng`, `mediainfo`, `ewf-tools`, `afflib-tools`, `guymager`, `scalpel`, `hashdeep`, `ssdeep`, `reglookup`, `libhivex-bin`, `chntpw`, `pff-tools`, `pst-utils`, `dislocker`, `readpe`, `vbindiff`, `wxhexeditor`, `extundelete`, `ext4magic`, `wafw00f`, `smbclient`, `ldap-utils`, `hping3`, `netdiscover`

---

## 5. Runtime Mount & Service Hardening

- **`black-devin-mount-hardening.service` → `black-devin-mount-harden`:**
  - `/dev/shm` → `remount,nodev,nosuid,noexec`
  - standalone `/tmp` → `remount,nodev,nosuid`
  - `/proc` → `remount,hidepid=invisible,gid=proc` (`polkitd`, `systemd-logind`, `lightdm`, and `bd-oobe` are members of `proc` via drop-ins and group membership)
- **`black-devin-aide-init.service`:** Initializes `/var/lib/aide/aide.db` automatically on installed systems only (skipped on Live ISO).
- **`/etc/logrotate.d/black-devin-sudo-io`:** Weekly rotation of `/var/log/sudo.log` (keep 4) and 14-day pruning of `/var/log/sudo-io/`.
- **`/etc/bluetooth/main.conf`:** `AutoEnable=false` applied post-unpack (no `bluez` package conflict).
