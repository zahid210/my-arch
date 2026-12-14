#!/usr/bin/env python3
"""Mini-widget GTK3 (gtk-layer-shell) para gestionar Bluetooth desde Waybar.
Estilo Negro mate / Carbón + acento gris neutro + blur de Hyprland (namespace 'wofi').
Emparejamiento simple (NoInputNoOutput). Escaneo solo mientras el popup está abierto;
siempre garantiza Discoverable=no, Pairable=no y scan off al cerrar.
"""

import atexit
import os
import re
import signal
import subprocess
import threading

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gdk, GLib, Gtk, GtkLayerShell, Pango

MENU_WIDTH = 360
MENU_YOFFSET = 6
PID_FILE = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), f"waybar-bt-menu-{os.getuid()}.pid")
MAC_RE = re.compile(r"^Device\s+([0-9A-Fa-f:]{17})\s+(.*)$")

CSS = """
/* Liquid Glass: cambia únicamente @glass_bg para volver a negro mate (#121214) */
@define-color glass_bg   rgba(38, 38, 40, 0.42); /* Anterior: rgba(38, 38, 40, 0.60) / rgba(18, 18, 20, 0.80) */
@define-color glass_edge rgba(255, 255, 255, 0.18);
@define-color danger_red #E5534B; /* Rojo sobrio desaturado: rgb(229, 83, 75) */

* {
    font-family: "Inter", "JetBrainsMono Nerd Font", sans-serif;
    font-size: 14px;
    box-shadow: none;
    text-shadow: none;
    outline: none;
}

window {
    background-color: transparent;
    background-image: none;
}

button {
    background-image: none;
    background-color: transparent;
    border: none;
    box-shadow: none;
    text-shadow: none;
    color: rgba(255, 255, 255, 0.90);
}

.card {
    background-color: @glass_bg;
    border: 0;
    border-radius: 20px;
    box-shadow: 0 10px 40px 0 rgba(0, 0, 0, 0.2);
    padding: 14px;
    color: rgba(255, 255, 255, 0.90);
}

.header-title {
    color: rgba(255, 255, 255, 0.94);
    font-weight: bold;
    font-size: 14px;
    padding-left: 6px;
}

.icon-btn {
    background-color: transparent;
    color: rgba(255, 255, 255, 0.68);
    border: none;
    border-radius: 1000px;
    padding: 4px 8px;
    min-height: 0;
    min-width: 0;
    transition: background-color 140ms ease, color 140ms ease;
}

.icon-btn:hover {
    background-color: rgba(255, 255, 255, 0.14);
    color: rgba(255, 255, 255, 0.96);
}

.icon-btn:disabled {
    color: rgba(255, 255, 255, 0.35);
}

.sep {
    background-color: rgba(255, 255, 255, 0.12);
    min-height: 1px;
    margin: 6px 0;
}

.bt-item {
    border-radius: 12px;
    background-color: transparent;
    transition: background-color 160ms ease;
}

.bt-item.expanded {
    background-color: rgba(255, 255, 255, 0.14);
}

.bt-item.connected {
    background-color: rgba(255, 255, 255, 0.10);
}

.bt-item.connected.expanded {
    background-color: rgba(255, 255, 255, 0.18);
}

.bt-row {
    background-color: transparent;
    border: none;
    border-radius: 12px;
    padding: 9px 12px;
    color: rgba(255, 255, 255, 0.90);
    transition: background-color 140ms ease;
}

.bt-row:hover {
    background-color: rgba(255, 255, 255, 0.14);
}

.bt-item.expanded .bt-row,
.bt-item.expanded .bt-row:hover {
    background-color: transparent;
}

.bt-row:hover label,
.bt-item.expanded .bt-row label {
    color: rgba(255, 255, 255, 0.96);
}

.bt-icon {
    color: rgba(255, 255, 255, 0.72);
    font-size: 15px;
}

.bt-item.connected .bt-icon,
.bt-check {
    color: rgba(255, 255, 255, 0.96);
    font-weight: bold;
}

.bt-status {
    color: rgba(255, 255, 255, 0.65);
    font-size: 12px;
}

.bt-status.error {
    color: @danger_red;
}

.drawer {
    background-color: transparent;
    border: none;
    padding: 4px 12px 12px 12px;
}

button.action-btn {
    background-image: none;
    background-color: rgba(255, 255, 255, 0.16);
    color: rgba(255, 255, 255, 0.94);
    border: none;
    border-radius: 1000px;
    box-shadow: none;
    padding: 6px 14px;
    font-weight: bold;
    min-height: 0;
    transition: background-color 140ms ease;
}

button.action-btn:hover {
    background-color: rgba(255, 255, 255, 0.24);
    color: #ffffff;
}

button.danger-btn {
    background-image: none;
    background-color: rgba(255, 255, 255, 0.10);
    color: rgba(255, 255, 255, 0.88);
    border: none;
    border-radius: 1000px;
    padding: 7px 14px;
    min-height: 0;
    transition: background-color 140ms ease, color 140ms ease;
}

button.danger-btn:hover {
    background-color: rgba(229, 83, 75, 0.20);
    color: #f06d65;
}

.muted-label {
    color: rgba(255, 255, 255, 0.68);
    padding: 8px 6px;
}

scrolledwindow, viewport {
    background-color: transparent;
    background-image: none;
    border: none;
}

scrollbar, scrollbar trough, scrollbar slider {
    background-color: transparent;
    background-image: none;
    border: none;
    min-width: 0;
    min-height: 0;
    opacity: 0;
}
"""

