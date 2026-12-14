-- Paleta central: Negro mate / Carbón (acento: gris neutro)
-- Edita aquí los colores; el resto de módulos los leen de esta tabla.
-- Valores en hex RRGGBB (sin #).
local M = {}

M.palette = {
    rosewater = "f5e0dc", flamingo = "f2cdcd", pink     = "f5c2e7", mauve    = "cba6f7",
    red       = "e5534b", maroon   = "eba0ac", peach    = "fab387", yellow   = "f9e2af",
    green     = "a6e3a1", teal     = "94e2d5", sky      = "89dceb", sapphire = "74c7ec",
    blue      = "89b4fa", lavender = "b4befe",
    gray      = "a1a1aa", lightgray = "d4d4d8",
    text      = "e4e4e7", subtext1 = "d4d4d8", subtext0 = "a1a1aa",
    overlay2  = "71717a", overlay1 = "52525b", overlay0 = "3f3f46",
    surface2  = "3f3f46", surface1 = "2c2c31", surface0 = "1f1f23",
    base      = "121214", mantle   = "0c0c0e", crust    = "09090b",
}

-- Color de acento principal y secundario
M.accent  = "gray"
M.accent2 = "lightgray"

-- Devuelve "rgba(RRGGBBAA)" para Hyprland. alpha es hex de 2 dígitos (default "ff").
function M.rgba(name, alpha)
    return "rgba(" .. M.palette[name] .. (alpha or "ff") .. ")"
end

return M
