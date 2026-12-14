-- Binds propios añadidos por el rice (los binds originales siguen en hyprland.lua)

-- Bloquear pantalla (hyprlock-custom con fallback automático a /usr/bin/hyprlock)
hl.bind("SUPER + L", hl.dsp.exec_cmd("/home/mato5/.config/hypr/scripts/lock.sh"))

-- Maximizar ventana (mantiene waybar) y pantalla completa real (oculta waybar)
hl.bind("SUPER + F",         hl.dsp.window.fullscreen({ mode = "maximized",  action = "toggle" }))
hl.bind("SUPER + SHIFT + F", hl.dsp.window.fullscreen({ mode = "fullscreen", action = "toggle" }))

-- Captura de pantalla completa -> portapapeles (pega con ctrl+v)
hl.bind("Print", hl.dsp.exec_cmd("grim - | wl-copy --type image/png"))

-- Captura de una región (arrastra con el ratón; Esc cancela) -> portapapeles
hl.bind("SUPER + SHIFT + S", hl.dsp.exec_cmd("grim -g \"$(slurp)\" - | wl-copy --type image/png"))

-- Emergencia: forzar encendido de la pantalla interna eDP-1 (funciona incluso bloqueado)
hl.bind("SUPER + SHIFT + P", function()
    hl.monitor({
        output   = "eDP-1",
        mode     = "1920x1080@144",
        position = "0x0",
        scale    = 1.25,
        disabled = false,
    })
end, { locked = true })
