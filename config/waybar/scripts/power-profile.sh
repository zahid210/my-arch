#!/usr/bin/env bash
# Módulo Waybar para el logo de Arch (plan de energía: balanced <-> performance)
set -euo pipefail

get_profile() {
    powerprofilesctl get 2>/dev/null || echo "balanced"
}

if [[ "${1:-}" == "--toggle" ]]; then
    curr="$(get_profile)"
    if [[ "$curr" == "performance" ]]; then
        powerprofilesctl set balanced >/dev/null 2>&1 || true
    else
        powerprofilesctl set performance >/dev/null 2>&1 || true
    fi
    pkill -RTMIN+8 waybar 2>/dev/null || true
    exit 0
fi

prof="$(get_profile)"
if [[ "$prof" == "performance" ]]; then
    printf '{"text":"","class":"performance"}\n'
else
    printf '{"text":"","class":"balanced"}\n'
fi
