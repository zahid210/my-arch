#!/usr/bin/env bash
# Lanzador del mini-widget Bluetooth GTK3 y atajo de clic derecho (bluetoothctl power on/off, sin rfkill)

set -u

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PID_FILE="${XDG_RUNTIME_DIR:-/tmp}/waybar-bt-menu-$(id -u).pid"

if [[ "${1:-}" == "--toggle-power" ]]; then
    # Si el popup estaba abierto, ciérralo limpiamente antes de cambiar el estado
    if [[ -f "$PID_FILE" ]]; then
        old_pid="$(cat "$PID_FILE" 2>/dev/null || true)"
        [[ "$old_pid" =~ ^[0-9]+$ ]] && kill -TERM "$old_pid" 2>/dev/null || true
    fi

    if LC_ALL=C bluetoothctl show 2>/dev/null | grep -q "Powered: yes"; then
        LC_ALL=C bluetoothctl scan off >/dev/null 2>&1 || true
        LC_ALL=C bluetoothctl pairable off >/dev/null 2>&1 || true
        LC_ALL=C bluetoothctl discoverable off >/dev/null 2>&1 || true
        LC_ALL=C bluetoothctl power off >/dev/null 2>&1 || true
    else
        LC_ALL=C bluetoothctl power on >/dev/null 2>&1 || true
        LC_ALL=C bluetoothctl pairable off >/dev/null 2>&1 || true
        LC_ALL=C bluetoothctl discoverable off >/dev/null 2>&1 || true
    fi
    exit 0
fi

exec python3 "$SCRIPT_DIR/bt-menu.py"
