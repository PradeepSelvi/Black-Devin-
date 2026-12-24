# Security Policy

## Security Architecture & Defaults

**Black Devin** is engineered with defense-in-depth defaults while preserving full root/kernel control on demand via `sudo`:

- **Privilege Boundary (4-Tier RBAC + UAC):**
  - Live sessions use passwordless `sudo` strictly via Debian `live-config` (`/etc/sudoers.d/live`).
  - Installed systems enforce password-authenticated **Tier 1 (`bd-admin`/`sudo`)**, least-privilege **Tier 2 (`bd-operator`)** scoped commands, and **Tier 3 (`bd-standard`)** users with `pam_wheel` restricting `su`.
  - `sudo` runs with `use_pty`, `passwd_tries=3`, `timestamp_timeout=5`, and full session I/O logging (`/var/log/sudo.log`, `/var/log/sudo-io/`).
  - Windows-UAC-style Polkit rules enforce non-cached `AUTH_ADMIN` prompts on sensitive system actions.
- **Authentication Hardening & MFA:** `pam_faillock` locks accounts for 15 minutes after 5 failed attempts; `libpam-pwquality` enforces `minlen=12, minclass=3`; `login.defs` uses `YESCRYPT` and `UMASK 027`; **TOTP** (`google-authenticator`) and **FIDO2/YubiKey** (`pam_u2f`) enroll cleanly via `sudo black-devin-ctl auth enable-totp|enable-fido2 <user>`.
- **Mandatory Access Control:** Boots with `apparmor=1 security=apparmor` with `apparmor-profiles` and `apparmor-profiles-extra`.
- **Network Privacy:** Default-deny incoming UFW firewall, `systemd-resolved` DNS-over-TLS (`opportunistic`, Quad9 fallback, LLMNR/mDNS disabled), NetworkManager MAC randomization on Wi-Fi scans/connections and Ethernet, IPv6 privacy extensions, and `avahi-daemon` disabled by default.
- **Tor Policy:** Installed for opt-in use (`sudo black-devin-ctl mode tor` / `torsocks`) and disabled at boot so no unexpected outbound Tor circuits are opened.
- **Kernel Hardening & Auditing:** `kernel.kptr_restrict=2`, `kernel.unprivileged_bpf_disabled=1`, `kernel.yama.ptrace_scope=1`, `net.ipv4.tcp_timestamps=0`, `net.ipv4.tcp_syncookies=1`, `fs.suid_dumpable=0`, plus non-locked `auditd` rules (`/etc/audit/rules.d/99-black-devin.rules`).
- **Lab Isolation:** Supports air-gapped rootless Podman containers (`black-devin-ctl lab create <name> --isolated` using `--network=none`) and an on-demand air-gapped KVM cyber range network (`lab-isolated`, `10.99.0.0/24`, no `<forward/>`).
- **Browser Separation:** Keeps daily hardened Firefox ESR (`default-esr`) separate from the intercepting proxy profile (`firefox-lab` → `127.0.0.1:8080`).

## Supported Versions

| Version | Base OS | Security Support |
| --- | --- | --- |
| `1.x` | Debian 13 (`trixie`) | Supported (follows Debian Stable + LTS) |

## Reporting a Vulnerability

Please do **not** open public GitHub issues for sensitive security vulnerabilities.

1. Use **GitHub Private Vulnerability Reporting** (`Security` tab → `Report a vulnerability`) on this repository, or contact the maintainer directly.
2. Include the affected component, build profile (`core`/`dev`/`cyber`/`full`), reproduction steps, and potential impact.
3. Please allow reasonable time for triage and a fix before public disclosure.

## Verifying Build Artifacts

Every release build outputs:
- `live-image-amd64.hybrid.iso.sha256` (verify with `sha256sum -c`)
- `live-image-amd64.hybrid.iso.packages.txt` (complete installed package manifest)
- `live-image-amd64.hybrid.iso.sbom.cdx.json` (CycloneDX 1.5 JSON SBOM)
- `live-image-amd64.hybrid.iso.sha256.asc` (optional GPG signature when built with `GPG_KEY_ID=...`)
