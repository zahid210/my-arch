#!/usr/bin/env python3
"""Mini-widget GTK3 (gtk-layer-shell) para gestionar Wi-Fi (wlp3s0) desde Waybar.
Estilo Negro mate / Carbón + acento gris neutro + blur de Hyprland (namespace 'wofi').
"""

import os
import re
import signal
import subprocess
import threading
import time

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gdk, GLib, Gtk, GtkLayerShell, Pango

IFACE = "wlp3s0"
MENU_WIDTH = 360
MENU_YOFFSET = 6
PID_FILE = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), f"waybar-wifi-menu-{os.getuid()}.pid")
UUID_RE = re.compile(r"([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})")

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

/* Contenedor unificado de cada red + su desplegable */
.wifi-item {
    border-radius: 12px;
    background-color: transparent;
    transition: background-color 160ms ease;
}

.wifi-item.expanded {
    background-color: rgba(255, 255, 255, 0.14);
}

.wifi-item.connected {
    background-color: rgba(255, 255, 255, 0.10);
}

.wifi-item.connected.expanded {
    background-color: rgba(255, 255, 255, 0.18);
}

.wifi-row {
    background-color: transparent;
    border: none;
    border-radius: 12px;
    padding: 9px 12px;
    color: rgba(255, 255, 255, 0.90);
    transition: background-color 140ms ease;
}

.wifi-row:hover {
    background-color: rgba(255, 255, 255, 0.14);
}

.wifi-item.expanded .wifi-row,
.wifi-item.expanded .wifi-row:hover {
    background-color: transparent;
}

.wifi-row:hover label,
.wifi-item.expanded .wifi-row label {
    color: rgba(255, 255, 255, 0.96);
}

.wifi-icon {
    color: rgba(255, 255, 255, 0.72);
    font-size: 15px;
}

.wifi-item.connected .wifi-icon,
.wifi-check {
    color: rgba(255, 255, 255, 0.96);
    font-weight: bold;
}

.wifi-lock {
    color: rgba(255, 255, 255, 0.60);
    font-size: 12px;
}

.wifi-status {
    color: rgba(255, 255, 255, 0.65);
    font-size: 12px;
}

.wifi-status.error {
    color: @danger_red;
}

.drawer {
    background-color: transparent;
    border: none;
    padding: 4px 12px 12px 12px;
}

.drawer.pass-drawer {
    padding: 4px 4px 12px 4px;
}

entry.pass-entry {
    background-image: none;
    background-color: rgba(255, 255, 255, 0.10);
    color: rgba(255, 255, 255, 0.94);
    caret-color: rgba(255, 255, 255, 0.94);
    border: none;
    border-radius: 1000px;
    box-shadow: none;
    padding: 7px 42px 7px 16px;
    min-height: 28px;
    transition: background-color 140ms ease;
}

entry.pass-entry:focus {
    background-color: rgba(255, 255, 255, 0.15);
}

entry.pass-entry.error {
    background-color: rgba(229, 83, 75, 0.20);
    border: none;
}

button.eye-btn {
    background-image: none;
    background-color: transparent;
    color: rgba(255, 255, 255, 0.65);
    border: none;
    border-radius: 1000px;
    padding: 4px 8px;
    min-height: 0;
    min-width: 0;
    font-size: 13px;
}

