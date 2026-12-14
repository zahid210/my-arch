#!/usr/bin/env python3
"""Backend ligero de org.freedesktop.impl.portal.Wallpaper para Hyprland.
Activado bajo demanda por D-Bus cuando Nautilus (u otra app) llama a
'Establecer como fondo...'; ejecuta ~/.config/hypr/scripts/set-wallpaper.sh
y se cierra solo tras 15s de inactividad (0% RAM/CPU en reposo).
"""

import os
import subprocess
import urllib.parse

import gi

gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib

BUS_NAME = "org.freedesktop.impl.portal.desktop.hyprwallpaper"
OBJ_PATH = "/org/freedesktop/portal/desktop"
SCRIPT = os.path.expanduser("~/.config/hypr/scripts/set-wallpaper.sh")
IDLE_EXIT_SEC = 15

INTERFACE_XML = """
<node>
  <interface name="org.freedesktop.impl.portal.Wallpaper">
    <method name="SetWallpaperURI">
      <arg type="o" name="handle" direction="in"/>
      <arg type="s" name="app_id" direction="in"/>
      <arg type="s" name="parent_window" direction="in"/>
      <arg type="s" name="uri" direction="in"/>
      <arg type="a{sv}" name="options" direction="in"/>
      <arg type="u" name="response" direction="out"/>
    </method>
  </interface>
</node>
"""


def main():
    loop = GLib.MainLoop()
    idle_id = [None]

    def reset_idle():
        if idle_id[0] is not None:
            GLib.source_remove(idle_id[0])
        idle_id[0] = GLib.timeout_add_seconds(IDLE_EXIT_SEC, lambda: (loop.quit(), False)[1])

    def on_method_call(_conn, _sender, _obj_path, _iface, method_name, params, invocation):
        reset_idle()
        if method_name != "SetWallpaperURI":
            invocation.return_dbus_error("org.freedesktop.DBus.Error.UnknownMethod", method_name)
            return

        _handle, _app_id, _parent, uri, _options = params.unpack()
        parsed = urllib.parse.urlparse(uri)
        if parsed.scheme != "file":
            invocation.return_value(GLib.Variant("(u)", (2,)))
            return

        path = urllib.parse.unquote(parsed.path)
        if not os.path.isfile(path):
            invocation.return_value(GLib.Variant("(u)", (2,)))
            return

        # Lanzar en segundo plano para no agotar el timeout de D-Bus mientras pkexec pide contraseña
        try:
            subprocess.Popen(
                [SCRIPT, path],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
            invocation.return_value(GLib.Variant("(u)", (0,)))
        except Exception:
            invocation.return_value(GLib.Variant("(u)", (2,)))

    node_info = Gio.DBusNodeInfo.new_for_xml(INTERFACE_XML)

    def on_bus_acquired(conn, _name):
        conn.register_object(OBJ_PATH, node_info.interfaces[0], on_method_call, None, None)
        reset_idle()

    def on_name_lost(_conn, _name):
        loop.quit()

    Gio.bus_own_name(
        Gio.BusType.SESSION,
        BUS_NAME,
        Gio.BusNameOwnerFlags.NONE,
        on_bus_acquired,
        None,
        on_name_lost,
    )
    loop.run()


if __name__ == "__main__":
    main()
