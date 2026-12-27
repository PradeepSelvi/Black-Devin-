"""Stdlib-only backend introspection and helpers for Black Devin OOBE."""

from __future__ import annotations

import datetime
import grp
import json
import os
import pathlib
import pwd
import re
import shutil
import socket
import subprocess
import tempfile
from typing import Any

SENTINEL_PATH = pathlib.Path.home() / ".config" / "black-devin" / "oobe-done"
SYSTEM_SENTINEL_PATH = pathlib.Path("/var/lib/black-devin/oobe-complete")
SOFTWARE_PROFILE_PATH = pathlib.Path("/var/lib/black-devin/software-profile.json")
SYSTEM_PATH = "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:" + os.environ.get("PATH", "")


def _which(name: str) -> str | None:
    return shutil.which(name, path=SYSTEM_PATH)

DEFAULT_LOCALES = [
    ("en_US.UTF-8", "English (United States)"),
    ("en_GB.UTF-8", "English (United Kingdom)"),
    ("en_IN.UTF-8", "English (India)"),
    ("de_DE.UTF-8", "Deutsch (Deutschland)"),
    ("fr_FR.UTF-8", "Français (France)"),
    ("es_ES.UTF-8", "Español (España)"),
    ("pt_BR.UTF-8", "Português (Brasil)"),
    ("ja_JP.UTF-8", "日本語 (日本)"),
    ("zh_CN.UTF-8", "简体中文 (中国)"),
]

DEFAULT_KEYMAPS = [
    ("us", "English (US)"),
    ("gb", "English (UK)"),
    ("in", "English (India)"),
    ("de", "German"),
    ("fr", "French"),
    ("es", "Spanish"),
    ("br", "Portuguese (Brazil)"),
    ("jp", "Japanese"),
    ("dvorak", "English (Dvorak)"),
    ("colemak", "English (Colemak)"),
]

FALLBACK_TIMEZONES = [
    "UTC",
    "Asia/Kolkata",
    "America/New_York",
    "America/Los_Angeles",
    "Europe/London",
    "Europe/Berlin",
    "Asia/Tokyo",
    "Asia/Singapore",
    "Australia/Sydney",
]