button.eye-btn:hover {
    color: rgba(255, 255, 255, 0.96);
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


def nm_env():
    env = os.environ.copy()
    env["LC_ALL"] = "C"
    return env


def run_cmd(args, input_text=None, timeout=20):
    return subprocess.run(
        args,
        input=input_text,
        capture_output=True,
        text=True,
        env=nm_env(),
        timeout=timeout,
    )


def split_nmcli_terse(line, max_splits):
    parts = []
    buf = []
    i = 0
    n = len(line)
    splits = 0
    while i < n:
        ch = line[i]
        if ch == "\\" and i + 1 < n:
            buf.append(line[i + 1])
            i += 2
        elif ch == ":" and splits < max_splits:
            parts.append("".join(buf))
            buf = []
            splits += 1
            i += 1
        else:
            buf.append(ch)
            i += 1
    parts.append("".join(buf))
    return parts


def signal_icon(sig):
    if sig >= 80:
        return "󰤨"
    if sig >= 60:
        return "󰤥"
    if sig >= 40:
        return "󰤢"
    if sig >= 20:
        return "󰤟"
    return "󰤯"


def compute_xoffset():
    """Alinea el borde izquierdo del popup con el inicio de la píldora derecha (cx - 100)."""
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
                left = cx - mon_x - 100
                max_left = logical_w - MENU_WIDTH - 12
                return max(12, min(left, max_left))
    except Exception:
        pass
    return 12


def get_radio_and_rfkill():
    """Devuelve (radio_on, hard_blocked, soft_blocked)."""
    radio_on = False
    try:
        r = run_cmd(["nmcli", "radio", "wifi"], timeout=5)
        radio_on = r.stdout.strip().lower() == "enabled"
    except Exception:
        pass

    hard, soft = False, False
    try:
        r = run_cmd(["rfkill", "list", "wifi"], timeout=5)
        for line in r.stdout.splitlines():
            low = line.strip().lower()
            if low.startswith("hard blocked: yes"):
                hard = True
            elif low.startswith("soft blocked: yes"):
                soft = True
    except Exception:
        pass
    return radio_on, hard, soft


def get_saved_wifi_profiles():
    """Devuelve lista de (nombre_perfil, ssid) SOLO para perfiles 802-11-wireless."""
    profiles = []
    try:
        r = run_cmd(["nmcli", "-t", "-f", "TYPE,NAME", "connection", "show"], timeout=5)
        for line in r.stdout.splitlines():
            if not line:
                continue
            parts = split_nmcli_terse(line, 1)
            if len(parts) < 2 or parts[0] != "802-11-wireless":
                continue
            name = parts[1]
            sr = run_cmd(["nmcli", "-g", "802-11-wireless.ssid", "connection", "show", "id", name], timeout=5)
            ssid = sr.stdout.strip() or name
            profiles.append((name, ssid))
    except Exception:
        pass
    return profiles


def list_wifi_networks():
    """Lista redes visibles en IFACE, deduplicadas por SSID (mayor señal), sin ocultas.
    Usa la caché de NetworkManager (--rescan no): instantáneo, nunca bloquea la interfaz."""
    best = {}
    try:
        r = run_cmd(
            ["nmcli", "-t", "-f", "IN-USE,SIGNAL,SECURITY,SSID", "device", "wifi", "list", "ifname", IFACE, "--rescan", "no"],
            timeout=10,
        )
        for line in r.stdout.splitlines():
            if not line:
                continue
            parts = split_nmcli_terse(line, 3)
            if len(parts) < 4:
                continue
            in_use = parts[0].strip() == "*"
            try:
                sig = int(parts[1].strip())
            except ValueError:
                sig = 0
            sec = parts[2].strip()
            ssid = parts[3]
            if not ssid:
                continue
            if ssid not in best:
                best[ssid] = {"ssid": ssid, "signal": sig, "security": sec, "in_use": in_use}
            else:
                if sig > best[ssid]["signal"]:
                    best[ssid]["signal"] = sig
                    best[ssid]["security"] = sec
                if in_use:
                    best[ssid]["in_use"] = True
    except Exception:
        pass
    items = list(best.values())
    items.sort(key=lambda d: (1 if d["in_use"] else 0, d["signal"]), reverse=True)
    return items


class WifiMenuWindow(Gtk.Window):
    def __init__(self):
        super().__init__()
        self.active_revealer = None
        self.active_container = None
        self.busy = False
        self.closing = False

        # Ventana transparente real para esquinas redondeadas + blur de Hyprland
        self.set_app_paintable(True)
        visual = self.get_screen().get_rgba_visual()
        if visual is not None:
            self.set_visual(visual)

        GtkLayerShell.init_for_window(self)
        GtkLayerShell.set_layer(self, GtkLayerShell.Layer.OVERLAY)
        GtkLayerShell.set_namespace(self, "wofi")
        GtkLayerShell.set_keyboard_mode(self, GtkLayerShell.KeyboardMode.EXCLUSIVE)
        # Fondo transparente a pantalla completa: cierra SOLO al clicar fuera, no al mover el cursor
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.TOP, True)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.BOTTOM, True)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.LEFT, True)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.RIGHT, True)

        self.connect("key-press-event", self.on_key_press)
        self.connect("destroy", self.on_destroy)

        # Cierre limpio ante SIGTERM (cuando se vuelve a clicar el icono en waybar)
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, self.safe_close)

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

        # Cabecera minimalista: solo "Wi-Fi" y botón de actualizar
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        title = Gtk.Label(label="Wi-Fi")
        title.get_style_context().add_class("header-title")
        title.set_xalign(0)
        header.pack_start(title, True, True, 0)

        self.rescan_btn = Gtk.Button(label="󰑐")
        self.rescan_btn.set_tooltip_text("Actualizar redes")
        self.rescan_btn.get_style_context().add_class("icon-btn")
        self.rescan_btn.connect("clicked", self.on_rescan)
        header.pack_end(self.rescan_btn, False, False, 0)

        card.pack_start(header, False, False, 0)

        sep = Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)
        sep.get_style_context().add_class("sep")
        card.pack_start(sep, False, False, 0)

        # Contenedor desplazable con rueda del ratón y barra de scroll invisible
        self.scroll = Gtk.ScrolledWindow()
        self.scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.EXTERNAL)
        self.scroll.set_propagate_natural_height(True)
        self.scroll.set_min_content_height(280)
        self.scroll.set_max_content_height(420)

        self.list_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.scroll.add(self.list_box)
        card.pack_start(self.scroll, True, True, 0)

        self.refresh_ui()
        self.show_all()

        # Escaneo en segundo plano: la ventana ya está visible con la caché
        self.start_background_rescan()

    def start_background_rescan(self):
        def finish():
            # No reconstruir la lista si el usuario está escribiendo una contraseña o en plena acción
            if not self.closing and not self.busy and self.active_revealer is None:
                self.refresh_ui()
            return False

        def task():
            try:
                run_cmd(["nmcli", "device", "wifi", "rescan", "ifname", IFACE], timeout=10)
                time.sleep(1.5)
            except Exception:
                pass
            finally:
                GLib.idle_add(finish)

        threading.Thread(target=task, daemon=True).start()

    def safe_close(self):
        if not self.closing:
            self.closing = True
            self.close()
        return False

    def on_destroy(self, _widget):
        self.closing = True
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

    def refresh_ui(self):
        if self.closing:
            return
        self.clear_list()

        if not os.path.isdir(f"/sys/class/net/{IFACE}"):
            self.show_message(f"No se encontró la interfaz {IFACE}")
            return

        radio_on, hard_blocked, soft_blocked = get_radio_and_rfkill()

        if hard_blocked:
            self.show_message("󰖪  Wi-Fi bloqueado por hardware (tecla Fn)")
            return

        if not radio_on or soft_blocked:
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
            lbl = Gtk.Label(label="󰖪  Wi-Fi desactivado")
            lbl.get_style_context().add_class("muted-label")
            btn = Gtk.Button(label="Activar Wi-Fi")
            btn.get_style_context().add_class("action-btn")
            btn.connect("clicked", self.on_enable_radio)
            box.pack_start(lbl, False, False, 0)
            box.pack_start(btn, False, False, 0)
            self.list_box.pack_start(box, False, False, 4)
            self.list_box.show_all()
            return

        saved = get_saved_wifi_profiles()
        saved_by_ssid = {ssid: name for name, ssid in saved}
        networks = list_wifi_networks()

        if not networks:
            self.show_message("󰤮  No se encontraron redes Wi-Fi")
            return

        for net in networks:
            self.add_network_row(net, saved_by_ssid.get(net["ssid"]))

        self.list_box.show_all()

    def add_network_row(self, net, saved_profile):
        ssid = net["ssid"]
        sec = net["security"]
        in_use = net["in_use"]
        is_protected = bool(sec) and sec != "--"

        container = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        container.get_style_context().add_class("wifi-item")
        if in_use:
            container.get_style_context().add_class("connected")

        btn = Gtk.Button()
        btn.get_style_context().add_class("wifi-row")

        hbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        icon_lbl = Gtk.Label(label=signal_icon(net["signal"]))
        icon_lbl.set_size_request(18, -1)
        icon_lbl.set_xalign(0.5)
        icon_lbl.get_style_context().add_class("wifi-icon")
        hbox.pack_start(icon_lbl, False, False, 0)

        name_lbl = Gtk.Label(label=ssid)
        name_lbl.set_xalign(0)
        name_lbl.set_ellipsize(Pango.EllipsizeMode.END)
        hbox.pack_start(name_lbl, True, True, 0)

        status_lbl = Gtk.Label(label="")
        status_lbl.set_no_show_all(True)
        status_lbl.get_style_context().add_class("wifi-status")
        hbox.pack_end(status_lbl, False, False, 0)

        if is_protected:
            lock_lbl = Gtk.Label(label="󰌾")
            lock_lbl.get_style_context().add_class("wifi-lock")
            hbox.pack_end(lock_lbl, False, False, 0)

        if in_use:
            chk_lbl = Gtk.Label(label="✓")
            chk_lbl.get_style_context().add_class("wifi-check")
            hbox.pack_end(chk_lbl, False, False, 0)

        btn.add(hbox)
        container.pack_start(btn, False, False, 0)

        # Desplegable suave dentro del mismo fondo que envuelve la red
        revealer = Gtk.Revealer()
        revealer.set_transition_type(Gtk.RevealerTransitionType.SLIDE_DOWN)
        revealer.set_transition_duration(180)
        revealer.set_reveal_child(False)

        if in_use:
            drawer = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            drawer.set_homogeneous(True)
            drawer.get_style_context().add_class("drawer")

            disc_btn = Gtk.Button(label="Desconectar")
            disc_btn.get_style_context().add_class("danger-btn")
            disc_btn.connect("clicked", self.on_disconnect, status_lbl)
            drawer.pack_start(disc_btn, True, True, 0)

            if saved_profile:
                forg_btn = Gtk.Button(label="Olvidar")
                forg_btn.get_style_context().add_class("danger-btn")
                forg_btn.connect("clicked", self.on_forget_profile, saved_profile, status_lbl)
                drawer.pack_start(forg_btn, True, True, 0)

            revealer.add(drawer)
            btn.connect("clicked", self.on_toggle_revealer, container, revealer, None)
        elif saved_profile or not is_protected:
            btn.connect("clicked", self.on_connect_direct, ssid, saved_profile, status_lbl)
        else:
            drawer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
            drawer.get_style_context().add_class("drawer")
            drawer.get_style_context().add_class("pass-drawer")

            # Overlay para colocar el botón de mostrar contraseña DENTRO del input
            overlay = Gtk.Overlay()
            overlay.set_margin_start(8)
            overlay.set_margin_end(8)

            entry = Gtk.Entry()
            entry.set_visibility(False)
            entry.set_placeholder_text("Contraseña...")
            entry.get_style_context().add_class("pass-entry")
            entry.connect("changed", lambda e: e.get_style_context().remove_class("error"))
            overlay.add(entry)

            eye_btn = Gtk.Button(label="󰈈")
            eye_btn.set_tooltip_text("Mostrar / ocultar contraseña")
            eye_btn.set_can_focus(False)
            eye_btn.set_halign(Gtk.Align.END)
            eye_btn.set_valign(Gtk.Align.CENTER)
            eye_btn.set_margin_end(10)
            eye_btn.get_style_context().add_class("eye-btn")

            def toggle_eye(_b, ent=entry, eb=eye_btn):
                vis = not ent.get_visibility()
                ent.set_visibility(vis)
                eb.set_label("󰈉" if vis else "󰈈")

            eye_btn.connect("clicked", toggle_eye)
            overlay.add_overlay(eye_btn)

            # Solo se conecta con Enter (sin botón Conectar)
            entry.connect("activate", self.on_connect_protected, ssid, sec, overlay)

            drawer.pack_start(overlay, False, False, 0)
            revealer.add(drawer)
            btn.connect("clicked", self.on_toggle_revealer, container, revealer, entry)

        container.pack_start(revealer, False, False, 0)
        self.list_box.pack_start(container, False, False, 0)

    def on_toggle_revealer(self, _btn, container, revealer, entry):
        if self.busy:
            return
        opening = not revealer.get_reveal_child()
        self.collapse_active()
        if opening:
            container.get_style_context().add_class("expanded")
            revealer.set_reveal_child(True)
            self.active_revealer = revealer
            self.active_container = container
            if entry is not None:
                GLib.idle_add(entry.grab_focus)

    def shake_widget(self, overlay, entry):
        """Animación horizontal de shake estilo iOS/macOS cuando falla la contraseña."""
        if self.closing:
            return
        entry.get_style_context().add_class("error")
        base = 8
        offsets = [8, -8, 7, -7, 5, -5, 3, -3, 0]
        state = {"i": 0}

        def step():
            if self.closing:
                return False
            idx = state["i"]
            if idx >= len(offsets):
                overlay.set_margin_start(base)
                overlay.set_margin_end(base)
                entry.grab_focus()
                return False
            dx = offsets[idx]
            overlay.set_margin_start(base + dx)
            overlay.set_margin_end(base - dx)
            state["i"] += 1
            return True

        GLib.timeout_add(30, step)

    def on_rescan(self, _btn):
        if self.busy:
            return
        self.busy = True
        self.rescan_btn.set_sensitive(False)

        def finish():
            self.busy = False
            if not self.closing:
                self.rescan_btn.set_sensitive(True)
                self.refresh_ui()
            return False

        def task():
            try:
                run_cmd(["nmcli", "device", "wifi", "rescan", "ifname", IFACE], timeout=10)
                time.sleep(1.2)
            finally:
                GLib.idle_add(finish)

        threading.Thread(target=task, daemon=True).start()

    def on_enable_radio(self, _btn):
        if self.busy:
            return
        self.busy = True
        self.show_message("󰑐  Activando Wi-Fi y buscando redes...")

        def finish():
            self.busy = False
            if not self.closing:
                self.refresh_ui()
            return False

        def task():
            try:
                run_cmd(["nmcli", "radio", "wifi", "on"], timeout=10)
                time.sleep(2.0)
                run_cmd(["nmcli", "device", "wifi", "rescan", "ifname", IFACE], timeout=10)
                time.sleep(1.0)
            finally:
                GLib.idle_add(finish)

        threading.Thread(target=task, daemon=True).start()

    def on_disconnect(self, _btn, status_lbl):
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
                run_cmd(["nmcli", "device", "disconnect", IFACE], timeout=10)
            finally:
                GLib.idle_add(finish)

        threading.Thread(target=task, daemon=True).start()

    def on_forget_profile(self, _btn, profile_name, status_lbl):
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
                tr = run_cmd(["nmcli", "-g", "connection.type", "connection", "show", "id", profile_name], timeout=5)
                if tr.stdout.strip() == "802-11-wireless":
                    run_cmd(["nmcli", "connection", "delete", "id", profile_name], timeout=10)
            finally:
                GLib.idle_add(finish)

        threading.Thread(target=task, daemon=True).start()

    def on_connect_direct(self, _btn, ssid, saved_profile, status_lbl):
        if self.busy:
            return
        self.busy = True
        status_lbl.get_style_context().remove_class("error")
        status_lbl.set_text("Conectando...")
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
            return False

        def task():
            ok = False
            try:
                if saved_profile:
                    r = run_cmd(["nmcli", "--wait", "15", "connection", "up", "id", saved_profile, "ifname", IFACE], timeout=20)
                else:
                    r = run_cmd(["nmcli", "--wait", "15", "device", "wifi", "connect", ssid, "ifname", IFACE], timeout=20)
                ok = r.returncode == 0
            finally:
                GLib.idle_add(finish, ok)

        threading.Thread(target=task, daemon=True).start()

    def on_connect_protected(self, entry, ssid, sec, overlay):
        if self.busy:
            return
        password = entry.get_text()
        if not password or "802.1X" in sec:
            self.shake_widget(overlay, entry)
            return

        key_mgmt = "sae" if ("WPA3" in sec and "WPA2" not in sec) else "wpa-psk"
        # WPA-PSK exige entre 8 y 63 caracteres: shake inmediato sin esperar timeout de nmcli
        if key_mgmt == "wpa-psk" and (len(password) < 8 or len(password) > 63):
            entry.set_text("")
            self.shake_widget(overlay, entry)
            return

        entry.set_text("")
        entry.set_placeholder_text("Conectando...")
        entry.set_sensitive(False)
        self.busy = True

        def finish(ok):
            self.busy = False
            if self.closing:
                return False
            entry.set_sensitive(True)
            entry.set_placeholder_text("Contraseña...")
            if ok:
                self.safe_close()
            else:
                self.shake_widget(overlay, entry)
            return False

        def task():
            nonlocal password
            ok = False
            try:
                # 1) Crear perfil nuevo sin contraseña en argv y capturar su UUID exacto
                add = run_cmd(
                    [
                        "nmcli", "connection", "add",
                        "type", "wifi",
                        "ifname", IFACE,
                        "con-name", ssid,
                        "ssid", ssid,
                        "wifi-sec.key-mgmt", key_mgmt,
                    ],
                    timeout=10,
                )
                m = UUID_RE.search(add.stdout + "\n" + add.stderr)
                if add.returncode != 0 or not m:
                    password = ""
                    return

                created_uuid = m.group(1)

                # 2) Inyectar contraseña únicamente por stdin (nunca en argv, disco ni logs)
                edit_script = f"set 802-11-wireless-security.psk {password}\nsave persistent\nquit\n"
                password = ""
                ed = run_cmd(["nmcli", "connection", "edit", "uuid", created_uuid], input_text=edit_script, timeout=10)
                edit_script = ""
                if ed.returncode != 0 or "Error:" in ed.stdout or "Error:" in ed.stderr:
                    run_cmd(["nmcli", "connection", "delete", "uuid", created_uuid], timeout=10)
                    return

                # 3) Activar; si falla, borrar ÚNICAMENTE created_uuid
                up = run_cmd(["nmcli", "--wait", "12", "connection", "up", "uuid", created_uuid, "ifname", IFACE], timeout=18)
                if up.returncode == 0:
                    ok = True
                else:
                    run_cmd(["nmcli", "connection", "delete", "uuid", created_uuid], timeout=10)
            finally:
                password = ""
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

    try:
        provider = Gtk.CssProvider()
        provider.load_from_data(CSS.encode("utf-8"))
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(),
            provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )
        WifiMenuWindow()
        Gtk.main()
    finally:
        try:
            if os.path.exists(PID_FILE):
                with open(PID_FILE, "r", encoding="utf-8") as f:
                    if f.read().strip() == str(os.getpid()):
                        os.remove(PID_FILE)
        except OSError:
            pass


if __name__ == "__main__":
    main()
