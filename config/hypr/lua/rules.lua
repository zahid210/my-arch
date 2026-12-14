-- Reglas de capas (layer rules): blur para waybar, wofi (popups Wi-Fi/BT), rofi y mako
-- ignore_alpha = 0.25: ignora el fondo transparente y las sombras externas (alpha <= 0.20)
-- para desenfocar únicamente la superficie de cristal (alpha = 0.60).
hl.layer_rule({
    name  = "blur-waybar",
    match = { namespace = "^waybar$" },
    blur  = true,
    ignore_alpha = 0.25,
})

hl.layer_rule({
    name  = "blur-wofi",
    match = { namespace = "^wofi$" },
    blur  = true,
    ignore_alpha = 0.25,
})

hl.layer_rule({
    name  = "blur-rofi",
    match = { namespace = "^rofi$" },
    blur  = true,
    ignore_alpha = 0.25,
})

hl.layer_rule({
    name  = "blur-mako",
    match = { namespace = "^notifications$" },
    blur  = true,
    ignore_alpha = 0.25,
})

-- Diálogo de archivos GTK (Firefox guardar/adjuntar, etc.): flotante, centrado y tamaño proporcional
hl.window_rule({
    name   = "portal-filechooser",
    match  = { class = "^xdg-desktop-portal-gtk$" },
    float  = true,
    center = true,
    size   = "(monitor_w*0.50) (monitor_h*0.60)",
})
