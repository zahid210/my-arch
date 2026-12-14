#!/usr/bin/env python3
"""Dynamic Island minimalista (solo waveform de audio) integrada en la barra superior continua de Waybar.
- Sincronizado al VSync nativo del monitor activo (120Hz / 144Hz) vía add_tick_callback.
- En silencio: completamente transparente (centro de la barra limpio estilo macOS).
- Con audio: aparece suavemente (ease-out cubic) solo el waveform simétrico en blanco nítido,
  alimentado en tiempo real por cava (PipeWire, salida binaria 16-bit continua).
- 100% click-through y con auto-restack automático vía socket2 de Hyprland.
"""

import atexit
import math
import os
import re
import signal
import socket
import struct
import subprocess
import tempfile
import threading
import time

import cairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import GLib, Gtk, GtkLayerShell

# Geometría alineada exactamente a la barra continua superior de Waybar (height=28, margin-top=0)
WIN_W = 56
WIN_H = 28
MARGIN_TOP = 0

# Waveform simétrico centrado (6 * 2.6 + 5 * 4.0 = 35.6 px dentro de 56 px)
NUM_BARS = 6
BAR_W = 2.6
BAR_GAP = 4.0
BAR_MIN_H = 2.5
BAR_MAX_H = 14.0

# Tiempos y sensibilidad
SILENCE_THRESHOLD = 0.018
SILENCE_HOLD_SEC = 1.15

PID_FILE = os.path.join(
    os.environ.get("XDG_RUNTIME_DIR", "/tmp"),
    f"waybar-dynamic-island-{os.getuid()}.pid",
)

SUBTEXT_RGB = (255 / 255.0, 255 / 255.0, 255 / 255.0)
TEXT_RGB = (255 / 255.0, 255 / 255.0, 255 / 255.0)


def lerp(a, b, t):
    return a + (b - a) * t


def draw_rounded_rect(cr, x, y, w, h, r):
    r = min(r, w / 2.0, h / 2.0)
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2.0, 0.0)
    cr.arc(x + w - r, y + h - r, r, 0.0, math.pi / 2.0)
    cr.arc(x + r, y + h - r, r, math.pi / 2.0, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 3.0 * math.pi / 2.0)
    cr.close_path()


class CavaReader:
    """Lee frames continuos de 16 bits desde cava sobre PipeWire en un hilo en segundo plano."""

    def __init__(self, num_bars=NUM_BARS):
        self.num_bars = num_bars
        self.lock = threading.Lock()
        self.targets = [0.0] * num_bars
        self.last_audio_ts = 0.0
        self.running = True
        self.proc = None
        self.conf_path = None
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def _write_config(self):
        cfg = (
            "[general]\n"
            "framerate = 144\n"
            f"bars = {self.num_bars}\n"
            "autosens = 1\n"
            "sensitivity = 100\n"
            "sleep_timer = 1\n"
            "[input]\n"
            "method = pipewire\n"
            "source = auto\n"
            "[output]\n"
            "method = raw\n"
            "raw_target = /dev/stdout\n"
            "data_format = binary\n"
            "bit_format = 16bit\n"
            "[smoothing]\n"
            "monstercat = 1\n"
            "waves = 0\n"
            "noise_reduction = 70\n"
        )
        fd, path = tempfile.mkstemp(prefix="cava-island-", suffix=".conf")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(cfg)
        return path

    def _loop(self):
        frame_bytes = self.num_bars * 2
        fmt = f"<{self.num_bars}H"
        while self.running:
            try:
                self.conf_path = self._write_config()
                self.proc = subprocess.Popen(
                    ["cava", "-p", self.conf_path],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                )
                stdout = self.proc.stdout
                while self.running:
                    buf = stdout.read(frame_bytes)
                    if not buf or len(buf) < frame_bytes:
                        break
                    raw = struct.unpack(fmt, buf)
                    vals = [min(1.0, v / 65535.0) for v in raw]
                    peak = max(vals)
                    now = time.monotonic()
                    with self.lock:
                        self.targets = vals
                        if peak > SILENCE_THRESHOLD:
                            self.last_audio_ts = now
            except Exception:
                pass
            finally:
                self._stop_proc()
            if self.running:
                time.sleep(1.0)

    def _stop_proc(self):
        if self.proc is not None:
            try:
                self.proc.terminate()
                self.proc.wait(timeout=1.0)
            except Exception:
                try:
                    self.proc.kill()
                except Exception:
                    pass
            self.proc = None
        if self.conf_path and os.path.exists(self.conf_path):
            try:
                os.remove(self.conf_path)
            except OSError:
                pass
            self.conf_path = None

    def snapshot(self):
        with self.lock:
            return list(self.targets), self.last_audio_ts

    def stop(self):
        self.running = False
        self._stop_proc()


