"""Stdlib-only introspection backend for Black Devin Control Center."""

from __future__ import annotations

import grp
import json
import os
import pathlib
import platform
import pwd
import shutil
import subprocess
from typing import Any

MODE_FILE = pathlib.Path("/var/lib/black-devin/mode")
RELEASE_FILE = pathlib.Path("/etc/black-devin-release")
SOFTWARE_PROFILE_FILE = pathlib.Path("/var/lib/black-devin/software-profile.json")
PRESET_MODULES: dict[str, list[str]] = {
    "minimal": [],
    "developer": ["docker", "vscodium", "bruno", "playwright", "k6", "k8s", "dbeaver"],
    "cyber-pro": ["burp", "zaproxy", "seclists", "osint-pro", "dfir-pro", "tor-browser"],
    "full-workstation": [
        "flathub", "vscodium", "docker", "burp", "zaproxy", "seclists",
        "playwright", "bruno", "k6", "k8s", "osint-pro", "dfir-pro",
        "tor-browser", "wine", "dbeaver", "creative",
    ],
    "custom": [],
}
SYSTEM_PATH = "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:" + os.environ.get("PATH", "")


def _which(name: str) -> str | None:
    return shutil.which(name, path=SYSTEM_PATH)

SETUP_MODULES: list[tuple[str, str, str]] = [
    ("flathub", "Flathub App Store", "Add Flathub remote for Flatpak GUI apps"),
    ("vscodium", "VSCodium", "Open-source VS Code build (official signed APT repo)"),
    ("vscode", "Visual Studio Code", "Microsoft VS Code IDE"),
    ("vscode-insiders", "VS Code Insiders", "Microsoft VS Code Insiders preview channel"),
    ("rust", "Rust Toolchain", "Install rustc & cargo via rustup"),
    ("go", "Go (Golang)", "Go compiler toolchain"),
    ("node", "Node.js + npm", "JavaScript / TypeScript runtime"),
    ("docker", "Docker Engine", "Docker daemon & compose"),
    ("mitmproxy", "mitmproxy", "HTTP/HTTPS intercepting proxy"),
    ("ghidra", "NSA Ghidra", "Software reverse engineering suite"),
    ("burp", "Burp Suite Community", "Web security testing proxy"),
    ("zaproxy", "OWASP ZAP", "Web vulnerability scanner (Flatpak)"),
    ("seclists", "SecLists", "Security wordlists collection"),
    ("playwright", "Playwright + Chromium", "E2E browser testing framework"),
    ("bruno", "Bruno API Client", "Offline Git-native REST/GraphQL client"),
    ("k6", "Grafana k6", "Modern scripted HTTP load testing CLI"),
    ("k8s", "Kubernetes CLI Bundle", "kubectl, helm, and k9s"),
    ("osint-pro", "OSINT Pro Bundle", "maigret & theHarvester in isolated venv"),
    ("dfir-pro", "DFIR Pro Bundle", "Plaso log2timeline & Autopsy case platform"),
    ("tor-browser", "Tor Browser", "Isolated Tor Browser Launcher (Flatpak)"),
    ("wine", "Wine Compatibility", "Run & inspect Windows binaries (wine, wine64)"),
    ("dbeaver", "DBeaver Community", "Universal GUI database IDE (.deb)"),
    ("creative", "Creative & Diagrams", "GIMP, Inkscape & LibreOffice Draw"),
    ("local-ai", "Local AI (Ollama)", "Private offline LLM engine (disabled at boot)"),
    ("nvidia", "NVIDIA Driver & CUDA", "Proprietary NVIDIA driver + Vulkan/CUDA runtime"),
    ("gaming", "Steam & ProtonUp-Qt", "Flathub Steam + Proton compatibility manager"),
]


