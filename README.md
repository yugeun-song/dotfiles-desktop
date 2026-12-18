# dotfiles-desktop

A Wayland desktop on Hyprland with a status bar written in QML for
quickshell. The tracked files are one laptop's settings, kept as the preset.
Within the platform below, whatever another machine differs in (outputs,
GPUs, cameras, missing optional tools) is detected and adapted to, or
reported; outside it, the installer refuses rather than half-apply.

## Premise

| Part | Expected |
|---|---|
| Distribution | Arch Linux, the one tested. Recognized by `/etc/os-release` ID, then ID_LIKE: the Arch, Debian/Ubuntu, Fedora/RHEL, openSUSE and Gentoo families, whose package managers the installer's hints name; Void and Alpine are recognized but boot without systemd. Library paths (Qt plugins, VA-API drivers, polkit agents, bash loadables) are looked for in each family's layout |
| Init | systemd, with the user manager running the session's units |
| Compositor | Hyprland 0.56 or later, which reads `hyprland.lua` (hypridle, hyprlock and hyprpaper still read hyprlang `.conf` files) |
| Shell | quickshell (`qs`) for the bar and every panel |
| Terminal | kitty, configured by [dotfiles-terminal](https://github.com/yugeun-song/dotfiles-terminal) |
| KDE pieces | Breeze (GTK theme, icons), plasma-integration (Qt platform theme), Kvantum (Qt widget style), the SpaceduckDark color scheme; hyprpolkitagent or polkit-kde-agent |
| Also expected | fcitx5 (Hangul), PipeWire, Inter, Pretendard and CaskaydiaCove Nerd Font |

`./install.sh` stops before writing anything when the distribution is not
one of these, the system was not booted with systemd, Hyprland is missing or
older than 0.56, quickshell is missing, this checkout's Hyprland config does
not load, or XDG_CONFIG_HOME, XDG_DATA_HOME or XDG_STATE_HOME differs
between the shell and the systemd user manager. Each reason comes with its
fix. Everything else is optional: its doctor line names what is absent, and
each script degrades on its own.

## Layout

```
hypr/hyprland.lua    entry point; loads hypr/config/, then ~/.config/hypr/local.lua
                     if present (untracked, never installed)
hypr/config/         env, general, monitors (output policy), rules, zoom, keybinds, execs
hypr/scripts/        what keys and units call: capture, lock, session, power,
                     camera, monitor overrides, the nested self-test
hypr/*.conf          hypridle, hyprlock, hyprpaper (seeded)
hypr/monitor_settings.lua   the output preset; monitor_settings.local.lua beside
                     it holds one machine's deviations (untracked)
quickshell/bar/      the bar and its panels
systemd/user/        the session target, one unit per long-running program
dbus/                fcitx5's D-Bus activation, pointed at its unit
bin/                 bar, unlock and xdg-terminal-exec (to ~/.local/bin), recover-desktop (to ~/)
camera/              the camera switch, its polkit action and udev rule (root's)
keyfeed/             the key overlay's reader and its polkit action (root's)
pam/                 stepped password-lockout stack (Arch only, to /etc/pam.d/system-auth)
fontconfig/          font chain (to /etc/fonts/local.conf)
gtk/ kde/ fcitx5/    GTK and Qt look (colors, the Kvantum theme), Korean input
firefox/             user.js and userChrome.css seeded into Firefox profiles
spotify/             spotify-launcher.conf flags
packages/            what install.sh installs first (apply.sh)
tuigreet/            the greeter's look (only when greetd runs tuigreet)
theme/               color notes (DESIGN.md) and the cursor theme builder
tests/               tests/run.sh; --e2e and --vm add the slower suites
```

## Install

```sh
./install.sh           # install, or update after a pull
./install.sh --check   # what is behind or in conflict; writes nothing
./install.sh --force   # install, overwriting conflicts without asking
```

Exit status: 0 everything is in place; 1 stopped, or finished with steps left
undone (listed at the end, each with its command); 2 usage.

Each step prints as a tree, one `✓` per file written, and a step with
nothing to do as one dim line; color only on a terminal, never under
`NO_COLOR`. An update writes only files that differ and reloads only their
owner: the bar when its tree changed, Hyprland when its config did, the user
manager when a unit did. The `Spaceduck-Sky` cursor theme is rebuilt only
when its scripts or the Oxygen_White theme it is drawn from changed, and
sudo is asked for, once at the start, only when one of root's files differs
or a package is to be installed.

Packages come before any file. On Arch, `packages/apply.sh` installs what
`packages/` lists and the system lacks: this repository's (`desktop.txt`)
and the user's own (`user.txt`, `user-aur.txt`), never what `excluded.txt`
leaves out (hardware and boot); pacman first, then the AUR through yay in
its review prompts; never a reinstall, never `-Sy`, only in a terminal.
Then dotfiles-terminal's `install.sh` runs, from its checkout beside this
one or in `~`.

Files are copied, never linked: **nothing edited here runs until the
installer runs again**, and a running unit keeps its old code until it
restarts. A *mirror* (the Hyprland config and scripts, the quickshell tree,
`bin/`, the units, the D-Bus service, the Spotify flags, the output preset,
the Kvantum theme, GTK's colors) is overwritten on every run, file by file.
A *seed* (fcitx5, GTK, KDE, hypridle, hyprlock, hyprpaper) is copied once and
then left to its program, which rewrites it: a newer version from here
replaces it only while the installed copy is still one this repository wrote.
One its program changed stays and is listed by `--check`; copy a change back
here to keep it, or delete the installed file to take this one.

A target whose content this repository did not write (another program
changed it, or it was there first) is a **conflict**. The installer shows a
colored diff with both sides' line numbers and asks: `y` overwrites, `n`
keeps it and stops there (what came before stays installed), `a` overwrites
this and every later conflict. Without a terminal the answer is `n`;
`--force` answers `a`. "Written by this repository" means: the same as the
source, the content recorded in `~/.local/state/dotfiles-desktop/installed`
by an earlier run, or any version committed in this checkout. Files the
repository dropped are removed only if it put them there; anything else in a
mirrored directory is left and pointed out.

Root's files (`/etc/fonts/local.conf`, `/etc/tuigreet/config.toml` under
tuigreet, the camera switch's three, the key reader's two) are shown before
sudo is asked for, since this checkout's content, which any program of the
user's could have changed, becomes root's: each file with what changes and
where its content comes from (`as on origin/main`, `committed, not on
origin/main`, `not committed`). Diffs show at once for content not as on the
upstream branch and for a copy this repository did not write (kept beside it
as `.bak-<time>`); `d` shows the rest. One answer covers them all: `y` asks
sudo and writes, `n` leaves them listed as undone. Without a terminal they
wait, unless `--force`. Where they are not so already, the installer
disables `kde-baloo`, masks the drkonqi coredump units (they crash-loop
without a display) and enables `hypridle`.

The shell, terminal, prompt and REPL helpers live in dotfiles-terminal. No
file is installed by both repositories.

## Outputs

`config/monitors.lua` decides which screens are on, inside the compositor:
with an external attached both are on, and alone the panel is the desktop.
The lid changes nothing (`follow_lid = false` in the preset): shut, the
laptop stays as it is open; `true` turns the panel off while it is shut and
locks a laptop left alone (`lock_on_lid`). It follows hotplug, re-applies on
every reload, lights the panel when nothing is lit, and never lights and
darkens outputs in one commit (that once wedged the compositor).

`hypr/monitor_settings.lua` holds the preset (scales per display
description, `auto_scale`, `main`, `workspaces`, `keep_internal`,
`follow_lid`, `lock_on_lid`);
`monitor_settings.local.lua` overrides it per field on another machine. A
display the preset does not name gets its highest refresh rate and the scale
step that lands its logical width nearest 1920 (panel) or 2560 (external).
`hyprctl repl 'return MONITORS.describe()'` shows where every value came
from. Workspaces: `dynamic` (Hyprland's own), `panel-first` (the preset: 1 on
the panel, 2-100 on the main external) or `blocks` (ten per further
external).

`Super+O` opens the Displays panel: layout presets, the workspace scheme,
and per output power, mode, scale, rotation, side and screensaver; dragging
the panel's box in the picture sets its side. Apply
writes `~/.local/state/hypr/monitor-overrides` (one `selector TAB field TAB
value` line each) through `scripts/monitor-override.sh`, then a 30 s
countdown reverts unless Keep is pressed; the deadline survives a reload, a
crash or a power-off. The lid and power keys assume logind ignores them
(`HandleLidSwitch=ignore` and variants, `HandlePowerKey=ignore`), set outside
this repository.

## Session

Every long-running program (bar, fcitx5, hyprpaper, clipboard watchers,
polkit agent, hypridle) is a user unit under `hyprland-session.target`.
`scripts/session-start.sh` imports the compositor's environment and starts
it; `hyprland-session-watch.service` stops it when the compositor's lock file
goes. `HYPRLAND_NO_SD_TARGET` keeps Hyprland 0.57 from starting the target
before the import. `Ctrl+Super+R` starts whatever died. Units restart always
(SIGTERM counts as success), capped at five starts in two minutes.

The session menu (power key, `Ctrl+Alt+Delete`, the bar's power glyph) is the
bar's, drawn over the screensaver's black; with the bar down those keys
restart it and say so. `Ctrl+Shift+Alt+Super+Delete` powers off without it.
Power-off and restart go through `scripts/session-power.sh`, which ends the
compositor before the transaction: a direct `systemctl poweroff` with an
external lit hung this machine. From a text console or typed blind into a
terminal, `~/recover-desktop` repairs a desktop that runs but cannot be
seen, a display lit but black included (`--status` only diagnoses;
`--relight` also gives every lit display a full modeset); it starts the bar
anew only when the bar is gone from a display or does not answer. `unlock`
clears a stuck lock screen.

`scripts/wallpaper.sh <image>` sets the desktop's and the lock screen's
picture; `--desktop <image>` and `--lock <image>` set one side alone, or each
its own when given together. A video works too: its first frame is stored as
the picture and a `.video` link beside it names the video, which plays muted
on the desktop while the desktop is in view (`modules/VideoWallpaper.qml`, a
player process of its own, `videowall.qml`, paused when covered and ended
after a minute of it) and under the lock screen's blur (`LockVideo.qml`).

`Super+Shift+A` (or the control center's Appearance tile, the bar's menu, the
picker's Colours…) sets the tone of the bar, its widgets and panels: black,
white, black or white after the wallpaper, or colors drawn from it and set
by hand (`modules/AppearancePanel.qml`, `services/Appearance.qml`,
`scripts/wall-tone.py`). The island stays black, but turns the bar's cream
over a dark wallpaper, as the lock screen's notch does (`lock-colours.py`).

The lock screen is Quickshell's (`quickshell/bar/lock.qml`, a process of
its own that `scripts/lock.sh` starts at a lock and that ends at the
unlock). The locker draws `hypr/hyprlock.conf`'s design as
`scripts/lock-spec.py` reads the config from `lock-fit.sh`'s copy, shakes
the typed dots and the notch at a wrong password, and counts a lockout
down. The locker's words and surfaces take their color per pixel from what
lies under them, a video too (`shaders/lockink.frag`, compiled by
`shaders/build.sh`). When Quickshell does not hold the session within a few
seconds, hyprlock locks with the same design.

The lock screen shows the date, the time, the weather and what plays, with
playback controls, to anyone walking past: the user's trade for the design.
`scripts/lock-media.py` draws the track's card, the bar's grown island
scaled up, kept with its covers in `$XDG_RUNTIME_DIR/hyprlock` until the
unlock; `scripts/lock-colours.py` picks hyprlock's text colors from the
wallpaper by the same rules, and `scripts/lock-fit.sh` keeps the panel's
proportions on every screen. The lock screen's island is a notch at the top
edge (`LockNotch.qml`) that takes the bar's island events, one at a time, a
glyph at its left end and a number or mark at its right, or a small square
of bars while music plays (`services/LockIsland.qml`,
`scripts/lock-island.sh`; hyprlock reads those events again only at the
bar's SIGUSR2).

The lock screen comes in over the desktop frosting underneath, and at the
unlock the bar sweeps the lock surface up off the desktop
(`modules/UnlockSweep.qml`). `Ctrl+Alt+Shift+L` (Lock visible in the
session dialog) runs the same lock with the live desktop left visible:
`lock.sh --glass` has the compositor draw the desktop under the lock
surface (`session_lock_xray`, for that lock alone) and
`modules/LockGlass.qml` draws only a password prompt on key press or
pointer motion.

`Ctrl+Alt+Shift+U` on a crashed locker starts a new locker: the way out is
the password, never an unlock without one. Wrong passwords lock for longer
the more there are (`pam/system-auth`, Arch only, through sudo): from the
10th a minute each, two from the 15th, doubling every five to 64 minutes
from the 40th, for the lock screen, sudo and login alike; a right password
or a reboot clears the count.

The clipboard history (`Super+V`, cliphist) lives in `$XDG_RUNTIME_DIR`, a
tmpfs gone at logout, and `cliphist-expire.timer` drops entries after half
an hour to an hour; entries a password manager marks secret are never
stored. The installer removes a history an older setup left in
`~/.cache/cliphist`.

    journalctl --user -u bar.service -f
    journalctl --user -t session-start

## Look

Qt programs draw with Kvantum, in the theme `kde/Kvantum/build.py` writes
from the bar's colors (run it after a color change); GTK 3 and 4 take the
same roles over Breeze GTK from `gtk/colors.css`, libadwaita from
`gtk/gtk-4.0.css`. Chrome and Firefox follow them when set to their GTK or
system theme; Qt 5 programs need plasma5-integration and kvantum-qt5.
Header bars carry a close button alone (`gtk/gtk-3.0.css`, `gtk-4.0.css`):
Hyprland minimizes nothing and drops a client's maximize. Qt programs draw
no title bar (`QT_WAYLAND_DISABLE_WINDOWDECORATION`); `Super+Q` closes any
window. The browsers' black and white and drag selection are set there too,
for them alone, Firefox's window buttons in its profiles
(`firefox/userChrome.css`). Text opens in Neovim, in kitty (`kde/default-editor.py`,
`bin/xdg-terminal-exec`). Dolphin opens dark: list view, a
sidebar face (`kde/dolphin.qss`), a trimmed toolbar
(`kde/dolphin-toolbar.py`), line icons (`kde/icons/`), seeded once by
`install.sh`.

## The bar

```
left     distribution badge, the ten workspaces, applications running with no
         window, the focused window's application
center   the island, a notch hung from the screen's top edge: what is playing
         (paused too), a call, OBS recording or live, a screen share, a
         camera in use, the system's events; Super+M hides it all
right    camera in use, cameras off, caps lock, input method, alarm, network,
         bluetooth, sound, cpu, memory, battery, notifications, weather,
         clock, session
```

Glyphs and short readouts, colored only past a limit (CPU and memory 90%,
battery 10%). No tooltips: hovering opens only the clock's month and the
island, grown down out of the bar into the player with a call's and OBS's
controls; only what a click or the pointer acts on lights up and takes a
hand pointer; a click on the speaker toggles mute. Each screen has its own
bar, the workspace mark and window name its own; popups open under the
pointer, summoned panels on the focused monitor, and the key overlay follows
the keyboard. Sizes are `Theme.px()` of one scale tuned on 2560x1440,
scaled by `Theme.fit(screen)`: the square root of the screen's logical area
over the reference's, floored at 1 (`monitors.lua` scales gaps and borders
the same).

The island finds a screen share by Hyprland's screencast event and a call
as a program recording a microphone, by no program's name (in PipeWire,
`scripts/share-apps.py`); OBS through its WebSocket server, which must be
switched on in OBS (`scripts/obs-auth.py` reads its port and password); the
system's events in `services/Island.qml`, shown on the screen in use. Its
colors, `Theme.island*`, are measured off the user's mockups; cover art
loads only from local files and `Theme.artHosts`.

An audio device plugged in (USB, the headphone jack, Bluetooth) takes over
output and microphone, and pulling it out hands sound back to what was in
use before, the built-in ones unless another device is still in
(`services/AudioPolicy.qml`); one plugged in while the screen is locked
waits for the unlock. The bar only sets the configured default, as a
mixer's click does, and leaves the fallback to WirePlumber; the island
tells of the wired ones (`services/AudioDevices.qml`).

The bar is the notification server (`services/Notifications.qml`): a day's
history (`Super+N` or the bell), drawn and moving as the toasts; a toast
dwells 5 s, critical 20 s; images are declined. `Super+/` lists every
binding. Weather refetches when a link comes up and when NetworkManager
sees the internet answer, so it shows within seconds of connecting. A click
on it picks the place (`modules/WeatherPanel.qml`), searched by name and
kept in the bar's state, not here; Seoul by default.

The power button opens the control center (`modules/ControlCentre.qml`),
laid out after GNOME's quick settings: the sound and where it plays, the
brightness, Wi-Fi, Bluetooth, the microphone, the cameras and the power
mode, each section opening in place. Settings go to KDE's network and
Bluetooth pages and pavucontrol-qt, a new network's password to
NetworkManager's agent; the shell takes no secret. Its buttons open the
session dialog, the Displays panel and the wallpaper picker
(`modules/WallpaperPicker.qml`, the pictures in `~/Pictures/Wallpapers`,
set through `hypr/scripts/wallpaper.sh`). Only the session dialog dims the
screen; which panels may stand together is `services/Surfaces.qml`.

The tablet mirror (the control center's Tablet tile, which finds what can be reached
and connects, `modules/MirrorPanel.qml` for its settings, or its desktop widget) shows an
Android tablet in a window by scrcpy, to share in a call; USB debugging on the tablet is
the one step it needs, and Wi-Fi starts through USB, since the firewall takes no mDNS.

Desktop widgets (`modules/WidgetDesk.qml`, rules in `services/Widgets.qml`):
a clock, a calendar, the weather and the machine, drawn only on a screen
whose desktop is in view and holding nothing while hidden. `Super+Alt+W`
moves and resizes them, `Super+Ctrl+W` holds the layout mode and the resets,
and a click opens a widget's own options; the layout is kept in
`~/.local/state/quickshell/bar/widgets.json`.

The bar writes no core file when it crashes and keeps no detailed log
(window titles, track titles); `systemctl --user set-environment
BAR_DETAILED_LOGS=1` and `bar --restart` bring the log back for chasing a
bug.

**Key overlay** (`Super+Y`): root's reader `keyfeed/keyfeed.py`
(`/usr/local/libexec/keyfeed`) opens the keyboards, then runs as nobody with
the `input` group alone, so the user needs no group that lets every program
read the keyboards. pkexec asks for an administrator's password at each
`Super+Y` that turns it on, and only then: `scripts/keyfeed-hold.py` holds
the reader in a unit of its own, so the bar's reloads and restarts keep it;
a login starts it off. No keyboard is held open while the session is
locked, another console is in front, a password is typed (a polkit,
pinentry, askpass, keyring or wallet window focused, a network or Bluetooth
settings window or prompt, or a terminal reading
with its echo off, which `scripts/inputstate.py` tells from two terminal
flags), or that watch is down. Keys are zeroed once decoded and go only to
the overlay, over the holder's socket only the bar may use, never to a file
or a log; at most five chords show, for under a second.

In Hangul mode a letter is drawn as the jamo Dubeolsik types for it (`R`
as ㄱ, `Shift+R` as ⇧ㄲ), and as the letter while Ctrl, Alt or Super is
held, since fcitx5 passes shortcuts on untouched. The bar asks fcitx5 at
each letter (a line to `scripts/inputstate.py`, carrying no key), so the
first letter after a switch is drawn in the right script.

**Screensaver**: off unless a display gets a time in the Displays panel.
After that long with nothing done on the display it goes exact black
(`dim_around`, no modeset) while someone works elsewhere, and DPMS-off once
the seat is idle; it never locks or suspends. A window that inhibits idle, an
open Displays panel or a screen share holds it off. Times live in
`~/.local/state/quickshell/bar/screensaver`.

**Badge**: the mark of the distribution `/etc/os-release` names (its ID,
else the first ID_LIKE word with a mark, else Tux). A click opens Automatic
and every mark the icon font has, 40 with a current Nerd Font; the pick
persists in `~/.local/state/quickshell/bar/badge`. Lock and sign out are in
the session menu.

**Applications with no window**: one whose window was closed but which
runs on (Zoom, KakaoTalk) shows as a gray icon after the workspaces, only
while it runs. A tray item opens its application on a click and gives its
own menu, Exit or Quit among the entries, on a right click; hardware and
system service items stay out, as the right side shows that state. A
program that hides its window without a tray item (KakaoTalk under Wine,
`hiders` in `services/Tray.qml`) is found by its process name; its menu
holds Quit (SIGTERM), and Force quit (SIGKILL) once Quit has had three
seconds. `Theme.trayIconSaturation: 0` gives the icons their colors. A right
click elsewhere on the bar opens its own menu of what the shell offers, with the
live keys (`modules/BarMenu.qml`, `services/BarOptions.qml`).

Editing the QML: Nerd Font glyphs are written as code points; quickshell's
`percentage`, `signalStrength` and `battery` run 0.0 to 1.0; a `pragma
Singleton` under `services/` must import QtQuick.

```sh
bar --restart        # pick up a QML change
bar --status         # running or not, the last log lines
bar --once           # foreground, outside the unit (stop the unit first)
systemctl --user stop app-hyprland.slice   # close what the bar opened
```

## Cameras

`Super+Alt+C`, or the laptop's camera key, turns every camera off, and again
on; a notification names each camera and how it went. The bar shows a glyph
only while cameras are off: red if the switch is off but a camera is on
anyway, amber if one stayed off after turning them on, nothing when there is
no camera at all. It reads `camera-switch status --json` on events only: the
key, udev's device events (`udevadm monitor`), the switch file, a bar start.
A reading taken while a switch is mid-action is not shown; failed reads keep
the last one and retry with backoff.

While a camera takes pictures, whatever program reads it, the bar shows a
green pill at the head of its status items and a green dot on the island
(`services/CameraUse.qml`). `scripts/camera-use.py` reads it from the USB
streaming interface's alternate setting, or for other cameras from a
capture node held open; it opens no camera and runs only while one is on.

`camera/camera-switch.py` finds cameras from what the kernel publishes
(capture nodes udev classified, USB video-class interfaces), never from a
list of models; codecs, tuners, outputs and virtual devices are left alone.
Each camera goes off by the strongest means available and is checked in
sysfs afterwards:

```
platform switch  the laptop's firmware camera switch (ideapad, asus-wmi,
                 eeepc, msi-ec), tried first for every camera
usb-interface    the USB video interfaces are deauthorized; the rest of the
                 device (microphone, presence sensor) keeps working
usb-device       the whole USB device is deauthorized
unbind           the driver of a camera that is not on USB (an ISP) is unbound
module           a driver with no unbind has its module unloaded, if unused
```

A camera nothing reaches is reported as still on, never as off. The switch
persists in `/var/lib/camera-switch/off`; while it is off,
`/etc/udev/rules.d/70-camera-switch.rules` turns off any camera that appears
(plugged in, re-enumerated, at boot before its driver binds). The root-owned
copy in `/usr/local/bin` runs through pkexec with polkit actions that let
the active local session turn the cameras off without a password and on only
with an administrator's: a camera that is on belongs to every program of the
user's (udev's uaccess), so a switch they could undo silently would guard
nothing. The password is asked by polkit's dialog, or in the terminal
that ran `camera.sh`. Each missing piece of that root step costs something
the switch says (`camera-switch` lists it under `setup`); without the root copy
the keys use `~/.local/bin`'s and ask for a password.

    camera-switch                status, no root needed; --json for programs
    camera-switch off|on|toggle  what the keys run
    journalctl -t camera-switch  every change and the means used

