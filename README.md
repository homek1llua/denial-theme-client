# Theme Engine for Denial

Custom unlock animations, a glass lock screen clock with depth, a lock screen editor, a dynamic island, battery styles,
fingerprint marks, a music visualizer and icon styles for [Denial](https://github.com/denialwm/denial).

    curl -fsSL https://raw.githubusercontent.com/homek1llua/denial-theme-client/main/install.sh | sh

Run it as your normal user, inside Denial. It takes a few minutes. Afterwards the apps **Theme Studio** (choose a look) and
**Theme Engine** (turn it off, on, or remove it) are in your launcher.

**Early version:** tested on one phone so far, a Galaxy A52s with Arch Linux ARM and Denial 0.7.7. Please report what happens
on yours.

Needs `denial-plugin-manager`, `patch` and Python 3. Theme Studio also needs python-gobject, libadwaita, python-cairo,
python-numpy and python-pillow. No root: it builds a changed copy of Denial's desktop in `~/.local/share/theme-engine`
with Denial's own plugin manager.

From a terminal, the command is `~/.local/share/theme-engine/package/theme-engine`:

* `theme-engine off` / `on`: the standard desktop, and back
* `theme-engine remove`: everything as before; the themes in `~/.config/denial` stay
* After an update of Denial: `theme-engine install` again. If the update does not fit yet, nothing is changed.
* If the desktop ever does not start: `denial-plugins off` in a terminal brings the standard one back.

Not included: live wallpapers and the tall clock font. The lock screen's 3D movement needs a Qualcomm sensor and `ssccli`.

This is a changed version of Denial's desktop, not made or supported by the Denial project. GPL-3.0, like Denial,
whose code in `engine.patch` is Copyright (C) 2026 Doctor Logix.