SETUP_MODULES_META: list[dict[str, str]] = [
    {
        "id": "flathub",
        "title": "Flathub App Store",
        "category": "App Store & IDEs",
        "description": "Add the Flathub remote for Flatpak GUI applications",
    },
    {
        "id": "vscodium",
        "title": "VSCodium",
        "category": "App Store & IDEs",
        "description": "Open-source VS Code build via official signed APT repo",
    },
    {
        "id": "vscode",
        "title": "Visual Studio Code",
        "category": "App Store & IDEs",
        "description": "Microsoft VS Code IDE via official signed APT repo",
    },
    {
        "id": "vscode-insiders",
        "title": "VS Code Insiders",
        "category": "App Store & IDEs",
        "description": "Microsoft VS Code Insiders preview channel (opt-in)",
    },
    {
        "id": "dbeaver",
        "title": "DBeaver Community",
        "category": "App Store & IDEs",
        "description": "Universal GUI database IDE (.deb)",
    },
    {
        "id": "rust",
        "title": "Rust Toolchain",
        "category": "Dev Toolchains, QA & Cloud",
        "description": "Install rustc & cargo via rustup",
    },
    {
        "id": "go",
        "title": "Go (Golang)",
        "category": "Dev Toolchains, QA & Cloud",
        "description": "Go compiler and standard tooling (golang-go)",
    },
    {
        "id": "node",
        "title": "Node.js & npm",
        "category": "Dev Toolchains, QA & Cloud",
        "description": "JavaScript runtime and npm package manager",
    },
    {
        "id": "docker",
        "title": "Docker Engine",
        "category": "Dev Toolchains, QA & Cloud",
        "description": "Docker Engine + docker-compose (adds user to docker group)",
    },
    {
        "id": "playwright",
        "title": "Playwright + Chromium",
        "category": "Dev Toolchains, QA & Cloud",
        "description": "E2E browser testing framework and headless Chromium",
    },
    {
        "id": "bruno",
        "title": "Bruno API Client",
        "category": "Dev Toolchains, QA & Cloud",
        "description": "Offline Git-native REST/GraphQL API client (.deb)",
    },
    {
        "id": "k6",
        "title": "Grafana k6",
        "category": "Dev Toolchains, QA & Cloud",
        "description": "Modern scripted HTTP load testing CLI",
    },
    {
        "id": "k8s",
        "title": "Kubernetes CLI Bundle",
        "category": "Dev Toolchains, QA & Cloud",
        "description": "kubectl, helm, and k9s cluster tooling",
    },
    {
        "id": "mitmproxy",
        "title": "mitmproxy",
        "category": "Cybersecurity, OSINT & DFIR",
        "description": "Interactive HTTPS intercepting proxy",
    },
    {
        "id": "ghidra",
        "title": "NSA Ghidra",
        "category": "Cybersecurity, OSINT & DFIR",
        "description": "Software reverse engineering suite (latest release)",
    },
    {
        "id": "burp",
        "title": "Burp Suite Community",
        "category": "Cybersecurity, OSINT & DFIR",
        "description": "Web application security testing proxy",
    },
    {
        "id": "zaproxy",
        "title": "OWASP ZAP",
        "category": "Cybersecurity, OSINT & DFIR",
        "description": "Automated web security scanner (via Flathub)",
    },
    {
        "id": "seclists",
        "title": "SecLists Wordlists",
        "category": "Cybersecurity, OSINT & DFIR",
        "description": "Security wordlists cloned to /usr/share/seclists",
    },
    {
        "id": "osint-pro",
        "title": "OSINT Pro Bundle",
        "category": "Cybersecurity, OSINT & DFIR",
        "description": "maigret & theHarvester in isolated venv",
    },
    {
        "id": "dfir-pro",
        "title": "DFIR Pro Bundle",
        "category": "Cybersecurity, OSINT & DFIR",
        "description": "Plaso log2timeline & Autopsy case platform",
    },
    {
        "id": "tor-browser",
        "title": "Tor Browser",
        "category": "Privacy, Compatibility & Creative",
        "description": "Isolated Tor Browser Launcher (via Flathub)",
    },
    {
        "id": "wine",
        "title": "Wine Compatibility",
        "category": "Privacy, Compatibility & Creative",
        "description": "Run & inspect Windows binaries (wine, wine64)",
    },
    {
        "id": "creative",
        "title": "Creative & Diagrams",
        "category": "Privacy, Compatibility & Creative",
        "description": "GIMP, Inkscape & LibreOffice Draw",
    },
    {
        "id": "local-ai",
        "title": "Local AI (Ollama)",
        "category": "AI, GPU & Gaming (Opt-In)",
        "description": "Private offline LLM engine (disabled at boot by default)",
    },
    {
        "id": "nvidia",
        "title": "NVIDIA Driver & CUDA",
        "category": "AI, GPU & Gaming (Opt-In)",
        "description": "Proprietary NVIDIA driver + Vulkan/CUDA runtime (Debian non-free)",
    },
    {
        "id": "gaming",
        "title": "Steam & ProtonUp-Qt",
        "category": "AI, GPU & Gaming (Opt-In)",
        "description": "Flathub Steam + Proton compatibility manager",
    },
]

SOFTWARE_PRESETS: list[dict[str, Any]] = [
    {
        "id": "minimal",
        "label": "Minimal (ISO Pre-installed Only)",
        "modules": [],
    },
    {
        "id": "developer",
        "label": "Full-Stack Developer",
        "modules": ["docker", "vscodium", "bruno", "playwright", "k6", "k8s", "dbeaver"],
    },
    {
        "id": "cyber-pro",
        "label": "Cybersecurity & DFIR Pro",
        "modules": ["burp", "zaproxy", "seclists", "osint-pro", "dfir-pro", "tor-browser"],
    },
    {
        "id": "full-workstation",
        "label": "Complete Workstation (All Optional)",
        "modules": [
            "flathub", "vscodium", "docker", "burp", "zaproxy", "seclists",
            "playwright", "bruno", "k6", "k8s", "osint-pro", "dfir-pro",
            "tor-browser", "wine", "dbeaver", "creative",
        ],
    },
    {
        "id": "custom",
        "label": "Custom Selection",
        "modules": [],
    },
]

_USERNAME_RE = re.compile(r"^[a-z_][a-z0-9_-]{1,31}$")
_HOSTNAME_RE = re.compile(r"^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$")
_RESERVED_USERS = {"root", "bd-oobe", "nobody", "daemon", "bin", "sys", "sync", "games", "man", "lp", "mail", "news", "uucp", "proxy", "www-data", "backup", "list", "irc", "gnats"}


def _run_cmd(args: list[str], timeout: int = 10) -> tuple[int, str, str]:
    try:
        proc = subprocess.run(
            args,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        return proc.returncode, proc.stdout, proc.stderr
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError) as exc:
        return 1, "", str(exc)


def _parse_kv_file(path: str) -> dict[str, str]:
    data: dict[str, str] = {}
    p = pathlib.Path(path)
    if not p.is_file():
        return data
    try:
        for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            data[k.strip()] = v.strip().strip('"').strip("'")
    except OSError:
        return {}
    return data


