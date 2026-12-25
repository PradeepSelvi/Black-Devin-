"""GTK4 + Libadwaita 9-step First-Boot OOBE Wizard for Black Devin."""

from __future__ import annotations

import os
import shlex
import shutil
import subprocess
import threading
from typing import Any

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, GLib, Gtk, Pango  # noqa: E402

import backend  # noqa: E402
from style import OOBE_CSS  # noqa: E402

LOGO_PATH = "/usr/share/pixmaps/black-devin-logo.png"

STEPS: list[tuple[str, str]] = [
    ("welcome", "Welcome"),
    ("locale", "Region & Keyboard"),
    ("network", "Network & Privacy"),
    ("storage", "Storage & Snapshots"),
    ("security", "Security & Mode"),
    ("account", "Account & MFA"),
    ("appearance", "Appearance & Shell"),
    ("apps", "Dev & Cyber Apps"),
    ("summary", "Review & Finish"),
]

DOT_OPTIONS = [
    ("opportunistic", "Opportunistic (Recommended)"),
    ("yes", "Strict (Require TLS)"),
    ("no", "Disabled (Standard DNS)"),
]

THEME_OPTIONS = [
    ("Orchis-Dark-Compact", "Orchis Dark Compact (Default)"),
    ("Orchis-Dark", "Orchis Dark (Spacious)"),
    ("Arc-Dark", "Arc Dark (Classic)"),
]

DOCK_OPTIONS = [
    (1, "Auto-Hide Intelligently (Default)"),
    (0, "Always Visible"),
    (2, "Always Auto-Hide"),
]

TIER_OPTIONS = [
    ("standard", "Tier 3 — Standard (Least Privilege)"),
    ("operator", "Tier 2 — Operator (Lab & Network Tools)"),
    ("admin", "Tier 1 — Admin (Full sudo + UAC)"),
]


def _make_badge(text: str, kind: str = "info") -> Gtk.Label:
    lbl = Gtk.Label(label=text)
    lbl.add_css_class(f"bd-badge-{kind}")
    lbl.set_valign(Gtk.Align.CENTER)
    return lbl


def _make_page_header(title: str, subtitle: str) -> Gtk.Box:
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    box.set_margin_bottom(8)
    t = Gtk.Label(label=title, xalign=0.0)
    t.add_css_class("bd-hero-title")
    t.set_wrap(True)
    s = Gtk.Label(label=subtitle, xalign=0.0)
    s.add_css_class("bd-hero-sub")
    s.set_wrap(True)
    box.append(t)
    box.append(s)
    return box


def _launch_detached(cmd: list[str]) -> bool:
    try:
        subprocess.Popen(cmd, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except OSError:
        return False


def _launch_in_terminal(title: str, shell_cmd: str) -> bool:
    if shutil.which("xfce4-terminal"):
        return _launch_detached(["xfce4-terminal", "--hold", "-T", title, "-e", f"bash -c {shlex.quote(shell_cmd)}"])
    if shutil.which("x-terminal-emulator"):
        return _launch_detached(["x-terminal-emulator", "-e", "bash", "-c", f"{shell_cmd}; echo; read -rp 'Press Enter to close...' _"])
    return False


class WifiPasswordDialog(Adw.Window):
    """Modal password prompt for WPA/Enterprise Wi-Fi networks."""

    def __init__(self, parent: Gtk.Window, ssid: str, on_submit: Any) -> None:
        super().__init__(transient_for=parent, modal=True, title=f"Connect to {ssid}")
        self.set_default_size(400, 210)
        self.set_resizable(False)
        self.add_css_class("bd-oobe-window")
        self._on_submit = on_submit

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        root.append(Adw.HeaderBar())

        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        body.set_margin_top(16)
        body.set_margin_bottom(18)
        body.set_margin_start(20)
        body.set_margin_end(20)

        lbl = Gtk.Label(label=f"Enter the Wi-Fi passphrase for “{ssid}”:", xalign=0.0)
        lbl.set_wrap(True)
        body.append(lbl)

        group = Adw.PreferencesGroup()
        self.pw_row = Adw.PasswordEntryRow(title="Passphrase")
        self.pw_row.connect("entry-activated", self._submit)
        group.add(self.pw_row)
        body.append(group)

        btns = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10, halign=Gtk.Align.END)
        cancel = Gtk.Button(label="Cancel")
        cancel.add_css_class("bd-secondary-btn")
        cancel.connect("clicked", lambda *_: self.close())
        connect_btn = Gtk.Button(label="Connect")
        connect_btn.add_css_class("bd-primary-cta")
        connect_btn.connect("clicked", self._submit)
        btns.append(cancel)
        btns.append(connect_btn)
        body.append(btns)

        root.append(body)
        self.set_content(root)

    def _submit(self, *_args: Any) -> None:
        pw = self.pw_row.get_text()
        self.close()
        self._on_submit(pw)