class DynamicIslandWindow(Gtk.Window):
    def __init__(self, reader):
        super().__init__()
        self.reader = reader
        self.levels = [0.0] * NUM_BARS
        self.expand_t = 0.0
        self.last_tick_us = None

        self.set_app_paintable(True)
        self.set_decorated(False)
        self.set_resizable(False)
        self.set_size_request(WIN_W, WIN_H)

        visual = self.get_screen().get_rgba_visual()
        if visual is not None:
            self.set_visual(visual)

        GtkLayerShell.init_for_window(self)
        GtkLayerShell.set_layer(self, GtkLayerShell.Layer.TOP)
        GtkLayerShell.set_namespace(self, "waybar")
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.TOP, True)
        GtkLayerShell.set_margin(self, GtkLayerShell.Edge.TOP, MARGIN_TOP)
        GtkLayerShell.set_exclusive_zone(self, -1)
        GtkLayerShell.set_keyboard_mode(self, GtkLayerShell.KeyboardMode.NONE)

        self.area = Gtk.DrawingArea()
        self.area.set_size_request(WIN_W, WIN_H)
        self.area.connect("draw", self.on_draw)
        self.add(self.area)

        # 100% click-through: nunca intercepta clics
        self.connect("map", self._apply_clickthrough)

        # Tick sincronizado al VSync nativo del monitor activo (120Hz externo / 144Hz portátil)
        self.area.add_tick_callback(self.on_tick)

        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, self.on_signal)
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGINT, self.on_signal)
        self.connect("destroy", lambda _w: Gtk.main_quit())

        self.show_all()
        self._start_hypr_watcher()

    def _apply_clickthrough(self, *_args):
        self.input_shape_combine_region(cairo.Region())

    @staticmethod
    def _ease_out_cubic(t):
        t = max(0.0, min(1.0, t))
        return 1.0 - (1.0 - t) ** 3

    def restack_above_waybar(self):
        if is_buried_under_waybar(os.getpid()):
            self.hide()
            self.show_all()
        return False

    def _start_hypr_watcher(self):
        sig = os.environ.get("HYPRLAND_INSTANCE_SIGNATURE")
        runtime = os.environ.get("XDG_RUNTIME_DIR")
        if not sig or not runtime:
            return
        sock_path = os.path.join(runtime, "hypr", sig, ".socket2.sock")

        def watch():
            while True:
                try:
                    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
                        s.connect(sock_path)
                        buf = ""
                        while True:
                            chunk = s.recv(4096)
                            if not chunk:
                                break
                            buf += chunk.decode("utf-8", errors="ignore")
                            while "\n" in buf:
                                line, buf = buf.split("\n", 1)
                                if (
                                    line == "openlayer>>waybar"
                                    or line.startswith("monitoradded>>")
                                    or line.startswith("monitoraddedv2>>")
                                ):
                                    time.sleep(0.15)
                                    if is_buried_under_waybar(os.getpid()):
                                        GLib.idle_add(self.restack_above_waybar)
                except OSError:
                    time.sleep(1.0)

        threading.Thread(target=watch, daemon=True).start()

    def on_signal(self):
        self.close()
        return False

    def on_tick(self, _widget, frame_clock):
        now_us = frame_clock.get_frame_time()
        if self.last_tick_us is None:
            dt = 1.0 / 120.0
        else:
            dt = max(0.001, min(0.05, (now_us - self.last_tick_us) / 1_000_000.0))
        self.last_tick_us = now_us

        targets, last_audio_ts = self.reader.snapshot()
        now = time.monotonic()
        audio_active = (now - last_audio_ts) < SILENCE_HOLD_SEC

        prev_expand = self.expand_t
        target_expand = 1.0 if audio_active else 0.0
        expand_speed = 9.5 if audio_active else 5.5
        self.expand_t += (target_expand - self.expand_t) * (1.0 - math.exp(-expand_speed * dt))
        if abs(self.expand_t - target_expand) < 0.001:
            self.expand_t = target_expand

        # Suavizado exponencial independiente del framerate (ataque ágil, caída sedosa)
        attack_k = 1.0 - math.exp(-32.0 * dt)
        decay_k = 1.0 - math.exp(-13.0 * dt)
        changed = abs(self.expand_t - prev_expand) > 1e-4

        for i in range(NUM_BARS):
            t = targets[i] if audio_active else 0.0
            cur = self.levels[i]
            k = attack_k if t > cur else decay_k
            nxt = cur + (t - cur) * k
            if nxt < 0.002 and t == 0.0:
                nxt = 0.0
            if abs(nxt - cur) > 1e-4:
                changed = True
            self.levels[i] = nxt

        if changed or self.expand_t > 0.0:
            self.area.queue_draw()

        return True

    def on_draw(self, _widget, cr):
        cr.save()
        cr.set_operator(cairo.OPERATOR_SOURCE)
        cr.set_source_rgba(0.0, 0.0, 0.0, 0.0)
        cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)

        eased = self._ease_out_cubic(self.expand_t)
        if eased <= 0.005:
            cr.restore()
            return False

        total_w = NUM_BARS * BAR_W + (NUM_BARS - 1) * BAR_GAP
        wave_start_x = (WIN_W - total_w) / 2.0
        cy = WIN_H / 2.0
        envelope = (0.72, 0.90, 1.0, 1.0, 0.90, 0.72)

        for i in range(NUM_BARS):
            lvl = self.levels[i] * envelope[i]
            bh = (BAR_MIN_H + (BAR_MAX_H - BAR_MIN_H) * lvl) * (0.45 + 0.55 * eased)
            bx = wave_start_x + i * (BAR_W + BAR_GAP)
            by = cy - bh / 2.0

            br = lerp(SUBTEXT_RGB[0], TEXT_RGB[0], min(1.0, 0.35 + 0.65 * lvl))
            bg = lerp(SUBTEXT_RGB[1], TEXT_RGB[1], min(1.0, 0.35 + 0.65 * lvl))
            bb = lerp(SUBTEXT_RGB[2], TEXT_RGB[2], min(1.0, 0.35 + 0.65 * lvl))
            ba = (0.55 + 0.45 * lvl) * eased

            draw_rounded_rect(cr, bx, by, BAR_W, bh, BAR_W / 2.0)
            cr.set_source_rgba(br, bg, bb, ba)
            cr.fill()

        cr.restore()
        return False