def is_oobe_completed() -> bool:
    return SENTINEL_PATH.is_file() or SYSTEM_SENTINEL_PATH.is_file()


def mark_oobe_completed(version: str) -> None:
    SENTINEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "completed": True,
        "version": version,
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }
    SENTINEL_PATH.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def reset_oobe_completed() -> bool:
    if SENTINEL_PATH.exists():
        SENTINEL_PATH.unlink()
        return True
    return False


def is_live_session() -> bool:
    if pathlib.Path("/run/live/medium").exists():
        return True
    try:
        cmdline = pathlib.Path("/proc/cmdline").read_text(encoding="utf-8", errors="replace")
        return "boot=live" in cmdline.split()
    except OSError:
        return False


def is_persistent_live() -> bool:
    if pathlib.Path("/lib/live/mount/persistence").exists() or pathlib.Path("/run/live/persistence").exists():
        return True
    try:
        cmdline = pathlib.Path("/proc/cmdline").read_text(encoding="utf-8", errors="replace")
        return "persistence" in cmdline.split()
    except OSError:
        return False


def get_release_info() -> dict[str, str]:
    rel = _parse_kv_file("/etc/black-devin-release")
    os_rel = _parse_kv_file("/etc/os-release")
    version = rel.get("OS_VERSION") or ""
    if not version:
        repo_ver = pathlib.Path("VERSION")
        if repo_ver.is_file():
            try:
                version = repo_ver.read_text(encoding="utf-8").strip()
            except OSError:
                pass
    return {
        "name": rel.get("OS_NAME") or os_rel.get("NAME") or "Black Devin",
        "version": version or "1.2.0",
        "debian_base": rel.get("DEBIAN_BASE") or os_rel.get("VERSION") or "13 (trixie)",
        "profile": rel.get("PROFILE") or _parse_kv_file("/etc/black-devin-build.conf").get("PROFILE", "full"),
        "build_date": rel.get("BUILD_DATE") or "unknown",
        "git_commit": rel.get("GIT_COMMIT") or "local",
    }


def get_system_info() -> dict[str, Any]:
    cpu = "Unknown CPU"
    try:
        for line in pathlib.Path("/proc/cpuinfo").read_text(encoding="utf-8", errors="replace").splitlines():
            if line.lower().startswith("model name") and ":" in line:
                cpu = line.split(":", 1)[1].strip()
                break
    except OSError:
        pass

    ram_gib = 0.0
    try:
        for line in pathlib.Path("/proc/meminfo").read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("MemTotal:"):
                kb = int(line.split()[1])
                ram_gib = round(kb / (1024 * 1024), 1)
                break
    except (OSError, ValueError, IndexError):
        pass

    firmware = "UEFI" if pathlib.Path("/sys/firmware/efi").exists() else "BIOS"
    uname = os.uname()
    return {
        "cpu": cpu,
        "ram_gib": ram_gib,
        "firmware": firmware,
        "hostname": uname.nodename,
        "kernel": uname.release,
        "arch": uname.machine,
        "is_live": is_live_session(),
    }


def get_current_locale_state() -> dict[str, Any]:
    lang = os.environ.get("LANG", "en_US.UTF-8")
    keymap = "us"
    timezone = "UTC"
    ntp = True

    rc, out, _ = _run_cmd(["localectl", "status"], timeout=5)
    if rc == 0:
        for line in out.splitlines():
            s = line.strip()
            if s.startswith("System Locale:"):
                m = re.search(r"LANG=([A-Za-z0-9_.@-]+)", s)
                if m:
                    lang = m.group(1)
            elif s.startswith("X11 Layout:") or s.startswith("VC Keymap:"):
                val = s.split(":", 1)[1].strip().split(",")[0].strip()
                if val and val != "(unset)":
                    keymap = val

    if keymap == "us":
        rc, out, _ = _run_cmd(["setxkbmap", "-query"], timeout=3)
        if rc == 0:
            for line in out.splitlines():
                if line.startswith("layout:"):
                    val = line.split(":", 1)[1].strip().split(",")[0].strip()
                    if val:
                        keymap = val

    rc, out, _ = _run_cmd(["timedatectl", "show", "-p", "Timezone", "--value"], timeout=5)
    if rc == 0 and out.strip():
        timezone = out.strip()
    elif pathlib.Path("/etc/timezone").is_file():
        try:
            tz_txt = pathlib.Path("/etc/timezone").read_text(encoding="utf-8").strip()
            if tz_txt:
                timezone = tz_txt
        except OSError:
            pass

    rc, out, _ = _run_cmd(["timedatectl", "show", "-p", "NTP", "--value"], timeout=5)
    if rc == 0 and out.strip().lower() in {"yes", "no", "true", "false"}:
        ntp = out.strip().lower() in {"yes", "true"}

    return {
        "locale": lang if lang.endswith(".UTF-8") else "en_US.UTF-8",
        "keymap": keymap,
        "timezone": timezone,
        "ntp": ntp,
    }


