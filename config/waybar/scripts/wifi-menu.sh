#!/usr/bin/env bash
# Lanzador del mini-widget Wi-Fi GTK3 y atajo de clic derecho para la radio Wi-Fi (wlp3s0)

set -u

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PID_FILE="${XDG_RUNTIME_DIR:-/tmp}/waybar-wifi-menu-$(id -u).pid"

if [[ "${1:-}" == "--toggle-radio" ]]; then
    # Si el menú estaba abierto, ciérralo para no dejar un estado desactualizado
    if [[ -f "$PID_FILE" ]]; then
        old_pid="$(cat "$PID_FILE" 2>/dev/null || true)"
        [[ "$old_pid" =~ ^[0-9]+$ ]] && kill -TERM "$old_pid" 2>/dev/null || true
    fi

    if LC_ALL=C rfkill list wifi 2>/dev/null | grep -qi "Hard blocked: yes"; then
        exit 1
    fi

    state="$(LC_ALL=C nmcli radio wifi 2>/dev/null || echo "")"
    if [[ "$state" == "enabled" ]]; then
        LC_ALL=C nmcli radio wifi off >/dev/null 2>&1 || true
    else
        LC_ALL=C nmcli radio wifi on >/dev/null 2>&1 || true
    fi
    exit 0
fi

exec python3 "$SCRIPT_DIR/wifi-menu.py"