_scan_proc = None
_cleaned = False


def bt_env():
    env = os.environ.copy()
    env["LC_ALL"] = "C"
    return env


def run_bt(args, input_text=None, timeout=15):
    return subprocess.run(
        ["bluetoothctl"] + args,
        input=input_text,
        capture_output=True,
        text=True,
        env=bt_env(),
        timeout=timeout,
    )


def stop_scan_proc():
    global _scan_proc
    if _scan_proc is not None:
        try:
            if _scan_proc.stdin:
                _scan_proc.stdin.write(b"scan off\nquit\n")
                _scan_proc.stdin.flush()
                _scan_proc.stdin.close()
        except Exception:
            pass
        try:
            _scan_proc.wait(timeout=1.5)
        except Exception:
            try:
                _scan_proc.terminate()
                _scan_proc.wait(timeout=1.0)
            except Exception:
                try:
                    _scan_proc.kill()
                except Exception:
                    pass
        _scan_proc = None


def start_scan_proc():
    global _scan_proc
    stop_scan_proc()
    try:
        # Modo interactivo con --agent off: mantiene StartDiscovery vivo sin activar Pairable
        _scan_proc = subprocess.Popen(
            ["bluetoothctl", "--agent", "off"],
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=bt_env(),
        )
        _scan_proc.stdin.write(b"scan on\n")
        _scan_proc.stdin.flush()
    except Exception:
        stop_scan_proc()


def cleanup_bluetooth():
    """Garantiza scan off, pairable off y discoverable off al cerrar o terminar."""
    global _cleaned
    if _cleaned:
        return
    _cleaned = True
    stop_scan_proc()
    for cmd in (["scan", "off"], ["pairable", "off"], ["discoverable", "off"]):
        try:
            run_bt(cmd, timeout=3)
        except Exception:
            pass
    try:
        if os.path.exists(PID_FILE):
            with open(PID_FILE, "r", encoding="utf-8") as f:
                if f.read().strip() == str(os.getpid()):
                    os.remove(PID_FILE)
    except OSError:
        pass


def compute_xoffset():
    """Alinea el borde izquierdo del popup con el inicio de la píldora derecha."""
    try:
        cx_raw = subprocess.check_output(["hyprctl", "cursorpos"], text=True, timeout=2)
        cx = int(float(cx_raw.split(",")[0].strip()))
        mons = subprocess.check_output(["hyprctl", "monitors"], text=True, timeout=2)
        mon_w, mon_x, sc, foc = 0, 0, 1.0, False
        for line in mons.splitlines():
            if line.startswith("Monitor "):
                mon_w, mon_x, sc, foc = 0, 0, 1.0, False
            elif "@" in line and " at " in line:
                m = re.search(r"(\d+)x(\d+)@\S+\s+at\s+(-?\d+)x(-?\d+)", line)
                if m:
                    mon_w = int(m.group(1))
                    mon_x = int(m.group(3))
            elif line.strip().startswith("scale:"):
                sc = float(line.split(":", 1)[1].strip())
            elif line.strip() == "focused: yes":
                foc = True
            if foc and mon_w > 0 and sc > 0:
                logical_w = int(mon_w / sc)
                left = cx - mon_x - 72
                max_left = logical_w - MENU_WIDTH - 12
                return max(12, min(left, max_left))
    except Exception:
        pass
    return 12