def _run_short(cmd: list[str], timeout: int = 3) -> str:
    try:
        env = os.environ.copy()
        env["PATH"] = SYSTEM_PATH
        if os.path.isdir("/opt/rust/rustup"):
            env.setdefault("RUSTUP_HOME", "/opt/rust/rustup")
            env.setdefault("CARGO_HOME", "/opt/rust/cargo")
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=False, env=env)
        if p.returncode != 0:
            return ""
        text = (p.stdout or p.stderr or "").strip()
        for line in text.splitlines():
            line = line.strip()
            if line:
                return line
        return ""
    except Exception:
        return ""


def get_release_info() -> dict[str, str]:
    default_ver = "2.2.0"
    try:
        repo_ver = pathlib.Path(__file__).resolve().parents[5] / "VERSION"
        if repo_ver.is_file():
            val = repo_ver.read_text(encoding="utf-8", errors="replace").strip()
            if val:
                default_ver = val
    except Exception:
        pass
    info = {"name": "Black Devin", "version": default_ver, "base": "Debian 13 (trixie)", "commit": "local"}
    if RELEASE_FILE.is_file():
        for raw in RELEASE_FILE.read_text(encoding="utf-8", errors="replace").splitlines():
            if "=" in raw:
                k, v = raw.split("=", 1)
                v = v.strip().strip('"').strip("'")
                if k == "OS_NAME":
                    info["name"] = v
                elif k == "OS_VERSION":
                    info["version"] = v
                elif k == "DEBIAN_BASE":
                    info["base"] = v
                elif k == "GIT_COMMIT":
                    info["commit"] = v
    return info


def get_active_mode() -> str:
    if MODE_FILE.is_file():
        val = MODE_FILE.read_text(encoding="utf-8", errors="replace").strip().lower()
        if val in {"daily", "lab", "tor", "airgap"}:
            return val
    return "daily"


def get_disk_usage() -> tuple[int, float, float]:
    try:
        usage = shutil.disk_usage("/")
        pct = int(round((usage.used / usage.total) * 100)) if usage.total else 0
        free_gb = usage.free / (1024 ** 3)
        total_gb = usage.total / (1024 ** 3)
        return max(0, min(100, pct)), round(free_gb, 1), round(total_gb, 1)
    except Exception:
        return 0, 0.0, 0.0


def get_memory_summary() -> tuple[int, float, float]:
    mem_total = 0
    mem_avail = 0
    try:
        for line in pathlib.Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            if line.startswith("MemTotal:"):
                mem_total = int(line.split()[1])
            elif line.startswith("MemAvailable:"):
                mem_avail = int(line.split()[1])
        used = max(0, mem_total - mem_avail)
        pct = int(round((used / mem_total) * 100)) if mem_total else 0
        return pct, round(used / (1024 ** 2), 1), round(mem_total / (1024 ** 2), 1)
    except Exception:
        return 0, 0.0, 0.0


