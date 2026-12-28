"""GTK4 / Libadwaita GUI for Black Devin Control Center."""

from __future__ import annotations

import shlex
import shutil
import subprocess
import sys
import threading

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, GLib, Gtk  # noqa: E402

import backend  # noqa: E402
import style  # noqa: E402


def _launch_detached(cmd: list[str]) -> None:
    try:
        subprocess.Popen(cmd, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


def _run_in_terminal(title: str, shell_cmd: str) -> None:
    wrapped = f"{shell_cmd}; echo; read -r -p 'Press Enter to close...' _"
    if shutil.which("xfce4-terminal"):
        _launch_detached(["xfce4-terminal", "-T", title, "-e", f"bash -lc {shlex.quote(wrapped)}"])
    elif shutil.which("x-terminal-emulator"):
        _launch_detached(["x-terminal-emulator", "-e", "bash", "-lc", wrapped])


def _make_card(title: str, subtitle: str = "") -> Gtk.Box:
    card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    card.add_css_class("bd-card")
    lbl = Gtk.Label(label=title, xalign=0)
    lbl.add_css_class("bd-title")
    card.append(lbl)
    if subtitle:
        sub = Gtk.Label(label=subtitle, xalign=0, wrap=True)
        sub.add_css_class("bd-muted")
        card.append(sub)
    return card


class ControlCenterWindow(Adw.ApplicationWindow):
    def __init__(self, app: Adw.Application) -> None:
        super().__init__(application=app, title="Black Devin Control Center")
        self.set_default_size(980, 680)
        self.add_css_class("bd-center-window")

        provider = Gtk.CssProvider()
        provider.load_from_data(style.CENTER_CSS.encode("utf-8"))
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        self.toast_overlay = Adw.ToastOverlay()
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.toast_overlay.set_child(root)
        self.set_content(self.toast_overlay)

        self.stack = Adw.ViewStack()
        self.switcher = Adw.ViewSwitcher(stack=self.stack, policy=Adw.ViewSwitcherPolicy.WIDE)

        header = Adw.HeaderBar()
        header.set_title_widget(self.switcher)
        refresh_btn = Gtk.Button(label="Refresh")
        refresh_btn.connect("clicked", lambda *_: self._rebuild_pages())
        header.pack_end(refresh_btn)

        root.append(header)
        self.stack.set_vexpand(True)
        root.append(self.stack)

        self._load_gen = 0
        self._rebuild_pages()

    def _toast(self, text: str) -> None:
        self.toast_overlay.add_toast(Adw.Toast(title=text, timeout=4))

    def _clear_stack(self) -> None:
        while True:
            child = self.stack.get_first_child()
            if child is None:
                break
            self.stack.remove(child)

    def _rebuild_pages(self) -> None:
        self._load_gen += 1
        cur = self.stack.get_visible_child_name() or "overview"
        self._clear_stack()
        self.stack.add_titled_with_icon(self._build_overview_page(), "overview", "Overview", "computer-symbolic")
        self.stack.add_titled_with_icon(self._build_security_page(), "security", "Security", "security-high-symbolic")
        self.stack.add_titled_with_icon(self._build_dev_page(), "dev", "Dev & Labs", "applications-engineering-symbolic")
        self.stack.add_titled_with_icon(self._build_auth_page(), "auth", "Auth & RBAC", "dialog-password-symbolic")
        self.stack.add_titled_with_icon(self._build_modules_page(), "modules", "Modules", "system-software-install-symbolic")
        try:
            self.stack.set_visible_child_name(cur)
        except Exception:
            self.stack.set_visible_child_name("overview")

    def _wrap_scroll(self, content: Gtk.Widget) -> Gtk.ScrolledWindow:
        sw = Gtk.ScrolledWindow()
        sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        clamp = Adw.Clamp(maximum_size=900, margin_top=18, margin_bottom=18, margin_start=18, margin_end=18)
        clamp.set_child(content)
        sw.set_child(clamp)
        return sw

    def _build_overview_page(self) -> Gtk.Widget:
        snap = backend.get_overview_snapshot()
        rel = snap["release"]
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)

        hero = _make_card(
            f"{rel['name']} v{rel['version']}  •  {rel['base']}",
            f"Host: {snap['hostname']}  |  Kernel: {snap['kernel']}  |  Commit: {rel['commit']}",
        )
        pill = Gtk.Label(label=f"● {snap['mode'].upper()} MODE", xalign=0)
        pill.add_css_class(f"bd-pill-{snap['mode']}")
        pill.set_halign(Gtk.Align.START)
        hero.append(pill)
        box.append(hero)

        disk_card = _make_card(
            "Storage & Memory Health",
            f"Root (/): {snap['disk_pct']}% used ({snap['disk_free_gb']} GiB free of {snap['disk_total_gb']} GiB)   •   "
            f"RAM: {snap['mem_pct']}% ({snap['mem_used_gb']} / {snap['mem_total_gb']} GiB)",
        )
        dp = Gtk.ProgressBar(fraction=snap["disk_pct"] / 100.0, show_text=True, text=f"Root / : {snap['disk_pct']}%")
        disk_card.append(dp)
        if snap["disk_pct"] >= 90:
            w = Gtk.Label(label="⚠ Low disk space warning — free space before installing heavy packages.", xalign=0)
            w.add_css_class("bd-warn")
            disk_card.append(w)
        failed = snap["failed_units"]
        fl = Gtk.Label(
            label="Systemd units: All healthy (0 failed)" if not failed else f"Failed units: {', '.join(failed)}",
            xalign=0,
        )
        if failed:
            fl.add_css_class("bd-warn")
        disk_card.append(fl)
        box.append(disk_card)

        prof_card = _make_card(
            "Software Profile & Setup Reconciliation",
            "Checking software profile status in background…",
        )
        prof_sub_lbl = prof_card.get_last_child()
        prof_actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        prof_card.append(prof_actions)
        box.append(prof_card)

        ov_gen = self._load_gen

        def _populate_profile(prof: dict) -> bool:
            if ov_gen != self._load_gen:
                return False
            if prof["provisioning"]:
                sub_text = f"Preset: {prof['preset']}  •  Background provisioning is currently running…"
            elif prof["pending"]:
                sub_text = f"Preset: {prof['preset']}  •  {len(prof['pending'])} pending module(s): {', '.join(prof['pending'])}"
            elif prof["configured"]:
                sub_text = f"Preset: {prof['preset']}  •  All {len(prof['desired'])} desired module(s) installed and ready."
            else:
                sub_text = "No profile preset configured yet — pick a preset in the Modules tab or run First-Boot Setup."
            prof_sub_lbl.set_text(sub_text)
            while True:
                child = prof_actions.get_first_child()
                if child is None:
                    break
                prof_actions.remove(child)
            if prof["pending"] or prof["provisioning"]:
                if prof["pending"]:
                    ibtn = Gtk.Button(label="Install Pending Now")
                    ibtn.connect("clicked", lambda *_: _run_in_terminal("Install Pending Software", "sudo black-devin-ctl profile apply"))
                    prof_actions.append(ibtn)
                lbtn = Gtk.Button(label="View Provision Log")
                lbtn.connect("clicked", lambda *_: _run_in_terminal("Provision Log", "tail -n 60 -f /var/log/black-devin-provision.log"))
                prof_actions.append(lbtn)
            return False

        def _worker_profile() -> None:
            prof = backend.get_software_profile_status()
            GLib.idle_add(_populate_profile, prof)

        threading.Thread(target=_worker_profile, daemon=True).start()

        actions = _make_card("Quick Actions")
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        for label, cmd_title, cmd in [
            ("Run Doctor", "Black Devin Doctor", "sudo black-devin-ctl doctor"),
            ("Check OS Upgrade", "Check Upgrade", "black-devin-ctl upgrade --check"),
            ("Upgrade Base OS", "Upgrade Black Devin", "sudo black-devin-ctl upgrade --full"),
            ("Privacy Audit", "Privacy & Sovereignty Audit", "black-devin-ctl privacy-audit"),
            ("Panic Lock & Scrub", "Panic Lock", "/usr/local/bin/black-devin-panic"),
            ("Lynis Quick Audit", "Lynis Audit", "sudo lynis audit system --quick"),
        ]:
            btn = Gtk.Button(label=label)
            btn.connect("clicked", lambda *_, t=cmd_title, c=cmd: _run_in_terminal(t, c))
            row.append(btn)
        if shutil.which("timeshift-gtk"):
            ts_btn = Gtk.Button(label="Timeshift Snapshots")
            ts_btn.connect("clicked", lambda *_: _launch_detached(["pkexec", "timeshift-gtk"]))
            row.append(ts_btn)
        actions.append(row)
        box.append(actions)

        daily = _make_card("Quick Repair & Daily Tools", "One-click app store, isolated web apps, battery protection & hardware recovery")
        drow1 = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        for label, fn in [
            ("Open App Store", lambda: _launch_detached(["gnome-software"])),
            ("Create Web App", lambda: _run_in_terminal("Web App Builder", "read -r -p 'App name: ' N; read -r -p 'URL (https://...): ' U; black-devin-webapp create \"$N\" \"$U\"")),
            ("Enable Printing", lambda: _run_in_terminal("Enable Printing", "sudo black-devin-ctl repair printing-on")),
            ("Battery 80% Cap", lambda: _run_in_terminal("Battery 80% Cap", "sudo black-devin-ctl battery-cap set 80")),
        ]:
            b = Gtk.Button(label=label)
            b.connect("clicked", lambda *_, cb=fn: cb())
            drow1.append(b)
        drow2 = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        for label, fn in [
            ("Restart Wi-Fi / DNS", lambda: _run_in_terminal("Restart Network", "sudo black-devin-ctl repair network")),
            ("Restart Audio", lambda: _run_in_terminal("Restart Audio", "black-devin-ctl repair audio")),
            ("Clean Disk Space", lambda: _run_in_terminal("Clean Disk", "sudo black-devin-ctl repair disk")),
        ]:
            b = Gtk.Button(label=label)
            b.connect("clicked", lambda *_, cb=fn: cb())
            drow2.append(b)
        daily.append(drow1)
        daily.append(drow2)
        box.append(daily)
        return self._wrap_scroll(box)

    def _build_security_page(self) -> Gtk.Widget:
        snap = backend.get_overview_snapshot()
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)

        sec = _make_card(
            "Security Posture & Isolation Modes",
            f"AppArmor: {'Enabled' if snap['apparmor'] else 'Inactive'}  •  "
            f"UFW: {'Installed' if snap['ufw_installed'] else 'Missing'}  •  "
            f"Current Mode: {snap['mode'].upper()}",
        )
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        for mode, desc in [
            ("daily", "Switch to DAILY (strict default-deny)"),
            ("lab", "Switch to LAB (allow 10.99.0.0/24)"),
            ("tor", "Switch to TOR (SOCKS5 127.0.0.1:9050)"),
            ("airgap", "Switch to AIRGAP (zero outbound + radios off)"),
        ]:
            btn = Gtk.Button(label=mode.upper())
            btn.set_tooltip_text(desc)
            btn.connect("clicked", lambda *_, m=mode: (
                _run_in_terminal(f"Switch to {m.upper()} Mode", f"pkexec /usr/local/bin/black-devin-ctl mode {m}"),
                self._toast(f"Switching mode to {m.upper()}…"),
            ))
            row.append(btn)
        sec.append(row)
        box.append(sec)

        tools = _make_card("Defense & Hardening Tools", "On-demand scanners and firewall verification")
        trow = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        for label, title, cmd in [
            ("ClamAV Scan /home", "ClamAV Scan", "clamscan -r --bell -i $HOME"),
            ("UFW Status", "UFW Status", "sudo ufw status verbose"),
            ("Adlab Egress Rule", "Adlab NFT", "sudo nft list table inet black_devin_adlab_egress"),
            ("Verify Debsums", "Debsums", "sudo debsums -s"),
        ]:
            b = Gtk.Button(label=label)
            b.connect("clicked", lambda *_, t=title, c=cmd: _run_in_terminal(t, c))
            trow.append(b)
        tools.append(trow)
        box.append(tools)

        priv = _make_card("Privacy, Vaults & App Firewall", "Opt-in outbound firewall and encrypted workspace utilities")
        prow = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        for label, cb in [
            ("Start OpenSnitch UI", lambda: _launch_detached(["sh", "-c", "pkexec systemctl start opensnitch && exec opensnitch-ui"])),
            ("Stop OpenSnitch", lambda: _run_in_terminal("Stop OpenSnitch", "sudo systemctl disable --now opensnitch opensnitchd")),
            ("Safe Enable USBGuard", lambda: _run_in_terminal("USBGuard Setup", "sudo black-devin-ctl usbguard-init")),
            ("VPN Kill-Switch", lambda: _run_in_terminal("VPN Kill-Switch", "black-devin-ctl vpn-killswitch status")),
            ("SiriKali Vaults", lambda: _launch_detached(["sirikali"])),
            ("Vorta Backups", lambda: _launch_detached(["vorta"])),
        ]:
            b = Gtk.Button(label=label)
            b.connect("clicked", lambda *_, fn=cb: fn())
            prow.append(b)
        priv.append(prow)
        hwrow = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        for label, cb in [
            ("Cam Off", lambda: _run_in_terminal("Webcam Off", "sudo black-devin-ctl hardware-privacy cam-off")),
            ("Cam On", lambda: _run_in_terminal("Webcam On", "sudo black-devin-ctl hardware-privacy cam-on")),
            ("Mic Mute", lambda: _run_in_terminal("Mic Mute", "black-devin-ctl hardware-privacy mic-mute")),
            ("Mic Unmute", lambda: _run_in_terminal("Mic Unmute", "black-devin-ctl hardware-privacy mic-unmute")),
            ("OnionShare", lambda: _launch_detached(["onionshare"])),
            ("Seahorse GPG", lambda: _launch_detached(["seahorse"])),
        ]:
            b = Gtk.Button(label=label)
            b.connect("clicked", lambda *_, fn=cb: fn())
            hwrow.append(b)
        priv.append(hwrow)
        box.append(priv)
        return self._wrap_scroll(box)

    def _build_dev_page(self) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        launch = _make_card("One-Click AppSec, QA & Lab Launchers")
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        for label, fn in [
            ("Offline CyberChef", lambda: _launch_detached(["/usr/local/bin/cyberchef"])),
            ("Firefox Cyber Lab", lambda: _launch_detached(["/usr/local/bin/firefox-lab"])),
            ("Start mitmweb :8080", lambda: _run_in_terminal("mitmweb :8080", "mitmweb --listen-host 127.0.0.1 --listen-port 8080")),
            ("Adlab Status", lambda: _run_in_terminal("Adlab Status", "adlab status")),
            ("Android AVD Lab", lambda: _run_in_terminal("Android AVD", "adlab-avd status")),
            ("Ollama Local AI", lambda: _run_in_terminal("Ollama Local AI", "if ! command -v ollama >/dev/null 2>&1; then sudo black-devin-setup local-ai; fi; if command -v ollama >/dev/null 2>&1; then sudo systemctl start ollama.service || true; ollama --version; ollama list || true; echo 'Run: ollama run llama3.2:3b'; fi")),
            ("Kali Isolated Lab", lambda: _run_in_terminal("Kali Isolated Lab", "black-devin-ctl lab create pentest --image kali --isolated || true; black-devin-ctl lab enter pentest")),
            ("Sync QA & DFIR Packs", lambda: _run_in_terminal("Sync QA & DFIR Packs", "sudo black-devin-ctl sync-tools")),
        ]:
            b = Gtk.Button(label=label)
            b.connect("clicked", lambda *_, cb=fn: cb())
            row.append(b)
        launch.append(row)
        box.append(launch)

        matrix = _make_card("Installed Toolchain Matrix")
        lb = Gtk.ListBox()
        lb.add_css_class("boxed-list")
        loading = Adw.ActionRow()
        loading.set_use_markup(False)
        loading.set_title("Scanning installed toolchains…")
        loading.set_subtitle("Running probes in background so UI stays responsive")
        lb.append(loading)
        matrix.append(lb)
        box.append(matrix)

        gen = self._load_gen

        def _populate(rows: list[tuple[str, str]]) -> bool:
            if gen != self._load_gen:
                return False
            while True:
                child = lb.get_first_child()
                if child is None:
                    break
                lb.remove(child)
            for name, ver in rows:
                ar = Adw.ActionRow()
                ar.set_use_markup(False)
                ar.set_title(name)
                ar.set_subtitle(ver)
                lb.append(ar)
            return False

        def _worker() -> None:
            rows = backend.get_toolchain_matrix()
            GLib.idle_add(_populate, rows)

        threading.Thread(target=_worker, daemon=True).start()
        return self._wrap_scroll(box)

    def _build_auth_page(self) -> Gtk.Widget:
        rbac = backend.get_current_user_rbac()
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        card = _make_card(
            f"Current Account: {rbac['username']}",
            f"{rbac['tier']}\nGroups: {', '.join(rbac['groups']) or '(primary only)'}",
        )
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        u = rbac["username"]
        for label, title, cmd in [
            ("Auth Status", "Auth Status", "black-devin-ctl auth status"),
            ("Enroll TOTP MFA", "Enroll TOTP", f"sudo black-devin-ctl auth enable-totp {u}"),
            ("Enroll FIDO2 Key", "Enroll FIDO2", f"sudo black-devin-ctl auth enable-fido2 {u}"),
            ("Set GRUB Password", "GRUB Password", "sudo black-devin-ctl grub-password"),
            ("Re-Open Setup Wizard", "OOBE", "black-devin-oobe --force"),
        ]:
            b = Gtk.Button(label=label)
            b.connect("clicked", lambda *_, t=title, c=cmd: (
                _launch_detached(["/usr/local/bin/black-devin-oobe", "--force"]) if c.startswith("black-devin-oobe")
                else _run_in_terminal(t, c)
            ))
            row.append(b)
        card.append(row)
        box.append(card)
        return self._wrap_scroll(box)

    def _build_modules_page(self) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        preset_card = _make_card(
            "One-Click Role Presets",
            "Save a declarative preset so any skipped/offline apps install automatically on your next upgrade.",
        )
        prow = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        for label, pid in [
            ("Full-Stack Developer", "developer"),
            ("Cyber & DFIR Pro", "cyber-pro"),
            ("Complete Workstation", "full-workstation"),
        ]:
            pb = Gtk.Button(label=label)
            pb.connect("clicked", lambda *_, p=pid, lbl=label: (
                _run_in_terminal(f"Apply Preset: {lbl}", f"sudo black-devin-ctl profile set-preset {p} && sudo black-devin-ctl profile apply"),
                self._toast(f"Applying {lbl} preset…"),
            ))
            prow.append(pb)
        papply = Gtk.Button(label="Install Pending")
        papply.connect("clicked", lambda *_: _run_in_terminal("Install Pending Modules", "sudo black-devin-ctl profile apply"))
        prow.append(papply)
        preset_card.append(prow)
        box.append(preset_card)

        card = _make_card(
            "On-Demand Software Modules (black-devin-setup)",
            "Install optional heavy developer, E2E testing, API, cloud, and AppSec tools anytime.",
        )
        lb = Gtk.ListBox()
        lb.add_css_class("boxed-list")
        loading = Adw.ActionRow()
        loading.set_use_markup(False)
        loading.set_title("Checking installed modules…")
        loading.set_subtitle("Probing APT, Flatpak, and toolchain binaries in background")
        lb.append(loading)
        card.append(lb)
        box.append(card)

        gen = self._load_gen

        def _populate_mods(mods: list[dict]) -> bool:
            if gen != self._load_gen:
                return False
            while True:
                child = lb.get_first_child()
                if child is None:
                    break
                lb.remove(child)
            for m in mods:
                ar = Adw.ActionRow()
                ar.set_use_markup(False)
                ar.set_title(m["title"])
                ar.set_subtitle(m["description"])
                if m["installed"]:
                    tag = Gtk.Label(label="Installed")
                    tag.add_css_class("bd-pill-daily")
                    ar.add_suffix(tag)
                else:
                    btn = Gtk.Button(label="Install", valign=Gtk.Align.CENTER)
                    btn.connect("clicked", lambda *_, mid=m["id"], title=m["title"]: (
                        _run_in_terminal(f"Install {title}", f"sudo black-devin-setup {mid}"),
                        self._toast(f"Installing {title}…"),
                    ))
                    ar.add_suffix(btn)
                lb.append(ar)
            return False

        def _worker_mods() -> None:
            mods = backend.get_setup_modules()
            GLib.idle_add(_populate_mods, mods)

        threading.Thread(target=_worker_mods, daemon=True).start()
        return self._wrap_scroll(box)


class ControlCenterApp(Adw.Application):
    def __init__(self) -> None:
        super().__init__(application_id="org.blackdevin.ControlCenter")

    def do_activate(self) -> None:
        Adw.StyleManager.get_default().set_color_scheme(Adw.ColorScheme.FORCE_DARK)
        win = self.props.active_window
        if not win:
            win = ControlCenterWindow(self)
        win.present()


def run_gui() -> int:
    app = ControlCenterApp()
    return app.run(sys.argv[:1])