def is_powered():
    try:
        r = run_bt(["show"], timeout=4)
        for line in r.stdout.splitlines():
            if line.strip() == "Powered: yes":
                return True
    except Exception:
        pass
    return False


def device_icon(icon_hint, connected):
    h = (icon_hint or "").lower()
    if "audio" in h or "headset" in h or "headphone" in h:
        return "󰋋"
    if "keyboard" in h:
        return "󰌌"
    if "mouse" in h:
        return "󰍽"
    if "phone" in h:
        return "󰏲"
    return "󰂱" if connected else "󰂯"


def list_bt_devices():
    """Devuelve dispositivos Bluetooth ordenados: conectados > emparejados > descubiertos."""
    devices = []
    try:
        r = run_bt(["devices"], timeout=5)
        for line in r.stdout.splitlines():
            m = MAC_RE.match(line.strip())
            if not m:
                continue
            mac, name = m.group(1), m.group(2).strip()
            # Omitir dispositivos BLE anónimos cuyo nombre es solo la propia MAC
            if name.replace("-", ":").upper() == mac.upper():
                continue
            info = run_bt(["info", mac], timeout=4).stdout
            connected = "Connected: yes" in info
            paired = "Paired: yes" in info
            icon_hint = ""
            for il in info.splitlines():
                s = il.strip()
                if s.startswith("Icon:"):
                    icon_hint = s.split(":", 1)[1].strip()
                    break
            devices.append({
                "mac": mac,
                "name": name,
                "connected": connected,
                "paired": paired,
                "icon": device_icon(icon_hint, connected),
            })
    except Exception:
        pass
    devices.sort(key=lambda d: (1 if d["connected"] else 0, 1 if d["paired"] else 0, d["name"].lower()), reverse=True)
    return devices