def get_failed_units() -> list[str]:
    if not shutil.which("systemctl"):
        return []
    try:
        p = subprocess.run(
            ["systemctl", "--failed", "--no-legend", "--plain"],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
        return [ln.split()[0] for ln in p.stdout.splitlines() if ln.strip()]
    except Exception:
        return []


def get_overview_snapshot() -> dict[str, Any]:
    disk_pct, disk_free, disk_total = get_disk_usage()
    mem_pct, mem_used, mem_total = get_memory_summary()
    aa_on = False
    aa_bin = _which("aa-enabled")
    if aa_bin:
        aa_on = subprocess.run([aa_bin, "--quiet"], check=False).returncode == 0
    return {
        "release": get_release_info(),
        "kernel": platform.release(),
        "hostname": platform.node(),
        "mode": get_active_mode(),
        "disk_pct": disk_pct,
        "disk_free_gb": disk_free,
        "disk_total_gb": disk_total,
        "mem_pct": mem_pct,
        "mem_used_gb": mem_used,
        "mem_total_gb": mem_total,
        "failed_units": get_failed_units(),
        "apparmor": aa_on,
        "ufw_installed": _which("ufw") is not None,
    }


def get_current_user_rbac() -> dict[str, Any]:
    try:
        pw = pwd.getpwuid(os.getuid())
        uname = pw.pw_name
    except Exception:
        uname = os.environ.get("USER", "unknown")
    user_groups = set()
    for g in grp.getgrall():
        if uname in g.gr_mem:
            user_groups.add(g.gr_name)
    if "bd-admin" in user_groups or "sudo" in user_groups:
        tier = "Tier 1 — Admin (Full sudo + UAC)"
    elif "bd-operator" in user_groups:
        tier = "Tier 2 — Operator (Lab/Net scoped)"
    else:
        tier = "Tier 3 — Standard (Least privilege)"
    return {"username": uname, "tier": tier, "groups": sorted(user_groups)}


def get_toolchain_matrix() -> list[tuple[str, str]]:
    probes = [
        ("Rust", ["/opt/rust/cargo/bin/rustc", "--version"]),
        ("Go", ["/usr/local/go/bin/go", "version"]),
        (".NET 8", ["dotnet", "--version"]),
        ("Java 21/Default", ["java", "-version"]),
        ("Java 25 (Ghidra)", ["/usr/lib/jvm/java-25-openjdk-amd64/bin/java", "-version"]),
        ("Node.js", ["node", "-v"]),
        ("GitHub CLI", ["gh", "--version"]),
        ("Ghidra 12.2", None),
        ("Radare2", ["r2", "-v"]),
        ("mitmproxy", ["mitmproxy", "--version"]),
        ("Offline CyberChef", None),
        ("AFL++", ["afl-fuzz", "--version"]),
        ("Ruff", ["ruff", "--version"]),
        ("Schemathesis", ["schemathesis", "--version"]),
        ("Volatility 3", None),
        ("LibreOffice", ["libreoffice", "--version"]),
        ("Sherlock OSINT", None),
        ("Guymager / EWF", None),
        ("OpenSnitch", None),
        ("Cppcheck / Mypy", ["cppcheck", "--version"]),
        ("QEMU ARM + vTPM", None),
        ("uv", ["uv", "--version"]),
        ("mise", ["mise", "--version"]),
        ("Software Store", None),
        ("Ollama (Local AI)", None),
    ]
    rows: list[tuple[str, str]] = []
    for name, cmd in probes:
        if name == "Ghidra 12.2":
            val = "Ready (/usr/local/bin/ghidraRun)" if os.access("/usr/local/bin/ghidraRun", os.X_OK) else "Not installed"
        elif name == "Offline CyberChef":
            val = "Ready (/opt/cyberchef/index.html)" if os.path.isfile("/opt/cyberchef/index.html") else "Not installed"
        elif name == "Volatility 3":
            val = "Ready (/usr/local/bin/vol)" if os.access("/usr/local/bin/vol", os.X_OK) else "Not installed"
        elif name == "Sherlock OSINT":
            val = "Ready (sherlock)" if _which("sherlock") else "Not installed"
        elif name == "Guymager / EWF":
            val = "Ready (guymager, ewfinfo)" if (_which("guymager") and _which("ewfinfo")) else "Not installed"
        elif name == "OpenSnitch":
            val = "Ready (opt-in daemon)" if _which("opensnitchd") else "Not installed"
        elif name == "QEMU ARM + vTPM":
            val = "Ready (aarch64, mips, riscv64, swtpm)" if (_which("qemu-system-aarch64") and _which("swtpm")) else "Not installed"
        elif name == "Software Store":
            val = "Ready (gnome-software)" if _which("gnome-software") else "Not installed"
        elif name == "Ollama (Local AI)":
            val = "Ready (ollama — opt-in service)" if _which("ollama") else "Opt-in (Modules → local-ai)"
        else:
            out = _run_short(cmd or [])
            val = out[:64] if out else "Not installed"
        rows.append((name, val))
    return rows


def _is_module_installed(mod_id: str) -> bool:
    checks = {
        "flathub": lambda: bool(shutil.which("flatpak")) and "flathub" in _run_short(["flatpak", "remotes"]),
        "vscodium": lambda: shutil.which("codium") is not None,
        "vscode": lambda: shutil.which("code") is not None,
        "vscode-insiders": lambda: shutil.which("code-insiders") is not None,
        "rust": lambda: os.access("/opt/rust/cargo/bin/rustc", os.X_OK) or shutil.which("rustc") is not None,
        "go": lambda: os.access("/usr/local/go/bin/go", os.X_OK) or shutil.which("go") is not None,
        "node": lambda: shutil.which("node") is not None and shutil.which("npm") is not None,
        "docker": lambda: shutil.which("docker") is not None,
        "mitmproxy": lambda: shutil.which("mitmproxy") is not None,
        "ghidra": lambda: os.access("/usr/local/bin/ghidraRun", os.X_OK),
        "burp": lambda: os.access("/usr/local/bin/burpsuite", os.X_OK),
        "zaproxy": lambda: bool(shutil.which("flatpak")) and "org.zaproxy.ZAP" in _run_short(["flatpak", "list", "--app"]),
        "seclists": lambda: os.path.isdir("/usr/share/seclists"),
        "playwright": lambda: os.access("/usr/local/bin/playwright", os.X_OK),
        "bruno": lambda: shutil.which("bruno") is not None,
        "k6": lambda: shutil.which("k6") is not None,
        "k8s": lambda: all(shutil.which(b) is not None for b in ("kubectl", "helm", "k9s")),
        "osint-pro": lambda: os.access("/usr/local/bin/maigret", os.X_OK) and os.access("/usr/local/bin/theHarvester", os.X_OK),
        "dfir-pro": lambda: _which("log2timeline.py") is not None and _which("autopsy") is not None,
        "tor-browser": lambda: bool(_which("flatpak")) and "org.torproject.torbrowser-launcher" in _run_short(["flatpak", "list", "--app"]),
        "wine": lambda: _which("wine") is not None,
        "dbeaver": lambda: _which("dbeaver-ce") is not None,
        "creative": lambda: _which("gimp") is not None and _which("inkscape") is not None and os.path.isfile("/usr/share/applications/libreoffice-draw.desktop"),
        "local-ai": lambda: _which("ollama") is not None,
        "nvidia": lambda: _which("nvidia-smi") is not None,
        "gaming": lambda: bool(_which("flatpak")) and "com.valvesoftware.Steam" in _run_short(["flatpak", "list", "--app"]),
    }
    fn = checks.get(mod_id)
    try:
        return bool(fn()) if fn else False
    except Exception:
        return False


def get_setup_modules() -> list[dict[str, Any]]:
    return [
        {"id": mid, "title": title, "description": desc, "installed": _is_module_installed(mid)}
        for mid, title, desc in SETUP_MODULES
    ]


def get_software_profile_status() -> dict[str, Any]:
    provisioning = False
    if _which("systemctl"):
        try:
            provisioning = (
                subprocess.run(
                    ["systemctl", "is-active", "--quiet", "black-devin-provision.service"],
                    timeout=3,
                    check=False,
                ).returncode
                == 0
            )
        except Exception:
            provisioning = False

    if not SOFTWARE_PROFILE_FILE.is_file():
        return {"configured": False, "preset": "minimal", "desired": [], "pending": [], "provisioning": provisioning}

    try:
        data = json.loads(SOFTWARE_PROFILE_FILE.read_text(encoding="utf-8"))
        preset = str(data.get("preset", "custom"))
        if preset not in PRESET_MODULES:
            preset = "custom"
        raw_desired = data.get("desired_modules", [])
        if not isinstance(raw_desired, list):
            raw_desired = []
        valid_ids = {mid for mid, _, _ in SETUP_MODULES}
        desired: list[str] = []
        seen: set[str] = set()
        for m in list(PRESET_MODULES[preset]) + [x for x in raw_desired if isinstance(x, str)]:
            if m in valid_ids and m not in seen:
                desired.append(m)
                seen.add(m)
        pending = [m for m in desired if not _is_module_installed(m)]
        return {
            "configured": True,
            "preset": preset,
            "desired": desired,
            "pending": pending,
            "provisioning": provisioning,
        }
    except (OSError, ValueError):
        return {"configured": False, "preset": "error", "desired": [], "pending": [], "provisioning": provisioning}
