-- Gestión de monitores (Etapa 3b: externo único, interna eDP-1 al desconectar)
local INTERNAL = "eDP-1"
local DEBOUNCE_MS = 800

-- Regla genérica para cualquier monitor futuro: máxima resolución/refresco y escala automática
hl.monitor({
    output   = "",
    mode     = "highrr",
    position = "auto",
    scale    = "auto",
})

-- Monitor externo Xiaomi 27" (HDMI-A-1): 120 Hz estables confirmados, escala 1
hl.monitor({
    output   = "HDMI-A-1",
    mode     = "1920x1080@120",
    position = "auto",
    scale    = 1,
})

local function enable_internal()
    hl.monitor({
        output   = INTERNAL,
        mode     = "1920x1080@144",
        position = "0x0",
        scale    = 1.25,
        disabled = false,
    })
end

local function disable_internal()
    hl.monitor({
        output   = INTERNAL,
        disabled = true,
    })
end

-- Por seguridad, arrancamos siempre con eDP-1 habilitada; sync_monitors() la apagará
-- solo si confirma otro monitor externo activo con resolución válida.
enable_internal()

local function is_virtual_monitor(name)
    if type(name) ~= "string" or name == "" then
        return true
    end
    return name == "FALLBACK" or name:match("^HEADLESS") ~= nil
end

local function has_active_external()
    local monitors = hl.get_monitors({ all = true })
    for _, m in ipairs(monitors) do
        if m.name ~= INTERNAL
            and not is_virtual_monitor(m.name)
            and m.enabled
            and (m.width or 0) > 0
            and (m.height or 0) > 0
        then
            return true
        end
    end
    return false
end

local function is_internal_enabled()
    local m = hl.get_monitor(INTERNAL)
    return m ~= nil and m.enabled == true
end

local function sync_monitors()
    if has_active_external() then
        if is_internal_enabled() then
            disable_internal()
        end
    else
        if not is_internal_enabled() then
            enable_internal()
        end
    end
end

-- Debounce con hl.timer (oneshot) para absorber cortes breves de señal HDMI
local debounce_timer = nil

local function schedule_sync(delay_ms)
    if debounce_timer ~= nil then
        debounce_timer:set_enabled(false)
    end
    debounce_timer = hl.timer(function()
        debounce_timer = nil
        sync_monitors()
    end, { timeout = delay_ms or DEBOUNCE_MS, type = "oneshot" })
end

-- Ignorar eventos de eDP-1 y de monitores virtuales (FALLBACK/HEADLESS)
-- para evitar bucles y respetar el atajo de emergencia SUPER+SHIFT+P
local function is_ignored_event(mon)
    local name = nil
    if type(mon) == "string" then
        name = mon
    elseif type(mon) == "userdata" or type(mon) == "table" then
        name = mon.name
    end
    if name == nil then
        return false
    end
    return name == INTERNAL or is_virtual_monitor(name)
end

hl.on("monitor.added", function(mon)
    if not is_ignored_event(mon) then
        schedule_sync(DEBOUNCE_MS)
    end
end)

hl.on("monitor.removed", function(mon)
    if not is_ignored_event(mon) then
        schedule_sync(DEBOUNCE_MS)
    end
end)

-- Cubre tanto el arranque con HDMI ya conectado como un hyprctl reload
hl.on("hyprland.start", function()
    schedule_sync(DEBOUNCE_MS)
end)

schedule_sync(DEBOUNCE_MS)
