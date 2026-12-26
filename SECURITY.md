# Security Policy

## Security & Privacy Architecture (`v2.0.0`)

**Black Devin** is engineered with defense-in-depth defaults and strict user sovereignty while preserving full root/kernel control on demand via `sudo`:

- **Privilege Boundary (4-Tier RBAC + UAC):**
  - Live sessions restrict passwordless `sudo` strictly to Debian `live-config` (`/etc/sudoers.d/live`), which is deleted automatically when First-Boot OOBE completes.
  - Installed systems enforce **Tier 1 (`bd-admin`/`sudo`)**, scoped **Tier 2 (`bd-operator`)**, and **Tier 3 (`bd-standard`)** with `pam_wheel` restricting `su`.
  - `sudo` enforces `use_pty`, `passwd_tries=3`, `timestamp_timeout=5`, and session I/O logging (`/var/log/sudo.log`, `/var/log/sudo-io/` rotated weekly with 14-day I/O pruning via `/etc/logrotate.d/black-devin-sudo-io`).
  - Windows-UAC-style Polkit rules enforce non-cached `AUTH_ADMIN` prompts for sensitive actions.
- **Authentication Hardening & MFA:** `pam_faillock` (5 failures / 15m lockout), `libpam-pwquality` (`minlen=12, minclass=3`), `YESCRYPT`, `UMASK 027`, password aging (`PASS_MAX_DAYS=365`, `PASS_MIN_DAYS=1`, `PASS_WARN_AGE=14`), `SHA_CRYPT_{MIN,MAX}_ROUNDS`, plus **TOTP** and **FIDO2/YubiKey** MFA enrollment via `sudo black-devin-ctl auth enable-totp|enable-fido2 <user>`.
- **Zero-Telemetry Sovereignty (P0):**
  - System-wide opt-out env (`/etc/environment.d/60-black-devin-privacy.conf`): `DO_NOT_TRACK=1`, `DOTNET_CLI_TELEMETRY_OPTOUT=1`, `GOTELEMETRY=off`, `GOTOOLCHAIN=local`, `SEMGREP_SEND_METRICS=off`, `TRIVY_DISABLE_TELEMETRY=true`, `NEXT_TELEMETRY_DISABLED=1`, `POWERSHELL_TELEMETRY_OPTOUT=1`, `HOMEBREW_NO_ANALYTICS=1`, `SAM_CLI_TELEMETRY=0`.
  - User-editable VS Code / Insiders default `settings.json` with `"telemetry.telemetryLevel": "off"` and experiments disabled.
- **Network, Browser & Radio Privacy:**
  - Default-deny incoming UFW firewall, `systemd-resolved` DNS-over-TLS (`opportunistic`, Quad9 fallback, no LLMNR/mDNS), MAC randomization, IPv6 privacy extensions, DHCP hostname broadcasting disabled (`ipv4/ipv6.dhcp-send-hostname=false`), NetworkManager connectivity pings disabled.
  - Hardened Firefox ESR policies: telemetry/studies/Pocket/SearchSuggest/NetworkPrediction disabled, WebRTC local-IP protection, Total Cookie Protection default, user-choice Sync, and user-removable uBlock Origin.
  - Opt-in daemons (`avahi`, `tor`, `opensnitch`, `usbguard`, `clamav`, `suricata`, `arpwatch`) stay disabled at boot; Bluetooth defaults to `AutoEnable=false`.
- **Zero Unintended Attack Surface:**
  - **Zero `exim4` MTA** (purged cleanly after `cron` Recommends) and **zero `geoclue-2.0`** (`chkrootkit`, `rkhunter`, and `redshift-gtk` installed with `--no-install-recommends`).
- **Kernel, DMA, Mount & File Integrity Hardening (CIS + KSPP):**
  - Boot flags: `apparmor=1 security=apparmor init_on_alloc=1 init_on_free=1 slab_nomerge pti=on vsyscall=none randomize_kstack_offset=on intel_iommu=on amd_iommu=on iommu=pt`.
  - `sysctl` hardening (`kptr_restrict=2`, `dmesg_restrict=1`, `kexec_load_disabled=1`, `unprivileged_bpf_disabled=1`, `bpf_jit_harden=2`, `yama.ptrace_scope=1`, `perf_event_paranoid=2`, `fs.protected_fifos=2`, `fs.protected_regular=2`, `fs.suid_dumpable=0`, `dev.tty.ldisc_autoload=0`, `vm.mmap_rnd_bits=32`, `tcp_rfc1337=1`, `tcp_timestamps=0`, `tcp_syncookies=1`, `log_martians=1`).
  - Blacklisted legacy FS/protocol modules + **FireWire & Thunderbolt** DMA mitigations (`modprobe.d/99-black-devin-hardening.conf`).
  - Safe runtime mount hardening (`black-devin-mount-hardening.service`): `/dev/shm` `nodev,nosuid,noexec`, standalone `/tmp` `nodev,nosuid`, and `/proc` `hidepid=invisible,gid=proc` (with `polkitd`/`systemd-logind`/`lightdm`/`bd-oobe` `proc` group membership).
  - Automatic AIDE baseline initialization on installed disks (`black-devin-aide-init.service`).
- **Sovereignty & Isolation Controls:** `mode airgap`, `vpn-killswitch`, safe `usbguard-init`, `hardware-privacy` (cam/mic), `privacy-audit`, `black-devin-panic` (`Super + Shift + L`), rootless Podman/Distrobox `--network=none` sandboxes, `nftables` egress blocking on `10.99.0.0/24`, and separated `firefox-lab` proxy profile.
- **Supply Chain Integrity:** **11 SHA256-locked upstream toolchain archives** (`config/toolchains.lock`), CycloneDX 1.5 SBOM (`3,207` components), portable SHA256 manifests, and **Minisign cryptographic release signing** (`black-devin-ctl signing-key` / `upgrade --require-sig`).

## Supported Versions

| Version | Base OS | Status |
| --- | --- | --- |
| `2.x` | Debian 13 (`trixie`) | **Active** (primary supported release line) |
| `1.x` | Debian 13 (`trixie`) | Security maintenance (upgrade in-place via `sudo black-devin-ctl upgrade --full`) |

## Reporting a Vulnerability

Please do **not** open public GitHub issues for sensitive security vulnerabilities.

1. Use **[GitHub Private Vulnerability Reporting](https://github.com/PradeepSelvi/Black-Devin-/security/advisories/new)** (`Security` tab → `Report a vulnerability`).
2. Include the version (`cat /etc/black-devin-release`), build profile (`core`/`dev`/`cyber`/`full`), reproduction steps, and potential impact.
3. Please allow reasonable time for triage and a coordinated fix before public disclosure.

## Verifying Build Artifacts

Every release build outputs:
- `live-image-amd64.hybrid.iso.sha256` (`sha256sum -c live-image-amd64.hybrid.iso.sha256`)
- `live-image-amd64.hybrid.iso.packages.txt` (complete installed package manifest)
- `live-image-amd64.hybrid.iso.sbom.cdx.json` (CycloneDX 1.5 JSON SBOM)
- `live-image-amd64.hybrid.iso.sha256.asc` (optional detached GPG signature when built with `GPG_KEY_ID=...`)

GitHub `black-devin-base_*.deb` releases support SHA256 + **Minisign** signature verification (`SHA256SUMS.minisig`) when `MINISIGN_SECRET_KEY` is configured:

```bash
minisign -V -p /etc/black-devin/release-signing.pub -m SHA256SUMS -x SHA256SUMS.minisig
sudo black-devin-ctl upgrade --full --require-sig
```