Not reached: a camera driven from user space through libusb, root, and at
boot a machine whose `/var` is a separate filesystem (udev reads the switch
file before it is mounted). To remove the switch, turn the cameras on and
delete the three root files.

## Checks

```sh
tests/run.sh           # shellcheck, Lua, Python, the Hyprland config, unit tests
tests/run.sh --e2e     # and the end-to-end suite (needs a running session)
tests/run.sh --vm      # and the camera switch on a real kernel
```

Nothing here touches the installed desktop. Unit tests run the bar's logic
offscreen in a copy with stand-ins (camera and weather included, on events
and timers), the installer against a temporary home, the camera switch
against a model of sysfs, and the key and override scripts against temporary
state. The e2e suite drives a copy of the bar in a nested headless Hyprland
with a virtual pointer and keyboard. `--vm` boots the running kernel under
virtme-ng with emulated USB cameras (`tests/vm/usb_camera.py`), vivid, vimc
and vim2m, and checks the switch against the real uvcvideo and udev.

## Credits

The palette combines [Spaceduck](https://github.com/pineapplegiant/spaceduck)
by pineapplegiant (MIT; background, foreground, grays, selection) and
[Tokyo Night](https://github.com/folke/tokyonight.nvim) by folke (Apache-2.0;
the accents). Only the color values were taken.

Icons are [Nerd Fonts](https://github.com/ryanoasis/nerd-fonts) glyphs,
written here as code points and drawn from the installed font: Material
Design Icons (Pictogrammers Free License, Apache-2.0), Font Awesome Free
(icons CC BY 4.0), Octicons (MIT) and, for the badge,
[Font Logos](https://github.com/Lukas-W/font-logos) (Unlicense). No font glyph
or logo artwork is copied here. Each badge mark is its owner's trademark and
stands only for that distribution, as Font Logos asks; no endorsement is
implied.

The file manager's line icons (`kde/icons/SpaceduckLines`, written by
`kde/icons/build.py`) are [Lucide](https://lucide.dev)'s (ISC; partly from
Feather, MIT), their paths unchanged and recolored for KDE; Lucide's
license is kept beside them. `install.sh` installs them only once
`kde/icons/verify.py` has checked them by hash against Lucide's official Git
repository (`kde/icons/upstream.lock`), and removes them on a mismatch.

Its file icons, while folders stay the line ones, are
[Material Icon Theme](https://github.com/material-extensions/vscode-material-icon-theme)'s
(MIT). They hold other projects' logos, so they are not in this repository:
`install.sh` fetches them from its official Git repository, checks them by hash
(`kde/icons/files.lock`) and writes the theme with `kde/icons/files.py`;
`kde/mime/code-files.xml` gives types to the files the system cannot tell apart.

Weather data comes from [Open-Meteo](https://open-meteo.com) under CC BY
4.0, through its free API for non-commercial use; the place search is its
geocoding, on [GeoNames](https://www.geonames.org) data (CC BY 4.0).

`tests/e2e/vinput/` holds two Wayland protocol files (virtual keyboard,
wlroots virtual pointer), each under its own MIT license, notices intact.

`THIRD-PARTY-NOTICES` lists the files here that are others' work and where
their license texts are.

Programs and services are named only to say what this configuration works
with; their names belong to their owners.

## License

[0BSD](LICENSE), except for the third-party files listed in
`THIRD-PARTY-NOTICES`: the recolored Lucide/Feather line icons in
`kde/icons/SpaceduckLines/` (ISC and MIT, with their license text beside
them) and the two Wayland protocol files in `tests/e2e/vinput/` (MIT,
notices intact). Color values and code points carry no terms; fonts, file
icons (Material Icon Theme), and weather data are installed or fetched
separately, never shipped here; and the programs and libraries this
configuration invokes (BSD, MIT, LGPL, and GPL) come from the distribution
unmodified, so running or importing them puts no terms on these files.