def list_timezones() -> list[str]:
    rc, out, _ = _run_cmd(["timedatectl", "list-timezones"], timeout=6)
    if rc == 0:
        tzs = [line.strip() for line in out.splitlines() if line.strip()]
        if tzs:
            return tzs
    return list(FALLBACK_TIMEZONES)


def get_network_status() -> dict[str, Any]:
    devices: list[dict[str, str]] = []
    has_wifi = False
    connected = False

    if shutil.which("nmcli"):
        rc, out, _ = _run_cmd(["nmcli", "-t", "-f", "DEVICE,TYPE,STATE,CONNECTION", "dev", "status"], timeout=6)
        if rc == 0:
            for line in out.splitlines():
                parts = line.split(":")
                if len(parts) < 4:
                    continue
                dev, dtype, state, conn = parts[0], parts[1], parts[2], ":".join(parts[3:])
                if dtype == "loopback":
                    continue
                if dtype == "wifi":
                    has_wifi = True
                if state.startswith("connected"):
                    connected = True
                devices.append({"device": dev, "type": dtype, "state": state, "connection": conn or "—"})

    if not devices:
        rc, out, _ = _run_cmd(["ip", "-br", "addr"], timeout=4)
        if rc == 0:
            for line in out.splitlines():
                parts = line.split()
                if not parts or parts[0] == "lo":
                    continue
                dev = parts[0]
                state = parts[1].lower()
                addr = " ".join(parts[2:]) if len(parts) > 2 else "—"
                if state == "up":
                    connected = True
                devices.append({"device": dev, "type": "net", "state": state, "connection": addr})

    mac_random = True
    mac_cfg = pathlib.Path("/etc/NetworkManager/conf.d/10-privacy-mac.conf")
    if mac_cfg.is_file():
        try:
            txt = mac_cfg.read_text(encoding="utf-8", errors="replace")
            mac_random = "cloned-mac-address=random" in txt
        except OSError:
            pass

    dot_mode = "opportunistic"
    res_cfg = pathlib.Path("/etc/systemd/resolved.conf.d/10-black-devin-privacy.conf")
    if res_cfg.is_file():
        try:
            for line in res_cfg.read_text(encoding="utf-8", errors="replace").splitlines():
                if line.strip().startswith("DNSOverTLS="):
                    val = line.split("=", 1)[1].strip().lower()
                    if val in {"opportunistic", "yes", "no"}:
                        dot_mode = val
                    break
        except OSError:
            pass

    return {
        "devices": devices,
        "has_wifi": has_wifi,
        "connected": connected,
        "mac_random": mac_random,
        "dot_mode": dot_mode,
    }


def scan_wifi(rescan: bool = True) -> list[dict[str, Any]]:
    if not shutil.which("nmcli"):
        return []
    args = [
        "nmcli",
        "--terse",
        "--escape",
        "no",
        "--fields",
        "IN-USE,SSID,SIGNAL,SECURITY",
        "dev",
        "wifi",
        "list",
    ]
    if rescan:
        args.extend(["--rescan", "yes"])
    rc, out, _ = _run_cmd(args, timeout=20)
    if rc != 0:
        return []

    best: dict[str, dict[str, Any]] = {}
    for line in out.splitlines():
        parts = line.split(":")
        if len(parts) < 4:
            continue
        in_use = parts[0].strip() == "*"
        # Handle SSIDs that contain ':' by slicing from the end
        security = parts[-1].strip() or "Open"
        try:
            signal = int(parts[-2].strip() or "0")
        except ValueError:
            signal = 0
        ssid = ":".join(parts[1:-2]).strip()
        if not ssid:
            continue
        prev = best.get(ssid)
        if prev is None or in_use or (not prev["in_use"] and signal > prev["signal"]):
            best[ssid] = {
                "ssid": ssid,
                "signal": signal,
                "security": security,
                "in_use": in_use,
                "secure": security.lower() not in {"", "--", "open"},
            }

    return sorted(best.values(), key=lambda x: (not x["in_use"], -x["signal"], x["ssid"].lower()))


