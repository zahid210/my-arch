-- Animaciones fluidas y suaves, sin rebote (curvas bezier sin overshoot).
-- speed: mayor = más lento (unidades de 100 ms). Para desactivar una: enabled = false.
-- Para más sobriedad baja las velocidades; para más "flow" súbelas un poco.

hl.config({
    animations = {
        enabled = true,
    },
})

-- Curvas (todas con y <= 1: no rebotan)
hl.curve("smoothOut", { type = "bezier", points = { {0.23, 1},    {0.32, 1}   } }) -- easeOutQuint
hl.curve("smoothIO",  { type = "bezier", points = { {0.65, 0.05}, {0.36, 1}   } }) -- easeInOutCubic
hl.curve("linear",    { type = "bezier", points = { {0, 0},       {1, 1}      } })
hl.curve("quick",     { type = "bezier", points = { {0.15, 0},    {0.1, 1}    } })

hl.animation({ leaf = "global",        enabled = true, speed = 10, bezier = "default" })
hl.animation({ leaf = "border",        enabled = true, speed = 6,  bezier = "smoothOut" })
hl.animation({ leaf = "windows",       enabled = true, speed = 5,  bezier = "smoothOut" })
hl.animation({ leaf = "windowsIn",     enabled = true, speed = 5,  bezier = "smoothOut", style = "popin 90%" })
hl.animation({ leaf = "windowsOut",    enabled = true, speed = 4,  bezier = "smoothOut", style = "popin 90%" })
hl.animation({ leaf = "fade",          enabled = true, speed = 4,  bezier = "quick" })
hl.animation({ leaf = "fadeIn",        enabled = true, speed = 4,  bezier = "quick" })
hl.animation({ leaf = "fadeOut",       enabled = true, speed = 3,  bezier = "quick" })
hl.animation({ leaf = "layers",        enabled = true, speed = 4,  bezier = "smoothOut" })
hl.animation({ leaf = "layersIn",      enabled = true, speed = 4,  bezier = "smoothOut", style = "fade" })
hl.animation({ leaf = "layersOut",     enabled = true, speed = 3,  bezier = "smoothOut", style = "fade" })
hl.animation({ leaf = "fadeLayersIn",  enabled = true, speed = 4,  bezier = "quick" })
hl.animation({ leaf = "fadeLayersOut", enabled = true, speed = 3,  bezier = "quick" })
hl.animation({ leaf = "workspaces",    enabled = true, speed = 5,  bezier = "smoothIO",  style = "slide" })
hl.animation({ leaf = "workspacesIn",  enabled = true, speed = 5,  bezier = "smoothIO",  style = "slide" })
hl.animation({ leaf = "workspacesOut", enabled = true, speed = 5,  bezier = "smoothIO",  style = "slide" })
hl.animation({ leaf = "zoomFactor",    enabled = true, speed = 7,  bezier = "quick" })