def replace_existing_instance():
    if os.path.exists(PID_FILE):
        try:
            with open(PID_FILE, "r", encoding="utf-8") as f:
                old_pid = int(f.read().strip())
            if old_pid != os.getpid():
                os.kill(old_pid, signal.SIGTERM)
                time.sleep(0.15)
        except Exception:
            pass
    with open(PID_FILE, "w", encoding="utf-8") as f:
        f.write(str(os.getpid()))


def cleanup_pid():
    try:
        if os.path.exists(PID_FILE):
            with open(PID_FILE, "r", encoding="utf-8") as f:
                if f.read().strip() == str(os.getpid()):
                    os.remove(PID_FILE)
    except OSError:
        pass


def is_buried_under_waybar(my_pid):
    """Devuelve True si otra superficie 'waybar' quedó apilada encima de my_pid en Layer level 2 (top)."""
    try:
        out = subprocess.check_output(["hyprctl", "layers"], text=True, timeout=1)
    except Exception:
        return False

    in_top = False
    pids = []
    for line in out.splitlines():
        s = line.strip()
        if s.startswith("Monitor ") or s.startswith("Layer level "):
            if in_top and my_pid in pids and pids[-1] != my_pid:
                return True
            in_top = s.startswith("Layer level 2")
            pids = []
        elif in_top and "namespace: waybar," in s:
            m = re.search(r"pid:\s*(\d+)", s)
            if m:
                pids.append(int(m.group(1)))

    return in_top and my_pid in pids and pids[-1] != my_pid


def wait_for_waybar(timeout=3.0):
    """Espera brevemente a que Waybar mapee su capa TOP para quedar siempre por encima."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            out = subprocess.check_output(["hyprctl", "layers"], text=True, timeout=1)
            if "namespace: waybar" in out:
                time.sleep(0.15)
                return
        except Exception:
            return
        time.sleep(0.15)


def main():
    replace_existing_instance()
    wait_for_waybar()
    reader = CavaReader(NUM_BARS)
    atexit.register(reader.stop)
    atexit.register(cleanup_pid)
    try:
        DynamicIslandWindow(reader)
        Gtk.main()
    finally:
        reader.stop()
        cleanup_pid()


if __name__ == "__main__":
    main()