def connect_wifi(ssid: str, password: str | None = None) -> tuple[bool, str]:
    if not shutil.which("nmcli"):
        return False, "NetworkManager (nmcli) is not installed."
    args = ["nmcli", "dev", "wifi", "connect", ssid]
    if password:
        args.extend(["password", password])
    rc, out, err = _run_cmd(args, timeout=30)
    if rc == 0:
        return True, (out.strip() or f"Connected to {ssid}.")
    return False, (err.strip() or out.strip() or f"Failed to connect to {ssid}.")


def check_connectivity() -> tuple[bool, str]:
    targets = [("deb.debian.org", 443), ("9.9.9.9", 443)]
    last_err = "No network route"
    for host, port in targets:
        try:
            with socket.create_connection((host, port), timeout=3):
                return True, f"Online (reached {host}:{port})"
        except OSError as exc:
            last_err = f"{host}: {exc}"
    return False, f"Offline ({last_err})"


def _fmt_bytes(n: Any) -> str:
    try:
        val = float(n)
    except (TypeError, ValueError):
        return "—"
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if val < 1024.0 or unit == "TiB":
            return f"{val:.1f} {unit}" if unit != "B" else f"{int(val)} B"
        val /= 1024.0
    return f"{val:.1f} TiB"


def get_storage_inventory() -> dict[str, Any]:
    disks: list[dict[str, str]] = []
    mounts: list[dict[str, str]] = []
    root_fstype = "unknown"

    rc, out, _ = _run_cmd(
        ["lsblk", "-J", "-b", "-o", "NAME,MODEL,SIZE,TYPE,FSTYPE,MOUNTPOINT,FSSIZE,FSAVAIL,FSUSE%,TRAN"],
        timeout=6,
    )
    if rc == 0:
        try:
            tree = json.loads(out)

            def walk(nodes: list[dict[str, Any]]) -> None:
                for node in nodes:
                    ntype = node.get("type", "")
                    if ntype == "disk":
                        disks.append({
                            "name": f"/dev/{node.get('name', '')}",
                            "model": (node.get("model") or "Virtual / Generic Disk").strip(),
                            "size": _fmt_bytes(node.get("size")),
                            "tran": (node.get("tran") or "virt").upper(),
                        })
                    mp = node.get("mountpoint")
                    fstype = node.get("fstype") or ""
                    if mp:
                        if mp == "/":
                            nonlocal root_fstype
                            root_fstype = fstype or "unknown"
                        if not mp.startswith(("/snap/", "/run/live/")):
                            mounts.append({
                                "device": f"/dev/{node.get('name', '')}",
                                "mountpoint": mp,
                                "fstype": fstype or "—",
                                "avail": _fmt_bytes(node.get("fsavail")),
                                "size": _fmt_bytes(node.get("fssize") or node.get("size")),
                                "use_pct": str(node.get("fsuse%") or "—"),
                            })
                    if node.get("children"):
                        walk(node["children"])

            walk(tree.get("blockdevices", []))
        except (ValueError, TypeError):
            pass

    zram_info = "Inactive"
    rc, out, _ = _run_cmd(["swapon", "--show=NAME,SIZE,USED", "--noheadings"], timeout=4)
    if rc == 0:
        for line in out.splitlines():
            if "zram" in line.lower():
                zram_info = " ".join(line.split())
                break

    fstrim_enabled = False
    rc, out, _ = _run_cmd(["systemctl", "is-enabled", "fstrim.timer"], timeout=4)
    if rc == 0 and out.strip() == "enabled":
        fstrim_enabled = True

    return {
        "disks": disks,
        "mounts": mounts,
        "zram": zram_info,
        "root_fstype": root_fstype,
        "timeshift_available": shutil.which("timeshift") is not None,
        "fstrim_enabled": fstrim_enabled,
    }


