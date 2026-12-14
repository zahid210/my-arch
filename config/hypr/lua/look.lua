-- Aspecto: gaps, bordes, esquinas y sombras (calibrado para escala 1.25)
local colors = require("lua.colors")

-- Parámetros globales de blur (punto de partida para Liquid Glass; afectan a ventanas y capas)
-- Valores anteriores: size = 5, passes = 3, vibrancy = 0.1696, vibrancy_darkness = 0.0
local blur_size              = 7
local blur_passes            = 3
local blur_vibrancy          = 0.45
local blur_vibrancy_darkness = 0.25

hl.config({
    general = {
        -- Anterior: gaps_in = 5, gaps_out = 12, border_size = 2
        gaps_in  = 0,
        gaps_out = 0,

        border_size = 0,

        col = {
            active_border   = { colors = { colors.rgba(colors.accent, "ee"), colors.rgba(colors.accent2, "ee") }, angle = 45 },
            inactive_border = colors.rgba("surface1", "aa"),
        },

        -- Set to true to enable resizing windows by clicking and dragging on borders and gaps
        resize_on_border = false,

        -- Please see https://wiki.hypr.land/configuring/extra/tearing/ before you turn this on
        allow_tearing = false,

        layout = "dwindle",
    },

    decoration = {
        -- Anterior: rounding = 12
        rounding       = 0,
        rounding_power = 2,

        -- Change transparency of focused and unfocused windows
        active_opacity   = 0.90,
        inactive_opacity = 0.85,

        shadow = {
            enabled      = true,
            range        = 12,
            render_power = 3,
            color        = colors.rgba("crust", "99"),
        },

        -- Blur global (ajustar variables al principio del archivo)
        blur = {
            enabled           = true,
            size              = blur_size,
            passes            = blur_passes,
            noise             = 0.02,
            vibrancy          = blur_vibrancy,
            vibrancy_darkness = blur_vibrancy_darkness,
            new_optimizations = true,
        },
    },
})
