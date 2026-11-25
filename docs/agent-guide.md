# dotfiles-desktop

A Wayland desktop on Hyprland with a status bar written in QML for
quickshell. The tracked files are one laptop's settings, kept as the preset.

- Read `README.md` first. It covers the premise, the layout, how
  `install.sh` places each file, the bar, and the checks. Its section "The
  bar" has notes for editing the QML. `theme/DESIGN.md` says where each
  colour is written today and designs a theme generator that does not exist
  yet.
- Check a change with `tests/run.sh`: shellcheck, Lua, Python, the Hyprland
  config and the unit tests. `tests/run.sh --e2e` adds the end-to-end suite
  in a nested headless Hyprland and needs a running session.
  `tests/run.sh --vm` adds the camera switch on a real kernel in a virtual
  machine. These checks never touch the installed desktop, and a missing
  tool skips its check.
- Files are copied, never linked, so nothing edited here runs until
  `./install.sh` runs again. `./install.sh --check` lists what is behind or
  in conflict and writes nothing.
- `hypr/monitor_settings.lua` is the tracked output preset. Another
  machine's deviations go in `hypr/monitor_settings.local.lua` beside it,
  which git ignores.
- The shell, terminal, prompt and REPL helpers live in dotfiles-terminal. No
  file is installed by both repositories.

## Comments

This repository documents its reasoning in comments. Every non-obvious
setting, script and QML file carries a short note saying why it is the way
it is, not what it does. New code here follows the same convention.

The reason is the reinstall this repository exists for: these files will be
read on a bare system by someone with no memory of the decisions behind them.
A `kb_variant`, a disabled scan-out path or an unreachable idle listener is
indistinguishable from a mistake without the sentence explaining it.

Keep the notes to the rationale. Do not narrate what the code plainly says.