def get_security_posture() -> dict[str, Any]:
    mode = "daily"
    mode_file = pathlib.Path("/var/lib/black-devin/mode")
    if mode_file.is_file():
        try:
            m = mode_file.read_text(encoding="utf-8").strip()
            if m in {"daily", "lab", "tor"}:
                mode = m
        except OSError:
            pass

    aa_enabled = False
    if shutil.which("aa-enabled"):
        rc, _, _ = _run_cmd(["aa-enabled", "--quiet"], timeout=3)
        aa_enabled = rc == 0

    ufw_enabled = False
    rc, out, _ = _run_cmd(["systemctl", "is-enabled", "ufw.service"], timeout=3)
    if rc == 0 and out.strip() == "enabled":
        ufw_enabled = True

    auditd_active = False
    rc, _, _ = _run_cmd(["systemctl", "is-active", "--quiet", "auditd.service"], timeout=3)
    auditd_active = rc == 0

    auto_updates = False
    au_file = pathlib.Path("/etc/apt/apt.conf.d/20auto-upgrades")
    if au_file.is_file():
        try:
            txt = au_file.read_text(encoding="utf-8", errors="replace")
            auto_updates = 'Unattended-Upgrade "1"' in txt
        except OSError:
            pass

    avahi_enabled = False
    rc, out, _ = _run_cmd(["systemctl", "is-enabled", "avahi-daemon.service"], timeout=3)
    if rc == 0 and out.strip() == "enabled":
        avahi_enabled = True

    lab_net_autostart = False
    if shutil.which("virsh"):
        rc, out, _ = _run_cmd(["virsh", "net-info", "lab-isolated"], timeout=4)
        if rc == 0:
            for line in out.splitlines():
                if line.strip().startswith("Autostart:") and "yes" in line.lower():
                    lab_net_autostart = True
                    break

    return {
        "mode": mode,
        "apparmor": aa_enabled,
        "ufw": ufw_enabled,
        "auditd": auditd_active,
        "auto_updates": auto_updates,
        "avahi": avahi_enabled,
        "lab_net_autostart": lab_net_autostart,
        "virsh_available": shutil.which("virsh") is not None,
    }


def get_current_user_info() -> dict[str, Any]:
    pw = pwd.getpwuid(os.getuid())
    username = pw.pw_name
    groups: list[str] = []
    for g in grp.getgrall():
        if username in g.gr_mem or g.gr_gid == pw.pw_gid:
            groups.append(g.gr_name)
    groups = sorted(set(groups))

    if "bd-admin" in groups or "sudo" in groups:
        tier = "Tier 1 Admin"
    elif "bd-operator" in groups:
        tier = "Tier 2 Operator"
    else:
        tier = "Tier 3 Standard"

    return {
        "username": username,
        "full_name": pw.pw_gecos.split(",")[0] or username,
        "shell": pw.pw_shell,
        "home": pw.pw_dir,
        "groups": groups,
        "tier": tier,
        "totp_enabled": pathlib.Path("/usr/share/pam-configs/black-devin-totp").is_file(),
        "fido2_enabled": pathlib.Path("/usr/share/pam-configs/black-devin-u2f").is_file(),
    }


def suggest_username(full_name: str) -> str:
    tokens = re.findall(r"[a-zA-Z0-9]+", full_name.lower())
    if not tokens:
        return ""
    candidate = re.sub(r"[^a-z0-9_-]", "", tokens[0])
    if not candidate or candidate[0].isdigit():
        candidate = f"u{candidate}"
    return candidate[:24]


def validate_hostname(name: str) -> tuple[bool, str]:
    if not name:
        return False, "Computer name (hostname) cannot be empty."
    if not _HOSTNAME_RE.match(name):
        return False, "Use lowercase letters, digits, or '-' (no leading/trailing '-', max 63 chars)."
    return True, "Valid computer name."


def validate_username(name: str, first_boot: bool = False) -> tuple[bool, str]:
    if not name:
        return False, "Username cannot be empty."
    if name in _RESERVED_USERS:
        return False, f"Username '{name}' is reserved by the system."
    if not _USERNAME_RE.match(name):
        return False, "Use 2-32 lowercase letters, digits, '_' or '-', starting with a letter or '_'."
    if first_boot and is_live_session() and name == "user":
        return True, "Valid username (will customize and secure default account)."
    try:
        pwd.getpwnam(name)
        return False, f"User '{name}' already exists."
    except KeyError:
        return True, "Valid username."


def validate_password_policy(pw: str, confirm: str) -> tuple[bool, str]:
    if not pw:
        return False, "Password cannot be empty."
    if pw != confirm:
        return False, "Passwords do not match."
    if len(pw) < 12:
        return False, f"Password must be at least 12 characters ({len(pw)}/12)."
    classes = sum([
        any(c.islower() for c in pw),
        any(c.isupper() for c in pw),
        any(c.isdigit() for c in pw),
        any(not c.isalnum() for c in pw),
    ])
    if classes < 3:
        return False, f"Use at least 3 character classes: lower, upper, digit, symbol ({classes}/3)."
    return True, "Meets Black Devin password policy (minlen=12, minclass=3)."


