-- Window and layer rules.

-- Client maximize requests are dropped, as in upstream's default config:
-- since 0.49 kitty reopens in the state its last window closed in, and a
-- tiled window reads as maximized to clients, so every new terminal asked to
-- cover the workspace. SUPER+D still maximizes.
hl.window_rule({ match = { class = ".*" }, suppress_event = "maximize" })

-- Dialogs and pickers float.
hl.window_rule({ match = { class = "^(xdg-desktop-portal-gtk|xdg-desktop-portal-hyprland|hyprland-share-picker)$" }, float = true })
hl.window_rule({ match = { class = "^(org.fcitx.)" }, float = true })
hl.window_rule({ match = { class = "^(nm-connection-editor)$" }, float = true })
hl.window_rule({ match = { class = "^(pavucontrol|org.pulseaudio.pavucontrol)$" }, float = true })
hl.window_rule({ match = { class = "^(swappy)$" }, float = true })
hl.window_rule({ match = { title = "^(Open File|Save File|Save As|Open Folder)" }, float = true })

hl.window_rule({ match = { title = "^(Picture-in-Picture)$" }, float = true, pin = true })

-- The tablet mirror keeps Hyprland's keys: with control of the tablet on, or full
-- screen, it may ask to have them all and pass Super+Q to the tablet (the user,
-- 2026-11-07). And it stays where it opened: asking for full screen, SDL names the
-- first output, and the window went there, to that screen's workspace, whichever was
-- in use. The later rule wins, so this repeats the first rule's maximize.
hl.window_rule({ match = { class = "^(scrcpy)$" }, no_shortcuts_inhibit = true, suppress_event = "maximize fullscreenoutput" })

-- A pinned window keeps its border when unfocused, in the palette's cream/grey.
hl.window_rule({ match = { pin = true }, border_color = "rgba(ecf0c1ff) rgba(686f9aff)" })

-- Quickshell without layer-shell support opens an empty-class toplevel over
-- the bar that steals focus on hover; refuse it focus.
hl.window_rule({ match = { class = "^$", title = "^quickshell$" }, no_focus = true })

-- Only the session dialog frosts what lies behind it, under the dim it always
-- has (modules/PowerMenu.qml). No other panel dims or blurs the screen (the
-- user, 2026-11-04).
hl.layer_rule({ match = { namespace = "^(quickshell:powermenu)$" }, blur = true })

-- The bar is opaque; blurring it only costs a pass.
hl.layer_rule({ match = { namespace = "^(quickshell)$" }, blur = false })

-- The key strip is recreated on the other screen whenever the typing moves
-- there; a popin on each move flashed the caps already up.
hl.layer_rule({ match = { namespace = "^(quickshell:keys)$" }, no_anim = true })

-- The wallpaper picker's preview is a wallpaper: it is there or not, as
-- hyprpaper's is, never popping in like a panel.
hl.layer_rule({ match = { namespace = "^(quickshell:wallpaper-preview)$" }, no_anim = true })
-- A video wallpaper (VideoWallpaper.qml) plays over hyprpaper's picture, its
-- first frame, on the same background level: below zero, so it is drawn after
-- hyprpaper whichever surface came first (hyprpaper makes its surfaces again
-- for a screen plugged in), and there or not as hyprpaper's picture is.
hl.layer_rule({ match = { namespace = "^(quickshell:video-wallpaper)$" }, order = -1, no_anim = true })

-- The desktop widgets come and go with the windows over them, and fade in
-- on their own; the edit mode covers the screen, where a pop-in would
-- scale every widget at once.
hl.layer_rule({ match = { namespace = "^(quickshell:widgets|quickshell:widget-editor)$" }, no_anim = true })

-- Hyprland draws the layers of a level by descending order, so the lowest
-- order is drawn last, on top (0.56.2, Renderer.cpp arrangeLayersForMonitor).

-- The screensaver's black: a 1x1 transparent layer whose dim_around fills
-- its output with #000000 (decoration.dim_around = 1.0, general.lua). Below
-- zero to cover every other overlay, toasts included; no animation, so a
-- wake is instant. Never above_lock: a screensaver is not a lock.
hl.layer_rule({ match = { namespace = "^(quickshell:screensaver)$" }, dim_around = true, no_anim = true, order = -10 })

-- The session dialog goes over that black: it is the way to sign out or
-- shut down, and under a black that failed to lift (the panel after the
-- external was unplugged, 2026-10-17) the power key opened it out of sight,
-- so the machine seemed not to react. It opens only when asked for.
hl.layer_rule({ match = { namespace = "^(quickshell:powermenu)$" }, order = -15 })

-- The Identify badges go over every other layer of their level (the
-- Displays card, the screensaver's black), so a numbered screen can always
-- be read.
hl.layer_rule({ match = { namespace = "^(quickshell:displays-identify)$" }, order = -20 })

-- The unlock's sweep (UnlockSweep.qml) over everything, the screensaver's
-- black included, as the lock screen was; mapped under the lock, so no
-- animation of its own.
hl.layer_rule({ match = { namespace = "^(quickshell:unlock)$" }, no_anim = true, order = -30 })

-- The capture overlays (slurp's namespace is "selection") map at once: with
-- the popin they came up 100 ms late, and Hyprland releases every held button
-- when a keyboard-taking overlay maps, so a drag begun earlier was lost.
hl.layer_rule({ match = { namespace = "^(selection|hyprpicker)$" }, no_anim = true })

-- Idle inhibit only for fullscreen media, not a fullscreen terminal.
hl.window_rule({ match = { class = "^(mpv|vlc)$" }, idle_inhibit = "fullscreen" })
