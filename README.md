# Theme Engine for Denial

Custom unlock animations, a glass lock screen clock with depth, a lock screen editor, a dynamic island, battery styles,
fingerprint marks, a music visualizer and icon styles for [Denial](https://github.com/denialwm/denial).

    curl -fsSL https://homek1llua.github.io/theme | sh

Run it as your normal user, inside Denial. It takes a few minutes. Afterwards the apps **Theme Studio** (choose a look) and
**Theme Engine** (turn it off, on, or remove it) are in your launcher.

**Early version:** tested on a Galaxy A52s (Arch Linux ARM, Denial 0.7.7); the desktop part also runs on a Pixel 7 Pro. Please report what happens
on yours.

Needs `denial-plugin-manager`, `patch` and Python 3; the install needs no root. The two apps also need some GTK packages:

| System | Command |
|---|---|
| Arch (on Denial's phones use the command the installer shows) | `sudo pacman -S --needed python-gobject gtk4 libadwaita python-cairo python-numpy python-pillow adwaita-icon-theme librsvg` |
| Debian, Ubuntu | `sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-4.0 gir1.2-adw-1 python3-numpy python3-pil adwaita-icon-theme librsvg2-common` |
| Fedora | `sudo dnf install python3-gobject gtk4 libadwaita python3-cairo python3-numpy python3-pillow adwaita-icon-theme librsvg2` |
| Alpine | `sudo apk add py3-gobject3 py3-cairo gtk4.0 libadwaita py3-numpy py3-pillow adwaita-icon-theme librsvg` |

**An app does not open?** Install the packages above, then run the install command again. If it still fails, the message on
the screen and `~/.cache/theme-engine.log` say why; please send that.

It builds a changed copy of Denial's desktop in `~/.local/share/theme-engine` with Denial's own plugin manager.

From a terminal, the command is `~/.local/share/theme-engine/package/theme-engine`:

* `theme-engine off` / `on`: the standard desktop, and back
* `theme-engine remove`: everything as before; the themes in `~/.config/denial` stay
* After an update of Denial: `theme-engine install` again. If the update does not fit yet, nothing is changed.
* If the desktop ever does not start: `denial-plugins off` in a terminal brings the standard one back.

**Live wallpapers** (Theme Studio → Wallpaper and depth) need a few more packages, because their player is compiled on your
device. The installer names them at the end; install them and run it again. They start with the session through autostart,
which Denial only does with systemd; without it, choose the wallpaper again after a restart.

**The figure in front of the clock:** Denial's phone system finds it by itself. Elsewhere you can paint it in Theme Studio, or
get the finder there (Wallpaper and depth → Find figures automatically; or `theme-engine figure`). That is a one-time
download of about 300 MB from PyPI and the [rembg](https://github.com/danielgatis/rembg) project.

Not included: the tall clock font. The lock screen's 3D movement needs a Qualcomm sensor and `ssccli`.

This is a changed version of Denial's desktop, not made or supported by the Denial project. GPL-3.0, like Denial,
whose code in `engine.patch` is Copyright (C) 2026 Doctor Logix.