def get_appearance_state() -> dict[str, Any]:
    theme = "Orchis-Dark-Compact"
    dock_autohide = 1
    if shutil.which("xfconf-query"):
        rc, out, _ = _run_cmd(["xfconf-query", "-c", "xsettings", "-p", "/Net/ThemeName"], timeout=3)
        if rc == 0 and out.strip():
            theme = out.strip()
        rc, out, _ = _run_cmd(["xfconf-query", "-c", "xfce4-panel", "-p", "/panels/panel-2/autohide-behavior"], timeout=3)
        if rc == 0 and out.strip().isdigit():
            dock_autohide = int(out.strip())

    picom_running = False
    if shutil.which("pgrep"):
        rc, _, _ = _run_cmd(["pgrep", "-x", "picom"], timeout=3)
        picom_running = rc == 0
    autostart_override = pathlib.Path.home() / ".config" / "autostart" / "black-devin-picom.desktop"
    picom_enabled = picom_running
    if autostart_override.is_file():
        try:
            if "Hidden=true" in autostart_override.read_text(encoding="utf-8", errors="replace"):
                picom_enabled = False
        except OSError:
            pass

    shell = pwd.getpwuid(os.getuid()).pw_shell
    return {
        "theme": theme,
        "dock_autohide": dock_autohide,
        "picom_enabled": picom_enabled,
        "shell": shell if shell in {"/bin/bash", "/usr/bin/zsh"} else "/bin/bash",
        "zsh_available": pathlib.Path("/usr/bin/zsh").is_file(),
    }