class BluetoothMenuWindow(Gtk.Window):
    def __init__(self):
        super().__init__()
        self.active_revealer = None
        self.active_container = None
        self.busy = False
        self.closing = False
        self.refresh_timer_id = None

        self.set_app_paintable(True)
        visual = self.get_screen().get_rgba_visual()
        if visual is not None:
            self.set_visual(visual)

        GtkLayerShell.init_for_window(self)
        GtkLayerShell.set_layer(self, GtkLayerShell.Layer.OVERLAY)
        GtkLayerShell.set_namespace(self, "wofi")
        GtkLayerShell.set_keyboard_mode(self, GtkLayerShell.KeyboardMode.EXCLUSIVE)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.TOP, True)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.BOTTOM, True)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.LEFT, True)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.RIGHT, True)

        self.connect("key-press-event", self.on_key_press)
        self.connect("destroy", self.on_destroy)

        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, self.safe_close)
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGINT, self.safe_close)

        backdrop = Gtk.EventBox()
        backdrop.set_visible_window(False)
        backdrop.connect("button-press-event", self.on_backdrop_click)
        self.add(backdrop)

        fixed = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        backdrop.add(fixed)

        card_eb = Gtk.EventBox()
        card_eb.set_visible_window(False)
        card_eb.set_halign(Gtk.Align.START)
        card_eb.set_valign(Gtk.Align.START)
        card_eb.set_margin_top(MENU_YOFFSET)
        card_eb.set_margin_start(compute_xoffset())
        card_eb.connect("button-press-event", lambda _w, _e: True)
        fixed.pack_start(card_eb, False, False, 0)

        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        card.set_size_request(MENU_WIDTH, -1)
        card.get_style_context().add_class("card")
        card_eb.add(card)

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        title = Gtk.Label(label="Bluetooth")
        title.get_style_context().add_class("header-title")
        title.set_xalign(0)
        header.pack_start(title, True, True, 0)

        self.rescan_btn = Gtk.Button(label="󰑐")
        self.rescan_btn.set_tooltip_text("Buscar dispositivos")
        self.rescan_btn.get_style_context().add_class("icon-btn")
        self.rescan_btn.connect("clicked", self.on_rescan)
        header.pack_end(self.rescan_btn, False, False, 0)

        card.pack_start(header, False, False, 0)

        sep = Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)
        sep.get_style_context().add_class("sep")
        card.pack_start(sep, False, False, 0)

        self.scroll = Gtk.ScrolledWindow()
        self.scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.EXTERNAL)
        self.scroll.set_propagate_natural_height(True)
        self.scroll.set_min_content_height(260)
        self.scroll.set_max_content_height(400)

        self.list_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.scroll.add(self.list_box)
        card.pack_start(self.scroll, True, True, 0)

        if is_powered():
            start_scan_proc()
            self.refresh_timer_id = GLib.timeout_add(2500, self.on_periodic_refresh)

        self.refresh_ui()
        self.show_all()

    def safe_close(self):
        if not self.closing:
            self.closing = True
            if self.refresh_timer_id is not None:
                GLib.source_remove(self.refresh_timer_id)
                self.refresh_timer_id = None
            cleanup_bluetooth()
            self.close()
        return False

    def on_destroy(self, _widget):
        self.closing = True
        cleanup_bluetooth()
        Gtk.main_quit()

    def on_backdrop_click(self, _widget, _event):
        self.safe_close()
        return True

    def collapse_active(self):
        if self.active_revealer is not None:
            self.active_revealer.set_reveal_child(False)
            self.active_revealer = None
        if self.active_container is not None:
            self.active_container.get_style_context().remove_class("expanded")
            self.active_container = None

    def on_key_press(self, _widget, event):
        if event.keyval == Gdk.KEY_Escape:
            if self.active_revealer is not None and self.active_revealer.get_reveal_child():
                self.collapse_active()
                return True
            self.safe_close()
            return True
        return False

    def clear_list(self):
        self.active_revealer = None
        self.active_container = None
        for child in self.list_box.get_children():
            self.list_box.remove(child)

    def show_message(self, text):
        self.clear_list()
        lbl = Gtk.Label(label=text)
        lbl.get_style_context().add_class("muted-label")
        lbl.set_line_wrap(True)
        self.list_box.pack_start(lbl, False, False, 0)
        self.list_box.show_all()

    def on_periodic_refresh(self):
        if self.closing:
            return False
        # No reconstruir la lista si el usuario está en medio de una acción o tiene un desplegable abierto
        if not self.busy and self.active_revealer is None:
            self.refresh_ui()
        return True

    def refresh_ui(self):
        if self.closing:
            return
        self.clear_list()

        if not is_powered():
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
            lbl = Gtk.Label(label="󰂲  Bluetooth apagado")
            lbl.get_style_context().add_class("muted-label")
            btn = Gtk.Button(label="Activar Bluetooth")
            btn.get_style_context().add_class("action-btn")
            btn.connect("clicked", self.on_enable_power)
            box.pack_start(lbl, False, False, 0)
            box.pack_start(btn, False, False, 0)
            self.list_box.pack_start(box, False, False, 4)
            self.list_box.show_all()
            return

        devices = list_bt_devices()
        if not devices:
            self.show_message("󰂯  Buscando dispositivos…")
            return

        for dev in devices:
            self.add_device_row(dev)

        self.list_box.show_all()

    def add_device_row(self, dev):
        mac = dev["mac"]
        connected = dev["connected"]
        paired = dev["paired"]

        container = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        container.get_style_context().add_class("bt-item")
        if connected:
            container.get_style_context().add_class("connected")

        btn = Gtk.Button()
        btn.get_style_context().add_class("bt-row")

        hbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        icon_lbl = Gtk.Label(label=dev["icon"])
        icon_lbl.set_size_request(18, -1)
        icon_lbl.set_xalign(0.5)
        icon_lbl.get_style_context().add_class("bt-icon")
        hbox.pack_start(icon_lbl, False, False, 0)

        name_lbl = Gtk.Label(label=dev["name"])
        name_lbl.set_xalign(0)
        name_lbl.set_ellipsize(Pango.EllipsizeMode.END)
        hbox.pack_start(name_lbl, True, True, 0)

        status_lbl = Gtk.Label(label="")
        status_lbl.set_no_show_all(True)
        status_lbl.get_style_context().add_class("bt-status")
        hbox.pack_end(status_lbl, False, False, 0)

        if connected:
            chk_lbl = Gtk.Label(label="✓")
            chk_lbl.get_style_context().add_class("bt-check")
            hbox.pack_end(chk_lbl, False, False, 0)

        btn.add(hbox)
        container.pack_start(btn, False, False, 0)

        revealer = Gtk.Revealer()
        revealer.set_transition_type(Gtk.RevealerTransitionType.SLIDE_DOWN)
        revealer.set_transition_duration(180)
        revealer.set_reveal_child(False)

        if connected:
            # Solo Desconectar (sin botón de olvidar)
            drawer = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            drawer.get_style_context().add_class("drawer")

            disc_btn = Gtk.Button(label="Desconectar")
            disc_btn.get_style_context().add_class("danger-btn")
            disc_btn.connect("clicked", self.on_disconnect, mac, status_lbl)
            drawer.pack_start(disc_btn, True, True, 0)

            revealer.add(drawer)
            btn.connect("clicked", self.on_toggle_revealer, container, revealer)
        else:
            btn.connect("clicked", self.on_connect_device, mac, paired, status_lbl)

        container.pack_start(revealer, False, False, 0)
        self.list_box.pack_start(container, False, False, 0)

    def on_toggle_revealer(self, _btn, container, revealer):
        if self.busy:
            return
        opening = not revealer.get_reveal_child()
        self.collapse_active()
        if opening:
            container.get_style_context().add_class("expanded")
            revealer.set_reveal_child(True)
            self.active_revealer = revealer
            self.active_container = container

    def on_rescan(self, _btn):
        if self.busy:
            return
        if is_powered():
            start_scan_proc()
        self.refresh_ui()

    def on_enable_power(self, _btn):
        if self.busy:
            return
        self.busy = True
        self.show_message("󰂯  Activando Bluetooth…")

        def finish():
            self.busy = False
            if not self.closing:
                if is_powered():
                    start_scan_proc()
                    if self.refresh_timer_id is None:
                        self.refresh_timer_id = GLib.timeout_add(2500, self.on_periodic_refresh)
                self.refresh_ui()
            return False

        def task():
            try:
                run_bt(["power", "on"], timeout=8)
            finally:
                GLib.idle_add(finish)

        threading.Thread(target=task, daemon=True).start()

    def on_disconnect(self, _btn, mac, status_lbl):
        if self.busy:
            return
        self.busy = True
        status_lbl.set_text("...")
        status_lbl.show()

        def finish():
            self.busy = False
            if not self.closing:
                self.refresh_ui()
            return False

        def task():
            try:
                run_bt(["disconnect", mac], timeout=10)
            finally:
                GLib.idle_add(finish)

        threading.Thread(target=task, daemon=True).start()

    def on_connect_device(self, _btn, mac, paired, status_lbl):
        if self.busy:
            return
        self.busy = True
        status_lbl.get_style_context().remove_class("error")
        status_lbl.set_text("Conectando…" if paired else "Emparejando…")
        status_lbl.show()

        def finish(ok):
            self.busy = False
            if self.closing:
                return False
            if ok:
                self.safe_close()
            else:
                status_lbl.get_style_context().add_class("error")
                status_lbl.set_text("Error")
                status_lbl.show()
            return False

        def task():
            ok = False
            try:
                if paired:
                    r = run_bt(["connect", mac], timeout=15)
                    ok = r.returncode == 0
                else:
                    # Emparejamiento simple (NoInputNoOutput): activa pairable solo durante la operación
                    try:
                        run_bt(["pairable", "on"], timeout=5)
                        p = run_bt(["--agent", "NoInputNoOutput", "pair", mac], timeout=20)
                        if p.returncode == 0:
                            run_bt(["trust", mac], timeout=6)
                            c = run_bt(["connect", mac], timeout=15)
                            ok = c.returncode == 0
                    finally:
                        run_bt(["pairable", "off"], timeout=5)
                        run_bt(["discoverable", "off"], timeout=5)
            finally:
                GLib.idle_add(finish, ok)

        threading.Thread(target=task, daemon=True).start()


def toggle_existing_instance():
    if os.path.exists(PID_FILE):
        try:
            with open(PID_FILE, "r", encoding="utf-8") as f:
                old_pid = int(f.read().strip())
            os.kill(old_pid, signal.SIGTERM)
            return True
        except Exception:
            try:
                os.remove(PID_FILE)
            except OSError:
                pass
    return False


def main():
    if toggle_existing_instance():
        return

    with open(PID_FILE, "w", encoding="utf-8") as f:
        f.write(str(os.getpid()))

    atexit.register(cleanup_bluetooth)

    try:
        provider = Gtk.CssProvider()
        provider.load_from_data(CSS.encode("utf-8"))
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(),
            provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )
        BluetoothMenuWindow()
        Gtk.main()
    finally:
        cleanup_bluetooth()


if __name__ == "__main__":
    main()
