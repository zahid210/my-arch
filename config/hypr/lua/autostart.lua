-- Autostart: procesos que se lanzan al iniciar Hyprland
hl.on("hyprland.start", function()
     hl.exec_cmd("hyprctl setcursor capitaine-cursors 24")
     hl.exec_cmd("hyprpaper")
     hl.exec_cmd("waybar")
     hl.exec_cmd("~/.config/waybar/scripts/dynamic-island.py")
     hl.exec_cmd("mako")
     hl.exec_cmd("systemctl --user start hyprpolkitagent")
     -- Escala 1.25 (Xft.dpi 120) para apps XWayland; requiere xorg-xrdb
     hl.exec_cmd("command -v xrdb >/dev/null && xrdb -merge ~/.Xresources")
end)