def apply_user_preferences(prefs: dict[str, Any]) -> list[str]:
    notes: list[str] = []
    keymap = prefs.get("keymap")
    if keymap and shutil.which("setxkbmap") and re.match(r"^[a-z0-9_-]{2,20}$", str(keymap)):
        rc, _, _ = _run_cmd(["setxkbmap", str(keymap)], timeout=4)
        notes.append(f"Keyboard layout set to {keymap}" if rc == 0 else f"Could not apply keymap {keymap}")

    if shutil.which("xfconf-query"):
        theme = prefs.get("theme")
        if theme in {"Orchis-Dark-Compact", "Orchis-Dark", "Arc-Dark"}:
            _run_cmd(["xfconf-query", "-c", "xsettings", "-p", "/Net/ThemeName", "-s", theme], timeout=4)
            _run_cmd(["xfconf-query", "-c", "xfwm4", "-p", "/general/theme", "-s", theme], timeout=4)
            notes.append(f"Theme set to {theme}")
        dock = prefs.get("dock_autohide")
        if dock in {0, 1, 2}:
            _run_cmd(
                ["xfconf-query", "-c", "xfce4-panel", "-p", "/panels/panel-2/autohide-behavior", "-n", "-t", "uint", "-s", str(dock)],
                timeout=4,
            )
            notes.append("Dock autohide updated")

    if "picom_enabled" in prefs:
        want = bool(prefs["picom_enabled"])
        override = pathlib.Path.home() / ".config" / "autostart" / "black-devin-picom.desktop"
        if want:
            if override.exists():
                try:
                    override.unlink()
                except OSError:
                    pass
            if shutil.which("picom") and shutil.which("pgrep"):
                rc, _, _ = _run_cmd(["pgrep", "-x", "picom"], timeout=2)
                if rc != 0:
                    cfg = pathlib.Path.home() / ".config" / "picom" / "picom.conf"
                    cmd = ["picom", "-b"]
                    if cfg.is_file():
                        cmd = ["picom", "--config", str(cfg), "-b"]
                    try:
                        subprocess.Popen(cmd, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    except OSError:
                        pass
            notes.append("Picom glass compositor enabled")
        else:
            if shutil.which("pkill"):
                _run_cmd(["pkill", "-x", "picom"], timeout=3)
            override.parent.mkdir(parents=True, exist_ok=True)
            override.write_text("[Desktop Entry]\nType=Application\nHidden=true\n", encoding="utf-8")
            notes.append("Picom glass compositor disabled")
    return notes


def _is_module_installed(mod_id: str) -> bool:
    home = pathlib.Path.home()
    if mod_id == "flathub":
        if not _which("flatpak"):
            return False
        rc, out, _ = _run_cmd(["flatpak", "remotes"], timeout=4)
        return rc == 0 and "flathub" in out.split()
    if mod_id == "vscodium":
        return _which("codium") is not None
    if mod_id == "vscode":
        return _which("code") is not None
    if mod_id == "vscode-insiders":
        return _which("code-insiders") is not None
    if mod_id == "rust":
        return (
            pathlib.Path("/opt/rust/cargo/bin/rustc").is_file()
            or (home / ".cargo" / "bin" / "rustc").is_file()
            or _which("rustc") is not None
        )
    if mod_id == "go":
        return pathlib.Path("/usr/local/go/bin/go").is_file() or _which("go") is not None
    if mod_id == "node":
        return _which("node") is not None and _which("npm") is not None
    if mod_id == "docker":
        return _which("docker") is not None
    if mod_id == "mitmproxy":
        return (home / ".local" / "bin" / "mitmproxy").is_file() or _which("mitmproxy") is not None
    if mod_id == "ghidra":
        return os.access("/usr/local/bin/ghidraRun", os.X_OK) or os.access("/usr/local/bin/ghidra", os.X_OK)
    if mod_id == "burp":
        return os.access("/usr/local/bin/burpsuite", os.X_OK)
    if mod_id == "zaproxy":
        if not _which("flatpak"):
            return False
        rc, out, _ = _run_cmd(["flatpak", "list", "--app"], timeout=4)
        return rc == 0 and "org.zaproxy.ZAP" in out
    if mod_id == "seclists":
        return pathlib.Path("/usr/share/seclists").is_dir()
    if mod_id == "playwright":
        return os.access("/usr/local/bin/playwright", os.X_OK) or os.access("/opt/adlab/venv-playwright/bin/playwright", os.X_OK)
    if mod_id == "bruno":
        return _which("bruno") is not None
    if mod_id == "k6":
        return _which("k6") is not None
    if mod_id == "k8s":
        return all(_which(b) is not None for b in ("kubectl", "helm", "k9s"))
    if mod_id == "osint-pro":
        return os.access("/usr/local/bin/maigret", os.X_OK) and os.access("/usr/local/bin/theHarvester", os.X_OK)
    if mod_id == "dfir-pro":
        return _which("log2timeline.py") is not None and _which("autopsy") is not None
    if mod_id == "tor-browser":
        if not _which("flatpak"):
            return False
        rc, out, _ = _run_cmd(["flatpak", "list", "--app"], timeout=4)
        return rc == 0 and "org.torproject.torbrowser-launcher" in out
    if mod_id == "wine":
        return _which("wine") is not None
    if mod_id == "dbeaver":
        return _which("dbeaver-ce") is not None
    if mod_id == "creative":
        return (
            _which("gimp") is not None
            and _which("inkscape") is not None
            and pathlib.Path("/usr/share/applications/libreoffice-draw.desktop").is_file()
        )
    if mod_id == "local-ai":
        return _which("ollama") is not None
    if mod_id == "nvidia":
        return _which("nvidia-smi") is not None
    if mod_id == "gaming":
        if not _which("flatpak"):
            return False
        rc, out, _ = _run_cmd(["flatpak", "list", "--app"], timeout=4)
        return rc == 0 and "com.valvesoftware.Steam" in out
    return False


def get_software_profile() -> dict[str, Any]:
    if not SOFTWARE_PROFILE_PATH.is_file():
        return {"preset": "minimal", "desired_modules": [], "owner": ""}
    try:
        data = json.loads(SOFTWARE_PROFILE_PATH.read_text(encoding="utf-8"))
        preset = str(data.get("preset", "custom"))
        desired = data.get("desired_modules", [])
        if not isinstance(desired, list):
            desired = []
        return {
            "preset": preset,
            "desired_modules": [str(m) for m in desired if isinstance(m, str)],
            "owner": str(data.get("owner", "") or ""),
        }
    except (OSError, ValueError):
        return {"preset": "minimal", "desired_modules": [], "owner": ""}


def get_setup_modules_status() -> list[dict[str, Any]]:
    result = []
    for meta in SETUP_MODULES_META:
        item = dict(meta)
        item["installed"] = _is_module_installed(meta["id"])
        result.append(item)
    return result


def invoke_privileged_apply(payload: dict[str, Any], first_boot: bool = False) -> tuple[bool, str]:
    helper = "/usr/local/sbin/black-devin-oobe-apply"
    if not os.access(helper, os.X_OK):
        return False, f"Privileged helper missing or not executable: {helper}"

    fd, tmp_path = tempfile.mkstemp(prefix="bd-oobe-", suffix=".json", dir="/tmp")
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(payload, fh)

        if first_boot and os.geteuid() != 0 and shutil.which("sudo"):
            cmd = ["sudo", "-n", helper, tmp_path]
        elif is_live_session() and shutil.which("sudo"):
            rc_sudo, _, _ = _run_cmd(["sudo", "-n", "true"], timeout=3)
            if rc_sudo == 0:
                cmd = ["sudo", "-n", helper, tmp_path]
            else:
                cmd = ["pkexec", helper, tmp_path]
        elif shutil.which("pkexec"):
            cmd = ["pkexec", helper, tmp_path]
        elif os.geteuid() == 0:
            cmd = [helper, tmp_path]
        else:
            return False, "Neither pkexec nor passwordless sudo is available."

        rc, out, err = _run_cmd(cmd, timeout=240)
        combined = "\n".join(s.strip() for s in (out, err) if s.strip())
        return rc in {0, 2}, combined or ("Configuration applied." if rc == 0 else f"Helper exited with code {rc}.")
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