class BlackDevinOobeWindow(Adw.ApplicationWindow):
    def __init__(self, app: Adw.Application, first_boot: bool = False) -> None:
        super().__init__(application=app, title="Black Devin Setup Wizard")
        self.first_boot = first_boot
        self.set_default_size(1020, 680)
        self.set_size_request(860, 560)
        self.add_css_class("bd-oobe-window")
        if os.path.isfile(LOGO_PATH):
            self.set_icon_name("black-devin-logo")
        if self.first_boot:
            self.set_deletable(False)
            self.set_decorated(False)
            self.connect("close-request", self._on_first_boot_close_request)
            self.connect("map", lambda *_: GLib.idle_add(lambda: (self.fullscreen(), False)[1]))
            self.fullscreen()

        # Gather system snapshot once (fast stdlib + short timeouts)
        self.release = backend.get_release_info()
        self.sysinfo = backend.get_system_info()
        self.locale_state = backend.get_current_locale_state()
        self.all_timezones = backend.list_timezones()
        self.net_state = backend.get_network_status()
        self.storage_state = backend.get_storage_inventory()
        self.sec_state = backend.get_security_posture()
        self.user_info = backend.get_current_user_info()
        self.app_state = backend.get_appearance_state()
        self.setup_modules = backend.get_setup_modules_status()
        self.software_profile = backend.get_software_profile()

        # Wizard mutable state
        self.step_idx = 0
        self.visited_max = 0
        self.busy = False
        self._username_edited = False
        self._preset_syncing = False
        self.selected_mode = self.sec_state["mode"]
        self.selected_preset = self.software_profile.get("preset", "minimal")
        if self.selected_preset not in {p["id"] for p in backend.SOFTWARE_PRESETS}:
            self.selected_preset = "minimal"
        self.filtered_timezones = list(self.all_timezones)
        self.module_switches: dict[str, Adw.SwitchRow] = {}
        self.step_buttons: list[tuple[Gtk.Button, Gtk.Label]] = []
        self.wifi_rows: list[Gtk.Widget] = []
        self.summary_rows: list[Gtk.Widget] = []

        self._build_layout()
        self._go_to_step(0)

    def _on_first_boot_close_request(self, *_args: Any) -> bool:
        if self.first_boot and not backend.SYSTEM_SENTINEL_PATH.is_file():
            return True
        return False

    def _toast(self, message: str, timeout: int = 4) -> None:
        t = Adw.Toast(title=message, timeout=timeout)
        self.toast_overlay.add_toast(t)

    def _build_layout(self) -> None:
        outer = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)

        # ---- Left Sidebar ----
        sidebar = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        sidebar.set_size_request(250, -1)
        sidebar.add_css_class("bd-sidebar")

        brand = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        brand.set_margin_bottom(8)
        if os.path.isfile(LOGO_PATH):
            logo = Gtk.Image.new_from_file(LOGO_PATH)
            logo.set_pixel_size(42)
            brand.append(logo)
        bt = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        title_lbl = Gtk.Label(label=self.release["name"], xalign=0.0)
        title_lbl.add_css_class("bd-brand-title")
        sub_lbl = Gtk.Label(label=f"v{self.release['version']} • {self.release['debian_base']}", xalign=0.0)
        sub_lbl.add_css_class("bd-brand-sub")
        bt.append(title_lbl)
        bt.append(sub_lbl)
        brand.append(bt)
        sidebar.append(brand)

        pill_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        pill_row.set_margin_bottom(14)
        mode_text = "LIVE SESSION" if self.sysinfo["is_live"] else "INSTALLED OS"
        pill_row.append(_make_badge(mode_text, "warn" if self.sysinfo["is_live"] else "ok"))
        pill_row.append(_make_badge(self.sysinfo["firmware"], "info"))
        sidebar.append(pill_row)

        for idx, (_key, label) in enumerate(STEPS):
            btn = Gtk.Button()
            btn.add_css_class("bd-step-btn")
            row_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            glyph = Gtk.Label(label="○")
            glyph.add_css_class("bd-step-glyph")
            txt = Gtk.Label(label=label, xalign=0.0)
            row_box.append(glyph)
            row_box.append(txt)
            btn.set_child(row_box)
            btn.connect("clicked", lambda _b, i=idx: self._go_to_step(i))
            sidebar.append(btn)
            self.step_buttons.append((btn, glyph))

        spacer = Gtk.Box()
        spacer.set_vexpand(True)
        sidebar.append(spacer)

        foot = Gtk.Label(label="Re-run anytime:\nblack-devin-ctl oobe", xalign=0.0)
        foot.add_css_class("bd-muted")
        foot.set_margin_start(6)
        sidebar.append(foot)

        outer.append(sidebar)

        # ---- Right Main Column ----
        main_col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        main_col.set_hexpand(True)

        header = Adw.HeaderBar()
        header.set_show_title(True)
        if self.first_boot:
            header.set_show_end_title_buttons(False)
            header.set_show_start_title_buttons(False)
            pwr_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            reb_btn = Gtk.Button(label="Restart")
            reb_btn.add_css_class("bd-ghost-btn")
            reb_btn.connect("clicked", lambda *_: _launch_detached(["sudo", "-n", "/usr/bin/systemctl", "reboot"]))
            off_btn = Gtk.Button(label="Shut Down")
            off_btn.add_css_class("bd-ghost-btn")
            off_btn.connect("clicked", lambda *_: _launch_detached(["sudo", "-n", "/usr/bin/systemctl", "poweroff"]))
            pwr_box.append(reb_btn)
            pwr_box.append(off_btn)
            header.pack_end(pwr_box)
        self.header_title = Adw.WindowTitle(title="Welcome", subtitle="Step 1 of 9")
        header.set_title_widget(self.header_title)
        main_col.append(header)

        self.progress = Gtk.ProgressBar()
        self.progress.add_css_class("bd-progress")
        main_col.append(self.progress)

        self.toast_overlay = Adw.ToastOverlay()
        self.toast_overlay.set_vexpand(True)

        self.stack = Gtk.Stack()
        self.stack.set_transition_type(Gtk.StackTransitionType.SLIDE_LEFT_RIGHT)
        self.stack.set_transition_duration(220)

        builders = [
            self._build_welcome_page,
            self._build_locale_page,
            self._build_network_page,
            self._build_storage_page,
            self._build_security_page,
            self._build_account_page,
            self._build_appearance_page,
            self._build_apps_page,
            self._build_summary_page,
        ]
        for (key, _label), builder in zip(STEPS, builders):
            page = builder()
            scrolled = Gtk.ScrolledWindow()
            scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
            clamp = Adw.Clamp(maximum_size=700, tightening_threshold=560)
            clamp.set_margin_top(22)
            clamp.set_margin_bottom(24)
            clamp.set_margin_start(24)
            clamp.set_margin_end(24)
            clamp.set_child(page)
            scrolled.set_child(clamp)
            self.stack.add_named(scrolled, key)

        self.toast_overlay.set_child(self.stack)
        main_col.append(self.toast_overlay)

        # ---- Bottom Nav Bar ----
        nav = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        nav.add_css_class("bd-nav-bar")

        self.skip_btn = Gtk.Button(label="Skip Setup")
        self.skip_btn.add_css_class("bd-ghost-btn")
        self.skip_btn.connect("clicked", self._on_skip_clicked)
        self.skip_btn.set_visible(not self.first_boot)
        nav.append(self.skip_btn)

        nav_spacer = Gtk.Box()
        nav_spacer.set_hexpand(True)
        nav.append(nav_spacer)

        self.back_btn = Gtk.Button(label="Back")
        self.back_btn.add_css_class("bd-secondary-btn")
        self.back_btn.connect("clicked", lambda *_: self._go_to_step(self.step_idx - 1))
        nav.append(self.back_btn)

        self.next_btn = Gtk.Button(label="Continue")
        self.next_btn.add_css_class("bd-primary-cta")
        self.next_btn.connect("clicked", self._on_next_clicked)
        nav.append(self.next_btn)

        main_col.append(nav)
        outer.append(main_col)
        self.set_content(outer)

    def _go_to_step(self, idx: int) -> None:
        if self.busy or idx < 0 or idx >= len(STEPS):
            return
        self.step_idx = idx
        if idx > self.visited_max:
            self.visited_max = idx
        key, label = STEPS[idx]
        if key == "summary":
            self._refresh_summary()
        self.stack.set_visible_child_name(key)
        self.header_title.set_title(label)
        self.header_title.set_subtitle(f"Step {idx + 1} of {len(STEPS)}")
        self.progress.set_fraction((idx + 1) / len(STEPS))
        self.back_btn.set_sensitive(idx > 0)
        if idx == len(STEPS) - 1:
            self.next_btn.set_label("Create Account & Launch Desktop" if self.first_boot else "Apply & Finish Setup")
        else:
            self.next_btn.set_label("Continue")

        for i, (btn, glyph) in enumerate(self.step_buttons):
            btn.remove_css_class("active")
            btn.remove_css_class("done")
            glyph.remove_css_class("active")
            glyph.remove_css_class("done")
            if i == idx:
                btn.add_css_class("active")
                glyph.add_css_class("active")
                glyph.set_label("●")
            elif i < self.visited_max:
                btn.add_css_class("done")
                glyph.add_css_class("done")
                glyph.set_label("✓")
            else:
                glyph.set_label("○")

    def _on_next_clicked(self, *_args: Any) -> None:
        if self.step_idx < len(STEPS) - 1:
            self._go_to_step(self.step_idx + 1)
        else:
            self._apply_and_finish()

    def _on_skip_clicked(self, *_args: Any) -> None:
        dlg = Gtk.AlertDialog(
            message="Skip Initial Setup?",
            detail="You can keep the default hardened Black Devin settings and re-run this wizard anytime via 'black-devin-ctl oobe'.",
            buttons=["Cancel", "Skip & Mark Done"],
            cancel_button=0,
            default_button=1,
        )

        def on_choice(dialog: Gtk.AlertDialog, res: Any) -> None:
            try:
                if dialog.choose_finish(res) == 1:
                    backend.mark_oobe_completed(self.release["version"])
                    self.close()
            except GLib.Error:
                pass

        dlg.choose(self, None, on_choice)

    # ------------------------------------------------------------------
    # Page 1: Welcome
    # ------------------------------------------------------------------
    def _build_welcome_page(self) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)

        hero = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=18)
        hero.add_css_class("bd-card")
        if os.path.isfile(LOGO_PATH):
            img = Gtk.Image.new_from_file(LOGO_PATH)
            img.set_pixel_size(72)
            hero.append(img)
        ht = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        ht.set_valign(Gtk.Align.CENTER)
        t = Gtk.Label(label=f"Welcome to {self.release['name']}", xalign=0.0)
        t.add_css_class("bd-hero-title")
        s = Gtk.Label(
            label="Let's configure your region, Wi-Fi, privacy, storage snapshots, security mode, MFA, desktop layout, and dev/cyber toolchains.",
            xalign=0.0,
        )
        s.add_css_class("bd-hero-sub")
        s.set_wrap(True)
        ht.append(t)
        ht.append(s)
        hero.append(ht)
        box.append(hero)

        if self.sysinfo["is_live"]:
            live_card = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)
            live_card.add_css_class("bd-card-highlight")
            lt = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            lt.set_hexpand(True)
            l_title = Gtk.Label(label="Booted in Live Session — Install to Disk or Try Live", xalign=0.0)
            l_title.add_css_class("bd-card-title")
            l_desc = Gtk.Label(
                label="Launch the branded Calamares installer to install Black Devin permanently with BIOS/UEFI/Secure Boot & optional LUKS encryption, or click Continue to customize this live session.",
                xalign=0.0,
            )
            l_desc.add_css_class("bd-muted")
            l_desc.set_wrap(True)
            lt.append(l_title)
            lt.append(l_desc)
            live_card.append(lt)

            inst_btn = Gtk.Button(label="Install to Disk")
            inst_btn.add_css_class("bd-primary-cta")
            inst_btn.set_valign(Gtk.Align.CENTER)
            inst_btn.connect("clicked", lambda *_: self._launch_installer())
            live_card.append(inst_btn)
            box.append(live_card)

        if self.sysinfo["is_live"] and not backend.is_persistent_live():
            ram_warn = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
            ram_warn.add_css_class("bd-card")
            rw_badge = _make_badge("RAM-ONLY", "warn")
            rw_lbl = Gtk.Label(
                label="Live ISO runs in RAM — setup choices reset on reboot unless you click 'Install to Disk' or boot 'persistent USB'.",
                xalign=0.0,
            )
            rw_lbl.add_css_class("bd-muted")
            rw_lbl.set_wrap(True)
            rw_lbl.set_hexpand(True)
            ram_warn.append(rw_badge)
            ram_warn.append(rw_lbl)
            box.append(ram_warn)

        hw = Adw.PreferencesGroup(title="System Overview")
        for title, val in [
            ("Release", f"{self.release['name']} v{self.release['version']} ({self.release['profile']} profile)"),
            ("Base & Kernel", f"Debian {self.release['debian_base']} • Linux {self.sysinfo['kernel']}"),
            ("Processor", self.sysinfo["cpu"]),
            ("Memory", f"{self.sysinfo['ram_gib']} GiB RAM"),
            ("Firmware & Host", f"{self.sysinfo['firmware']} • {self.sysinfo['hostname']} ({self.sysinfo['arch']})"),
        ]:
            row = Adw.ActionRow(title=title, subtitle=val)
            row.set_use_markup(False)
            hw.add(row)
        box.append(hw)
        return box

    def _launch_installer(self) -> None:
        if os.access("/usr/local/bin/install-black-devin", os.X_OK):
            if self.first_boot and os.geteuid() != 0:
                _launch_detached(["sudo", "-n", "-E", "/usr/local/bin/install-black-devin"])
            else:
                _launch_detached(["/usr/local/bin/install-black-devin"])
            self._toast("Launching Black Devin Calamares installer…")
        elif shutil.which("calamares"):
            _launch_detached([
                "pkexec", "env",
                "TMPDIR=/tmp", "TMP=/tmp", "TEMP=/tmp", "TEMPDIR=/tmp",
                "DEBIAN_FRONTEND=noninteractive",
                "NEEDRESTART_SUSPEND=1",
                "NEEDRESTART_MODE=l",
                "APT_LISTCHANGES_FRONTEND=none",
                "calamares",
            ])
            self._toast("Launching Calamares installer…")
        else:
            self._toast("Calamares installer is not installed in this image.")

    # ------------------------------------------------------------------
    # Page 2: Region & Keyboard
    # ------------------------------------------------------------------
    def _build_locale_page(self) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        box.append(_make_page_header(
            "Region, Keyboard & Time",
            "Choose your system language, test your keyboard layout live, and set your timezone.",
        ))

        loc_grp = Adw.PreferencesGroup(title="Language & Keyboard Layout")
        self.locale_combo = Adw.ComboRow(title="Language / Locale")
        loc_model = Gtk.StringList.new([f"{label} — {code}" for code, label in backend.DEFAULT_LOCALES])
        self.locale_combo.set_model(loc_model)
        cur_loc = self.locale_state["locale"]
        for i, (code, _) in enumerate(backend.DEFAULT_LOCALES):
            if code == cur_loc:
                self.locale_combo.set_selected(i)
                break
        loc_grp.add(self.locale_combo)

        self.keymap_combo = Adw.ComboRow(title="Keyboard Layout")
        km_model = Gtk.StringList.new([f"{label} ({code})" for code, label in backend.DEFAULT_KEYMAPS])
        self.keymap_combo.set_model(km_model)
        cur_km = self.locale_state["keymap"]
        for i, (code, _) in enumerate(backend.DEFAULT_KEYMAPS):
            if code == cur_km:
                self.keymap_combo.set_selected(i)
                break
        self.keymap_combo.connect("notify::selected", self._on_keymap_changed)
        loc_grp.add(self.keymap_combo)

        self.kb_test_row = Adw.EntryRow(title="Type here to test your keyboard layout")
        loc_grp.add(self.kb_test_row)
        box.append(loc_grp)

        tz_grp = Adw.PreferencesGroup(title="Timezone & Clock")
        self.tz_filter = Adw.EntryRow(title="Filter timezones (e.g. Kolkata, London, New_York)")
        self.tz_filter.connect("changed", self._on_tz_filter_changed)
        tz_grp.add(self.tz_filter)

        self.tz_combo = Adw.ComboRow(title="Timezone")
        self._populate_tz_combo(self.all_timezones, prefer=self.locale_state["timezone"])
        tz_grp.add(self.tz_combo)

        self.ntp_switch = Adw.SwitchRow(
            title="Automatic Network Time (NTP)",
            subtitle="Keep the system clock accurate via systemd-timesyncd",
        )
        self.ntp_switch.set_active(bool(self.locale_state["ntp"]))
        tz_grp.add(self.ntp_switch)
        box.append(tz_grp)
        return box

    def _on_keymap_changed(self, combo: Adw.ComboRow, _pspec: Any) -> None:
        idx = combo.get_selected()
        if 0 <= idx < len(backend.DEFAULT_KEYMAPS) and shutil.which("setxkbmap"):
            code = backend.DEFAULT_KEYMAPS[idx][0]
            _launch_detached(["setxkbmap", code])

    def _populate_tz_combo(self, tzs: list[str], prefer: str = "") -> None:
        self.filtered_timezones = tzs or ["UTC"]
        self.tz_combo.set_model(Gtk.StringList.new(self.filtered_timezones))
        sel = 0
        if prefer in self.filtered_timezones:
            sel = self.filtered_timezones.index(prefer)
        self.tz_combo.set_selected(sel)

    def _on_tz_filter_changed(self, entry: Adw.EntryRow) -> None:
        q = entry.get_text().strip().lower()
        cur_tz = self._selected_timezone()
        matches = [t for t in self.all_timezones if q in t.lower()] if q else list(self.all_timezones)
        self._populate_tz_combo(matches[:200] if len(matches) > 200 else matches, prefer=cur_tz)

    def _selected_locale(self) -> str:
        idx = self.locale_combo.get_selected()
        return backend.DEFAULT_LOCALES[idx][0] if 0 <= idx < len(backend.DEFAULT_LOCALES) else "en_US.UTF-8"

    def _selected_keymap(self) -> str:
        idx = self.keymap_combo.get_selected()
        return backend.DEFAULT_KEYMAPS[idx][0] if 0 <= idx < len(backend.DEFAULT_KEYMAPS) else "us"

    def _selected_timezone(self) -> str:
        idx = self.tz_combo.get_selected()
        if 0 <= idx < len(self.filtered_timezones):
            return self.filtered_timezones[idx]
        return self.locale_state["timezone"]

    # ------------------------------------------------------------------
    # Page 3: Network & Privacy
    # ------------------------------------------------------------------
    def _build_network_page(self) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        box.append(_make_page_header(
            "Network, Wi-Fi & DNS Privacy",
            "Connect to Ethernet or Wi-Fi and tune MAC address randomization & DNS-over-TLS.",
        ))

        self.net_grp = Adw.PreferencesGroup(title="Active Network Interfaces")
        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        test_btn = Gtk.Button(label="Test Connectivity")
        test_btn.add_css_class("bd-secondary-btn")
        test_btn.connect("clicked", self._on_test_connectivity)
        btn_box.append(test_btn)
        if shutil.which("nm-connection-editor"):
            adv_btn = Gtk.Button(label="Advanced Editor")
            adv_btn.add_css_class("bd-secondary-btn")
            adv_btn.connect("clicked", lambda *_: _launch_detached(["nm-connection-editor"]))
            btn_box.append(adv_btn)
        self.net_grp.set_header_suffix(btn_box)

        self.conn_status_row = Adw.ActionRow(
            title="Internet Reachability",
            subtitle="Click 'Test Connectivity' to verify DNS & HTTPS egress",
        )
        self.conn_badge = _make_badge("READY", "info")
        self.conn_status_row.add_suffix(self.conn_badge)
        self.net_grp.add(self.conn_status_row)

        if self.net_state["devices"]:
            for d in self.net_state["devices"]:
                r = Adw.ActionRow(title=f"{d['device']} ({d['type']})", subtitle=f"State: {d['state']} • {d['connection']}")
                self.net_grp.add(r)
        else:
            self.net_grp.add(Adw.ActionRow(title="No active network interfaces detected"))
        box.append(self.net_grp)

        self.wifi_grp = Adw.PreferencesGroup(
            title="Wi-Fi Networks",
            description="Scan and connect via NetworkManager (works seamlessly with hidden MAC randomization).",
        )
        self.scan_btn = Gtk.Button(label="Scan Wi-Fi")
        self.scan_btn.add_css_class("bd-secondary-btn")
        self.scan_btn.connect("clicked", self._on_scan_wifi)
        self.wifi_grp.set_header_suffix(self.scan_btn)

        placeholder = Adw.ActionRow(
            title="No Wi-Fi scan run yet" if self.net_state["has_wifi"] else "No Wi-Fi adapter detected (Ethernet/VM mode)",
            subtitle="Click 'Scan Wi-Fi' to list nearby access points." if self.net_state["has_wifi"] else "You can still configure privacy toggles below.",
        )
        self.wifi_grp.add(placeholder)
        self.wifi_rows.append(placeholder)
        box.append(self.wifi_grp)

        priv_grp = Adw.PreferencesGroup(title="Network Privacy Hardening")
        self.mac_switch = Adw.SwitchRow(
            title="MAC Address Randomization",
            subtitle="Randomize Wi-Fi & Ethernet MAC addresses to prevent tracking across networks",
        )
        self.mac_switch.set_active(bool(self.net_state["mac_random"]))
        priv_grp.add(self.mac_switch)

        self.dot_combo = Adw.ComboRow(
            title="DNS-over-TLS (systemd-resolved)",
            subtitle="Encrypt DNS queries using Quad9 fallback (9.9.9.9)",
        )
        self.dot_combo.set_model(Gtk.StringList.new([lbl for _, lbl in DOT_OPTIONS]))
        for i, (code, _) in enumerate(DOT_OPTIONS):
            if code == self.net_state["dot_mode"]:
                self.dot_combo.set_selected(i)
                break
        priv_grp.add(self.dot_combo)
        box.append(priv_grp)
        return box

    def _on_test_connectivity(self, *_args: Any) -> None:
        self.conn_status_row.set_subtitle("Checking deb.debian.org:443…")

        def worker() -> None:
            ok, detail = backend.check_connectivity()

            def done() -> bool:
                self.conn_status_row.set_subtitle(detail)
                for cls in ("bd-badge-ok", "bd-badge-warn", "bd-badge-info"):
                    self.conn_badge.remove_css_class(cls)
                self.conn_badge.add_css_class("bd-badge-ok" if ok else "bd-badge-warn")
                self.conn_badge.set_label("ONLINE" if ok else "OFFLINE")
                return False

            GLib.idle_add(done)

        threading.Thread(target=worker, daemon=True).start()

    def _on_scan_wifi(self, *_args: Any) -> None:
        self.scan_btn.set_sensitive(False)
        self.scan_btn.set_label("Scanning…")

        def worker() -> None:
            nets = backend.scan_wifi(rescan=True)

            def done() -> bool:
                self.scan_btn.set_sensitive(True)
                self.scan_btn.set_label("Scan Wi-Fi")
                for w in self.wifi_rows:
                    self.wifi_grp.remove(w)
                self.wifi_rows.clear()
                if not nets:
                    row = Adw.ActionRow(title="No Wi-Fi networks found", subtitle="Ensure Wi-Fi radio is enabled or use Ethernet.")
                    self.wifi_grp.add(row)
                    self.wifi_rows.append(row)
                    return False
                for net in nets[:12]:
                    row = Adw.ActionRow(
                        title=net["ssid"],
                        subtitle=f"Signal: {net['signal']}% • Security: {net['security']}",
                    )
                    row.set_use_markup(False)
                    if net["in_use"]:
                        row.add_suffix(_make_badge("CONNECTED", "ok"))
                    else:
                        btn = Gtk.Button(label="Connect")
                        btn.add_css_class("bd-secondary-btn")
                        btn.set_valign(Gtk.Align.CENTER)
                        btn.connect("clicked", lambda _b, n=net: self._prompt_connect_wifi(n))
                        row.add_suffix(btn)
                    self.wifi_grp.add(row)
                    self.wifi_rows.append(row)
                return False

            GLib.idle_add(done)

        threading.Thread(target=worker, daemon=True).start()

    def _prompt_connect_wifi(self, net: dict[str, Any]) -> None:
        def do_connect(pw: str | None) -> None:
            self._toast(f"Connecting to {net['ssid']}…")

            def worker() -> None:
                ok, msg = backend.connect_wifi(net["ssid"], pw)
                GLib.idle_add(lambda: (self._toast(msg), self._on_scan_wifi() if ok else None, False)[2])

            threading.Thread(target=worker, daemon=True).start()

        if net["secure"]:
            WifiPasswordDialog(self, net["ssid"], do_connect).present()
        else:
            do_connect(None)

    def _selected_dot(self) -> str:
        idx = self.dot_combo.get_selected()
        return DOT_OPTIONS[idx][0] if 0 <= idx < len(DOT_OPTIONS) else "opportunistic"

    # ------------------------------------------------------------------
    # Page 4: Storage & Snapshots
    # ------------------------------------------------------------------
    def _build_storage_page(self) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        box.append(_make_page_header(
            "Storage, Disks & Snapshots",
            "Inspect physical drives, ZRAM compressed swap, SSD TRIM, and Timeshift system restore points.",
        ))

        disk_grp = Adw.PreferencesGroup(title="Detected Drives")
        if shutil.which("gparted"):
            gp_btn = Gtk.Button(label="Open GParted")
            gp_btn.add_css_class("bd-secondary-btn")
            gp_cmd = ["sudo", "-n", "-E", "gparted"] if (self.first_boot and os.geteuid() != 0) else ["pkexec", "gparted"]
            gp_btn.connect("clicked", lambda *_: _launch_detached(gp_cmd))
            disk_grp.set_header_suffix(gp_btn)
        if self.storage_state["disks"]:
            for d in self.storage_state["disks"]:
                disk_grp.add(Adw.ActionRow(title=f"{d['name']} — {d['model']}", subtitle=f"Size: {d['size']} • Bus: {d['tran']}"))
        else:
            disk_grp.add(Adw.ActionRow(title="No block disks detected"))
        box.append(disk_grp)

        mnt_grp = Adw.PreferencesGroup(title="Mounted Filesystems")
        if self.storage_state["mounts"]:
            for m in self.storage_state["mounts"]:
                mnt_grp.add(Adw.ActionRow(
                    title=f"{m['mountpoint']} ({m['fstype']})",
                    subtitle=f"{m['device']} • Free: {m['avail']} of {m['size']} (Used: {m['use_pct']})",
                ))
        else:
            mnt_grp.add(Adw.ActionRow(title="No mounted filesystems reported"))
        box.append(mnt_grp)

        perf_grp = Adw.PreferencesGroup(title="Memory Swap, TRIM & Timeshift")
        z_row = Adw.ActionRow(title="ZRAM Compressed Swap (zstd)", subtitle=self.storage_state["zram"])
        z_row.add_suffix(_make_badge("ACTIVE" if "zram" in self.storage_state["zram"].lower() else "INFO", "ok" if "zram" in self.storage_state["zram"].lower() else "warn"))
        perf_grp.add(z_row)

        tr_row = Adw.ActionRow(title="Periodic SSD TRIM (fstrim.timer)", subtitle="Maintains NVMe/SSD endurance and speed")
        tr_row.add_suffix(_make_badge("ENABLED" if self.storage_state["fstrim_enabled"] else "OFF", "ok" if self.storage_state["fstrim_enabled"] else "warn"))
        perf_grp.add(tr_row)

        ts_row = Adw.ActionRow(
            title="Timeshift Snapshots",
            subtitle=f"Root filesystem: {self.storage_state['root_fstype']} • {'Ready for Btrfs/RSYNC snapshots' if self.storage_state['timeshift_available'] else 'Not installed'}",
        )
        if shutil.which("timeshift-gtk"):
            ts_btn = Gtk.Button(label="Configure")
            ts_btn.add_css_class("bd-secondary-btn")
            ts_btn.set_valign(Gtk.Align.CENTER)
            ts_cmd = ["sudo", "-n", "-E", "timeshift-gtk"] if (self.first_boot and os.geteuid() != 0) else ["pkexec", "timeshift-gtk"]
            ts_btn.connect("clicked", lambda *_: _launch_detached(ts_cmd))
            ts_row.add_suffix(ts_btn)
        perf_grp.add(ts_row)

        self.snapshot_switch = Adw.SwitchRow(
            title="Create Initial Baseline Snapshot on Finish",
            subtitle="Takes a recovery snapshot once setup completes (disabled in Live Session)",
        )
        can_snap = (not self.sysinfo["is_live"]) and self.storage_state["timeshift_available"]
        self.snapshot_switch.set_sensitive(can_snap)
        self.snapshot_switch.set_active(False)
        perf_grp.add(self.snapshot_switch)
        box.append(perf_grp)

        if self.sysinfo["is_live"]:
            inst_row = Adw.ActionRow(
                title="Want to install Black Devin permanently?",
                subtitle="Calamares supports Btrfs @/@home with zstd compression, ext4, and LUKS encryption.",
            )
            ib = Gtk.Button(label="Launch Installer")
            ib.add_css_class("bd-primary-cta")
            ib.set_valign(Gtk.Align.CENTER)
            ib.connect("clicked", lambda *_: self._launch_installer())
            inst_row.add_suffix(ib)
            ig = Adw.PreferencesGroup()
            ig.add(inst_row)
            box.append(ig)
        return box

    # ------------------------------------------------------------------
    # Page 5: Security & Mode
    # ------------------------------------------------------------------
    def _build_security_page(self) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        box.append(_make_page_header(
            "Security Posture & Operational Mode",
            "Choose your default firewall profile and inspect Black Devin's active hardening controls.",
        ))

        posture = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        posture.append(_make_badge("AppArmor: ON" if self.sec_state["apparmor"] else "AppArmor: OFF", "ok" if self.sec_state["apparmor"] else "warn"))
        posture.append(_make_badge("UFW: ENABLED" if self.sec_state["ufw"] else "UFW: CHECK", "ok" if self.sec_state["ufw"] else "warn"))
        posture.append(_make_badge("auditd: ACTIVE" if self.sec_state["auditd"] else "auditd: OFF", "ok" if self.sec_state["auditd"] else "warn"))
        box.append(posture)

        mode_grp = Adw.PreferencesGroup(title="Default Operational Mode")
        modes = [
            ("daily", "Daily Privacy Mode (Recommended)", "Strict UFW deny-incoming, lab subnets closed, Tor stopped."),
            ("lab", "Cyber Range Lab Mode", "Permits isolated KVM lab subnets (10.99.0.0/24 & 192.168.122.0/24)."),
            ("tor", "Tor Opt-In Mode", "Starts local Tor SOCKS5 proxy at 127.0.0.1:9050 for torsocks/proxychains4."),
        ]
        first_check: Gtk.CheckButton | None = None
        for key, title, desc in modes:
            row = Adw.ActionRow(title=title, subtitle=desc)
            chk = Gtk.CheckButton()
            if first_check is None:
                first_check = chk
            else:
                chk.set_group(first_check)
            chk.set_active(key == self.selected_mode)
            chk.set_valign(Gtk.Align.CENTER)
            chk.connect("toggled", lambda c, k=key: setattr(self, "selected_mode", k) if c.get_active() else None)
            row.add_prefix(chk)
            row.set_activatable_widget(chk)
            mode_grp.add(row)
        box.append(mode_grp)

        svc_grp = Adw.PreferencesGroup(title="Updates & Network Services")
        self.updates_switch = Adw.SwitchRow(
            title="Automatic Security Updates",
            subtitle="Keep Debian 13 security patches applied automatically (unattended-upgrades)",
        )
        self.updates_switch.set_active(bool(self.sec_state["auto_updates"]))
        svc_grp.add(self.updates_switch)

        self.avahi_switch = Adw.SwitchRow(
            title="Avahi mDNS Local Discovery",
            subtitle="Disabled by default so your hostname is not broadcast on public LAN/Wi-Fi",
        )
        self.avahi_switch.set_active(bool(self.sec_state["avahi"]))
        svc_grp.add(self.avahi_switch)

        self.lab_net_switch = Adw.SwitchRow(
            title="Auto-Start Air-Gapped KVM Network (lab-isolated)",
            subtitle="Brings up the isolated 10.99.0.0/24 cyber range bridge on boot",
        )
        self.lab_net_switch.set_sensitive(bool(self.sec_state["virsh_available"]))
        self.lab_net_switch.set_active(bool(self.sec_state["lab_net_autostart"]))
        svc_grp.add(self.lab_net_switch)
        box.append(svc_grp)
        return box

    # ------------------------------------------------------------------
    # Page 6: Account, RBAC Tiers & MFA
    # ------------------------------------------------------------------
    def _build_account_page(self) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        if self.first_boot:
            box.append(_make_page_header(
                "Create Your Account",
                "Set up your personal user account, computer name, password, and privilege tier.",
            ))

            owner_grp = Adw.PreferencesGroup(
                title="Your Personal Account (Required)",
                description="This replaces any temporary setup account. All future logins use only your account.",
            )
            self.pu_fullname = Adw.EntryRow(title="Full Name (e.g. Pradeep Kumar)")
            self.pu_name = Adw.EntryRow(title="Username (lowercase, no spaces)")
            self.pu_host = Adw.EntryRow(title="Computer Name (Hostname)")
            self.pu_host.set_text(self.sysinfo["hostname"] or "black-devin")
            self.pu_tier = Adw.ComboRow(title="Privilege Tier")
            self.pu_tier.set_model(Gtk.StringList.new([lbl for _, lbl in TIER_OPTIONS]))
            self.pu_tier.set_selected(2)  # Default to Tier 1 Admin (primary owner)
            self.pu_pw = Adw.PasswordEntryRow(title="Password (min 12 chars, 3 classes)")
            self.pu_pw2 = Adw.PasswordEntryRow(title="Confirm Password")
            self.pu_hint = Adw.ActionRow(
                title="Account Validation",
                subtitle="Enter your name, username, hostname, and a strong password to continue.",
            )

            self.pu_fullname.connect("changed", self._on_fullname_changed)
            self.pu_name.connect("changed", self._on_username_changed)
            for entry in (self.pu_host, self.pu_pw, self.pu_pw2):
                entry.connect("changed", lambda *_: self._update_primary_user_hint())

            for w in (self.pu_fullname, self.pu_name, self.pu_host, self.pu_tier, self.pu_pw, self.pu_pw2, self.pu_hint):
                owner_grp.add(w)
            box.append(owner_grp)

            mfa_note = Adw.PreferencesGroup(title="Security Policy & Post-Setup MFA")
            mfa_note.add(Adw.ActionRow(
                title="Hardened Authentication Enabled",
                subtitle="pwquality (minlen=12, minclass=3) • pam_faillock lockout • sudo UAC 5m timeout & I/O logging",
            ))
            mfa_note.add(Adw.ActionRow(
                title="TOTP 2FA & FIDO2 / YubiKey Ready",
                subtitle="Enroll anytime after desktop launch via: black-devin-ctl auth enable-totp <you>",
            ))
            box.append(mfa_note)
            # Keep dummy reference for shared code paths
            self.create_user_switch = None
            return box

        box.append(_make_page_header(
            "Account, Privilege Tiers & MFA",
            "Review your RBAC privilege tier, enroll TOTP/FIDO2 multi-factor auth, or add another user.",
        ))

        cur_grp = Adw.PreferencesGroup(title="Current Account")
        u_row = Adw.ActionRow(
            title=f"{self.user_info['username']} ({self.user_info['full_name']})",
            subtitle=f"Shell: {self.user_info['shell']} • Groups: {', '.join(self.user_info['groups'][:6])}",
        )
        u_row.add_suffix(_make_badge(self.user_info["tier"], "info"))
        cur_grp.add(u_row)

        pol_row = Adw.ActionRow(
            title="Hardened Authentication Policy",
            subtitle="pwquality (minlen=12, minclass=3) • pam_faillock lockout • sudo UAC 5m timeout & I/O logging",
        )
        cur_grp.add(pol_row)
        box.append(cur_grp)

        mfa_grp = Adw.PreferencesGroup(title="Multi-Factor Auth & Password")
        u = shlex.quote(self.user_info["username"])
        totp_row = Adw.ActionRow(
            title="TOTP Authenticator App (2FA)",
            subtitle="Enroll Google Authenticator / Aegis / Bitwarden OTP",
        )
        totp_row.add_suffix(_make_badge("ENROLLED" if self.user_info["totp_enabled"] else "AVAILABLE", "ok" if self.user_info["totp_enabled"] else "info"))
        tbtn = Gtk.Button(label="Enroll TOTP")
        tbtn.add_css_class("bd-secondary-btn")
        tbtn.set_valign(Gtk.Align.CENTER)
        tbtn.connect("clicked", lambda *_: _launch_in_terminal("Black Devin TOTP Enrollment", f"sudo black-devin-ctl auth enable-totp {u}"))
        totp_row.add_suffix(tbtn)
        mfa_grp.add(totp_row)

        fido_row = Adw.ActionRow(
            title="FIDO2 / YubiKey Hardware Key",
            subtitle="Enroll a physical U2F/FIDO2 security key",
        )
        fido_row.add_suffix(_make_badge("ENROLLED" if self.user_info["fido2_enabled"] else "AVAILABLE", "ok" if self.user_info["fido2_enabled"] else "info"))
        fbtn = Gtk.Button(label="Enroll Key")
        fbtn.add_css_class("bd-secondary-btn")
        fbtn.set_valign(Gtk.Align.CENTER)
        fbtn.connect("clicked", lambda *_: _launch_in_terminal("Black Devin FIDO2 Enrollment", f"sudo black-devin-ctl auth enable-fido2 {u}"))
        fido_row.add_suffix(fbtn)
        mfa_grp.add(fido_row)

        pw_row = Adw.ActionRow(title="Change Current Password", subtitle="Opens a guided terminal prompt enforcing pwquality")
        pbtn = Gtk.Button(label="Change Password")
        pbtn.add_css_class("bd-secondary-btn")
        pbtn.set_valign(Gtk.Align.CENTER)
        pbtn.connect("clicked", lambda *_: _launch_in_terminal("Change Password", "passwd"))
        pw_row.add_suffix(pbtn)
        mfa_grp.add(pw_row)
        box.append(mfa_grp)

        new_grp = Adw.PreferencesGroup(title="Optional: Create Additional User")
        self.create_user_switch = Adw.SwitchRow(
            title="Create a new user account on finish",
            subtitle="Great for separating daily work (Tier 3 Standard) from Admin (Tier 1)",
        )
        self.create_user_switch.connect("notify::active", self._on_toggle_new_user)
        new_grp.add(self.create_user_switch)

        self.nu_name = Adw.EntryRow(title="New Username")
        self.nu_tier = Adw.ComboRow(title="Privilege Tier")
        self.nu_tier.set_model(Gtk.StringList.new([lbl for _, lbl in TIER_OPTIONS]))
        self.nu_pw = Adw.PasswordEntryRow(title="Password (min 12 chars, 3 classes)")
        self.nu_pw2 = Adw.PasswordEntryRow(title="Confirm Password")
        self.nu_hint = Adw.ActionRow(title="Validation", subtitle="Toggle on above to create an additional account.")

        for w in (self.nu_name, self.nu_tier, self.nu_pw, self.nu_pw2, self.nu_hint):
            w.set_visible(False)
            new_grp.add(w)
        for entry in (self.nu_name, self.nu_pw, self.nu_pw2):
            entry.connect("changed", lambda *_: self._update_new_user_hint())
        box.append(new_grp)
        return box

    def _on_fullname_changed(self, entry: Adw.EntryRow) -> None:
        if not self._username_edited:
            suggested = backend.suggest_username(entry.get_text())
            self.pu_name.set_text(suggested)
        self._update_primary_user_hint()

    def _on_username_changed(self, entry: Adw.EntryRow) -> None:
        txt = entry.get_text()
        suggested = backend.suggest_username(self.pu_fullname.get_text())
        if txt and txt != suggested:
            self._username_edited = True
        self._update_primary_user_hint()

    def _update_primary_user_hint(self) -> None:
        if not self.first_boot:
            return
        uname = self.pu_name.get_text().strip()
        ok_u, msg_u = backend.validate_username(uname, first_boot=True)
        if not ok_u:
            self.pu_hint.set_subtitle(f"Username: {msg_u}")
            return
        ok_h, msg_h = backend.validate_hostname(self.pu_host.get_text().strip())
        if not ok_h:
            self.pu_hint.set_subtitle(f"Hostname: {msg_h}")
            return
        ok_p, msg_p = backend.validate_password_policy(self.pu_pw.get_text(), self.pu_pw2.get_text())
        self.pu_hint.set_subtitle(f"Ready — {msg_p}" if ok_p else f"Password: {msg_p}")

    def _selected_primary_tier(self) -> str:
        idx = self.pu_tier.get_selected()
        return TIER_OPTIONS[idx][0] if 0 <= idx < len(TIER_OPTIONS) else "admin"

    def _on_toggle_new_user(self, sw: Adw.SwitchRow, _pspec: Any) -> None:
        show = sw.get_active()
        for w in (self.nu_name, self.nu_tier, self.nu_pw, self.nu_pw2, self.nu_hint):
            w.set_visible(show)
        self._update_new_user_hint()

    def _update_new_user_hint(self) -> None:
        if not self.create_user_switch.get_active():
            return
        u_ok, u_msg = backend.validate_username(self.nu_name.get_text().strip())
        if not u_ok:
            self.nu_hint.set_subtitle(f"Username: {u_msg}")
            return
        p_ok, p_msg = backend.validate_password_policy(self.nu_pw.get_text(), self.nu_pw2.get_text())
        self.nu_hint.set_subtitle(f"Ready — {p_msg}" if p_ok else f"Password: {p_msg}")

    def _selected_new_user_tier(self) -> str:
        idx = self.nu_tier.get_selected()
        return TIER_OPTIONS[idx][0] if 0 <= idx < len(TIER_OPTIONS) else "standard"

    # ------------------------------------------------------------------
    # Page 7: Appearance & Shell
    # ------------------------------------------------------------------
    def _build_appearance_page(self) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        box.append(_make_page_header(
            "Appearance, Dock & Default Shell",
            "Customize Black Devin's glassmorphic desktop theme, floating dock, compositor, and shell.",
        ))

        ui_grp = Adw.PreferencesGroup(title="Desktop Theme & Dock (Live Preview)")
        self.theme_combo = Adw.ComboRow(title="GTK & Window Theme")
        self.theme_combo.set_use_markup(False)
        self.theme_combo.set_model(Gtk.StringList.new([lbl for _, lbl in THEME_OPTIONS]))
        for i, (code, _) in enumerate(THEME_OPTIONS):
            if code == self.app_state["theme"]:
                self.theme_combo.set_selected(i)
                break
        self.theme_combo.connect("notify::selected", self._on_live_theme_change)
        ui_grp.add(self.theme_combo)

        self.dock_combo = Adw.ComboRow(title="Floating Bottom Dock")
        self.dock_combo.set_model(Gtk.StringList.new([lbl for _, lbl in DOCK_OPTIONS]))
        for i, (code, _) in enumerate(DOCK_OPTIONS):
            if code == self.app_state["dock_autohide"]:
                self.dock_combo.set_selected(i)
                break
        self.dock_combo.connect("notify::selected", self._on_live_dock_change)
        ui_grp.add(self.dock_combo)

        self.picom_switch = Adw.SwitchRow(
            title="Picom Glass Compositor",
            subtitle="Rounded corners, shadows, and smooth fading (disable for maximum VM FPS)",
        )
        self.picom_switch.set_active(bool(self.app_state["picom_enabled"]))
        ui_grp.add(self.picom_switch)
        box.append(ui_grp)

        sh_grp = Adw.PreferencesGroup(title="Interactive Shell")
        self.shell_combo = Adw.ComboRow(
            title="Default Login Shell",
            subtitle="Both shells include the Black Devin Starship prompt",
        )
        shell_opts = ["Bash + Starship (/bin/bash)"]
        self._shell_paths = ["/bin/bash"]
        if self.app_state["zsh_available"]:
            shell_opts.append("Zsh + Starship + Autosuggestions (/usr/bin/zsh)")
            self._shell_paths.append("/usr/bin/zsh")
        self.shell_combo.set_model(Gtk.StringList.new(shell_opts))
        if self.app_state["shell"] in self._shell_paths:
            self.shell_combo.set_selected(self._shell_paths.index(self.app_state["shell"]))
        sh_grp.add(self.shell_combo)
        box.append(sh_grp)
        return box

    def _on_live_theme_change(self, combo: Adw.ComboRow, _pspec: Any) -> None:
        idx = combo.get_selected()
        if 0 <= idx < len(THEME_OPTIONS) and shutil.which("xfconf-query"):
            theme = THEME_OPTIONS[idx][0]
            _launch_detached(["xfconf-query", "-c", "xsettings", "-p", "/Net/ThemeName", "-s", theme])
            _launch_detached(["xfconf-query", "-c", "xfwm4", "-p", "/general/theme", "-s", theme])

    def _on_live_dock_change(self, combo: Adw.ComboRow, _pspec: Any) -> None:
        idx = combo.get_selected()
        if 0 <= idx < len(DOCK_OPTIONS) and shutil.which("xfconf-query"):
            val = str(DOCK_OPTIONS[idx][0])
            _launch_detached(["xfconf-query", "-c", "xfce4-panel", "-p", "/panels/panel-2/autohide-behavior", "-n", "-t", "uint", "-s", val])

    def _selected_theme(self) -> str:
        idx = self.theme_combo.get_selected()
        return THEME_OPTIONS[idx][0] if 0 <= idx < len(THEME_OPTIONS) else "Orchis-Dark-Compact"

    def _selected_dock(self) -> int:
        idx = self.dock_combo.get_selected()
        return DOCK_OPTIONS[idx][0] if 0 <= idx < len(DOCK_OPTIONS) else 1

    def _selected_shell(self) -> str:
        idx = self.shell_combo.get_selected()
        return self._shell_paths[idx] if 0 <= idx < len(self._shell_paths) else "/bin/bash"

    # ------------------------------------------------------------------
    # Page 8: Dev & Cyber Apps
    # ------------------------------------------------------------------
    def _build_apps_page(self) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        box.append(_make_page_header(
            "Developer & Cybersecurity Toolchains",
            "Pick a role preset or individual optional suites. Selected apps install automatically in the background as root (no password prompt) and any skipped/offline apps finish on your next upgrade.",
        ))

        preset_grp = Adw.PreferencesGroup(title="Quick Software Preset")
        self.preset_combo = Adw.ComboRow(
            title="Workstation Preset",
            subtitle="Automatically selects recommended optional suites; toggle switches below to customize",
        )
        self.preset_combo.set_use_markup(False)
        self.preset_combo.set_model(Gtk.StringList.new([p["label"] for p in backend.SOFTWARE_PRESETS]))
        preset_ids = [p["id"] for p in backend.SOFTWARE_PRESETS]
        if self.selected_preset in preset_ids:
            self.preset_combo.set_selected(preset_ids.index(self.selected_preset))
        self.preset_combo.connect("notify::selected", self._on_preset_changed)
        preset_grp.add(self.preset_combo)
        box.append(preset_grp)

        categories: dict[str, list[dict[str, Any]]] = {}
        preinstalled: list[dict[str, Any]] = []
        for mod in self.setup_modules:
            if mod["installed"]:
                preinstalled.append(mod)
            else:
                categories.setdefault(mod["category"], []).append(mod)

        desired_set = set(self.software_profile.get("desired_modules", []))
        for cat_name, mods in categories.items():
            grp = Adw.PreferencesGroup(title=cat_name)
            for mod in mods:
                sw = Adw.SwitchRow()
                sw.set_use_markup(False)
                sw.set_title(mod["title"])
                sw.set_subtitle(mod["description"])
                sw.set_active(mod["id"] in desired_set)
                sw.connect("notify::active", self._on_module_switch_toggled)
                grp.add(sw)
                self.module_switches[mod["id"]] = sw
            box.append(grp)

        if preinstalled:
            pre_grp = Adw.PreferencesGroup(title="Already Ready")
            exp = Adw.ExpanderRow()
            exp.set_use_markup(False)
            exp.set_title(f"Pre-Installed in Black Devin ISO ({len(preinstalled)} ready)")
            exp.set_subtitle("Baked into this image — no download required")
            for mod in preinstalled:
                row = Adw.ActionRow()
                row.set_use_markup(False)
                row.set_title(mod["title"])
                row.set_subtitle(mod["description"])
                row.add_suffix(_make_badge("INSTALLED", "ok"))
                exp.add_row(row)
            pre_grp.add(exp)
            box.append(pre_grp)
        return box

    def _on_preset_changed(self, combo: Adw.ComboRow, _pspec: Any) -> None:
        if self._preset_syncing:
            return
        idx = combo.get_selected()
        if not (0 <= idx < len(backend.SOFTWARE_PRESETS)):
            return
        preset = backend.SOFTWARE_PRESETS[idx]
        self.selected_preset = preset["id"]
        if preset["id"] == "custom":
            return
        want = set(preset["modules"])
        self._preset_syncing = True
        try:
            for mid, sw in self.module_switches.items():
                sw.set_active(mid in want)
        finally:
            self._preset_syncing = False

    def _on_module_switch_toggled(self, _sw: Adw.SwitchRow, _pspec: Any) -> None:
        if self._preset_syncing:
            return
        ids = [p["id"] for p in backend.SOFTWARE_PRESETS]
        if "custom" in ids:
            self._preset_syncing = True
            try:
                self.selected_preset = "custom"
                self.preset_combo.set_selected(ids.index("custom"))
            finally:
                self._preset_syncing = False

    def _selected_modules(self) -> list[str]:
        return [mid for mid, sw in self.module_switches.items() if sw.get_active()]

    # ------------------------------------------------------------------
    # Page 9: Review & Finish
    # ------------------------------------------------------------------
    def _build_summary_page(self) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        box.append(_make_page_header(
            "Review & Apply Setup",
            "Verify your choices below. System-level changes apply cleanly in a single authenticated step.",
        ))

        self.summary_grp = Adw.PreferencesGroup(title="Configuration Summary")
        box.append(self.summary_grp)

        if self.sysinfo["is_live"] and not backend.is_persistent_live():
            ram_note = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
            ram_note.add_css_class("bd-card")
            ram_note.append(_make_badge("LIVE RAM", "warn"))
            rn_lbl = Gtk.Label(
                label="Changes apply to this session only and will ask for onboarding again after reboot. Install to disk for a permanent personal OS.",
                xalign=0.0,
            )
            rn_lbl.add_css_class("bd-muted")
            rn_lbl.set_wrap(True)
            rn_lbl.set_hexpand(True)
            ram_note.append(rn_lbl)
            box.append(ram_note)

        keys_grp = Adw.PreferencesGroup(title="Essential Shortcuts & Control Plane")
        shortcuts = [
            ("Super (Tap)", "Open Whisker Application Menu"),
            ("Super + Space", "Spotlight Command Palette (Rofi)"),
            ("Super + Left / Right", "Snap Window Half-Screen (Windows-11 Style)"),
            ("Super + L", "Lock Screen"),
            ("black-devin-ctl status", "Inspect firewall, AppArmor, DNS, KVM & labs"),
            ("black-devin-ctl oobe", "Re-open this onboarding wizard anytime"),
        ]
        for k, desc in shortcuts:
            r = Adw.ActionRow(title=k, subtitle=desc)
            r.add_css_class("bd-mono")
            keys_grp.add(r)
        box.append(keys_grp)
        return box

    def _refresh_summary(self) -> None:
        for w in self.summary_rows:
            self.summary_grp.remove(w)
        self.summary_rows.clear()

        mods = self._selected_modules()
        if self.first_boot:
            account_label = "Your Account (Owner)"
            account_txt = (
                f"{self.pu_fullname.get_text().strip() or '<unset>'} "
                f"({self.pu_name.get_text().strip() or '<unset>'} @ "
                f"{self.pu_host.get_text().strip() or 'black-devin'}, {self._selected_primary_tier()})"
            )
        else:
            account_label = "Additional User Account"
            account_txt = "None"
            if self.create_user_switch is not None and self.create_user_switch.get_active():
                account_txt = f"{self.nu_name.get_text().strip() or '<unset>'} ({self._selected_new_user_tier()})"

        items = [
            ("Locale / Keyboard / Timezone", f"{self._selected_locale()} • {self._selected_keymap()} • {self._selected_timezone()} (NTP={'on' if self.ntp_switch.get_active() else 'off'})"),
            ("Network Privacy", f"MAC random={'on' if self.mac_switch.get_active() else 'off'} • DNS-over-TLS={self._selected_dot()}"),
            ("Security Mode & Services", f"Mode={self.selected_mode} • Auto-updates={'on' if self.updates_switch.get_active() else 'off'} • Avahi={'on' if self.avahi_switch.get_active() else 'off'}"),
            ("Initial Timeshift Snapshot", "Yes" if self.snapshot_switch.get_active() else "No"),
            (account_label, account_txt),
            ("Appearance & Shell", f"{self._selected_theme()} • Picom={'on' if self.picom_switch.get_active() else 'off'} • {self._selected_shell()}"),
            ("Software Preset", f"{self.selected_preset} (auto-provisioned in background; offline items catch up on upgrade)"),
            ("Optional Toolchains", ", ".join(mods) if mods else "None selected"),
        ]
        for title, val in items:
            row = Adw.ActionRow(title=title, subtitle=val)
            row.set_use_markup(False)
            self.summary_grp.add(row)
            self.summary_rows.append(row)

    def _apply_and_finish(self) -> None:
        if self.busy:
            return

        primary_user_payload = None
        hostname_val = None
        new_user_payload = None

        if self.first_boot:
            full_name = self.pu_fullname.get_text().strip()
            uname = self.pu_name.get_text().strip()
            hostname_val = self.pu_host.get_text().strip()
            ok_u, msg_u = backend.validate_username(uname, first_boot=True)
            if not ok_u:
                self._toast(f"Account error: {msg_u}")
                self._go_to_step(5)
                return
            ok_h, msg_h = backend.validate_hostname(hostname_val)
            if not ok_h:
                self._toast(f"Hostname error: {msg_h}")
                self._go_to_step(5)
                return
            pw1, pw2 = self.pu_pw.get_text(), self.pu_pw2.get_text()
            ok_p, msg_p = backend.validate_password_policy(pw1, pw2)
            if not ok_p:
                self._toast(f"Password error: {msg_p}")
                self._go_to_step(5)
                return
            primary_user_payload = {
                "full_name": full_name or uname,
                "username": uname,
                "password": pw1,
                "tier": self._selected_primary_tier(),
            }
        elif self.create_user_switch is not None and self.create_user_switch.get_active():
            uname = self.nu_name.get_text().strip()
            ok_u, msg_u = backend.validate_username(uname)
            if not ok_u:
                self._toast(f"Account error: {msg_u}")
                self._go_to_step(5)
                return
            pw1, pw2 = self.nu_pw.get_text(), self.nu_pw2.get_text()
            ok_p, msg_p = backend.validate_password_policy(pw1, pw2)
            if not ok_p:
                self._toast(f"Password error: {msg_p}")
                self._go_to_step(5)
                return
            new_user_payload = {
                "username": uname,
                "password": pw1,
                "tier": self._selected_new_user_tier(),
            }

        user_prefs = {
            "keymap": self._selected_keymap(),
            "theme": self._selected_theme(),
            "dock_autohide": self._selected_dock(),
            "picom_enabled": self.picom_switch.get_active(),
        }
        selected_mods = self._selected_modules()
        sys_payload: dict[str, Any] = {
            "first_boot": self.first_boot,
            "locale": self._selected_locale(),
            "keymap": self._selected_keymap(),
            "timezone": self._selected_timezone(),
            "ntp": self.ntp_switch.get_active(),
            "mac_random": self.mac_switch.get_active(),
            "dot_mode": self._selected_dot(),
            "mode": self.selected_mode,
            "auto_updates": self.updates_switch.get_active(),
            "avahi": self.avahi_switch.get_active(),
            "lab_net_autostart": self.lab_net_switch.get_active() if self.sec_state["virsh_available"] else None,
            "shell": self._selected_shell(),
            "create_snapshot": self.snapshot_switch.get_active(),
            "software_preset": self.selected_preset,
            "selected_modules": selected_mods,
        }
        if self.first_boot:
            sys_payload["hostname"] = hostname_val
            sys_payload["primary_user"] = primary_user_payload
            sys_payload["user_prefs"] = user_prefs
        else:
            sys_payload["shell_user"] = self.user_info["username"]
            if new_user_payload:
                sys_payload["new_user"] = new_user_payload

        self.busy = True
        self.next_btn.set_sensitive(False)
        self.back_btn.set_sensitive(False)
        self.skip_btn.set_sensitive(False)
        self.next_btn.set_label("Provisioning…" if self.first_boot else "Applying…")
        self._toast(
            "Provisioning your account & launching desktop…" if self.first_boot else "Applying system configuration…",
            timeout=10,
        )

        def worker() -> None:
            if not self.first_boot:
                backend.apply_user_preferences(user_prefs)
            ok, output = backend.invoke_privileged_apply(sys_payload, first_boot=self.first_boot)

            def finish() -> bool:
                if self.first_boot and ok:
                    self.next_btn.set_label("Launching Your Desktop…")
                    self._toast("Account ready! Switching to your new desktop…", timeout=10)
                    GLib.timeout_add(1500, lambda: (self.close(), False)[1])
                    return False

                self.busy = False
                self.next_btn.set_sensitive(True)
                self.back_btn.set_sensitive(True)
                self.skip_btn.set_sensitive(not self.first_boot)
                self.next_btn.set_label("Create Account & Launch Desktop" if self.first_boot else "Apply & Finish Setup")
                if ok:
                    backend.mark_oobe_completed(self.release["version"])
                    if selected_mods or self.selected_preset != "minimal":
                        _launch_in_terminal(
                            "Black Devin Software Provisioning",
                            "echo '==> Watching /var/log/black-devin-provision.log (closing does not stop background setup)'; "
                            "echo; touch /var/log/black-devin-provision.log 2>/dev/null || true; "
                            "tail -n 40 -f /var/log/black-devin-provision.log",
                        )
                    dlg = Gtk.AlertDialog(
                        message="Black Devin is Ready!",
                        detail=output[:800] if output else "All selected settings have been applied successfully.",
                        buttons=["Finish & Close"],
                        default_button=0,
                    )

                    def on_done_choice(d: Gtk.AlertDialog, r: Any) -> None:
                        try:
                            d.choose_finish(r)
                        except GLib.Error:
                            pass
                        self.close()

                    dlg.choose(self, None, on_done_choice)
                else:
                    buttons = ["Stay & Retry"] if self.first_boot else ["Stay & Retry", "Finish Anyway"]
                    dlg = Gtk.AlertDialog(
                        message="Some Settings Could Not Be Applied",
                        detail=(output[:900] or "Authentication was cancelled or a system command failed."),
                        buttons=buttons,
                        cancel_button=0,
                        default_button=0,
                    )

                    def on_err_choice(d: Gtk.AlertDialog, r: Any) -> None:
                        try:
                            if not self.first_boot and d.choose_finish(r) == 1:
                                backend.mark_oobe_completed(self.release["version"])
                                self.close()
                        except GLib.Error:
                            pass

                    dlg.choose(self, None, on_err_choice)
                return False

            GLib.idle_add(finish)

        threading.Thread(target=worker, daemon=True).start()


class BlackDevinOobeApp(Adw.Application):
    def __init__(self, first_boot: bool = False) -> None:
        super().__init__(application_id="org.blackdevin.Oobe")
        self.first_boot = first_boot

    def do_activate(self) -> None:
        win = self.get_active_window()
        if win is None:
            style_mgr = Adw.StyleManager.get_default()
            style_mgr.set_color_scheme(Adw.ColorScheme.FORCE_DARK)
            provider = Gtk.CssProvider()
            provider.load_from_data(OOBE_CSS.encode("utf-8"))
            display = Gdk.Display.get_default()
            if display is not None:
                Gtk.StyleContext.add_provider_for_display(
                    display,
                    provider,
                    Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
                )
            win = BlackDevinOobeWindow(self, first_boot=self.first_boot)
        win.present()


def run_gui(first_boot: bool = False) -> int:
    app = BlackDevinOobeApp(first_boot=first_boot)
    return int(app.run([]))
