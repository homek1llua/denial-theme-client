#!/usr/bin/env python3
"""Theme Engine: Denial's desktop with unlock animations, glass clock, dynamic island, batteries and more.

theme-engine            a small window with the same choices
theme-engine install    build and use it; also after an update of Denial
theme-engine off | on   the standard desktop, and back
theme-engine remove     take everything away again; the themes in ~/.config/denial stay
theme-engine figure     get what finds the figure in a wallpaper by itself (about 300 MB)
theme-engine status

Nothing outside your home folder is changed and no root is needed: Denial's own plugin manager builds a changed copy of
its desktop, and keeps the running one whenever that fails."""

import fcntl, hashlib, json, os, platform, shutil, subprocess, sys, tempfile, traceback, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'files/bin'))
from theme_common import cache_dir
DATA = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
HOME = DATA / "theme-engine"
STATE = HOME / "state.json"
ENTRIES = {
    "org.themeengine.Installer.desktop": (
        "Theme Engine",
        "Turn the theme engine on, off or remove it",
        "window",
    ),
    "org.themeengine.Studio.desktop": (
        "Theme Studio",
        "Icons, colours, fingerprint, battery and animations",
        "studio",
    ),
}
LOG = (
    Path(cache_dir())
    / "theme-engine.log"
)
# the model that finds figures, from the rembg project
MODEL = (
    "https://github.com/danielgatis/rembg/releases/download/v0.0.0/isnet-anime.onnx",
    "f15622d853e8260172812b657053460e20806f04b9e05147d49af7bed31a6e99",
)
FIGURE = HOME / "figure"
# what the two apps need, in a process of its own: a broken library can take Python down with it
PROBE = '''import sys, os
sys.path += os.environ.get("THEME_LIB_PATHS", "/opt/theme-studio/lib:/opt/wallpaper-depth/lib").split(":")
import gi, cairo, numpy, PIL
gi.require_version("Gtk", "4.0"); gi.require_version("Adw", "1")
from gi.repository import Adw, Gtk, PangoCairo, GdkPixbuf
gi.require_foreign("cairo")
assert Adw.MINOR_VERSION >= 5, "libadwaita 1.5 or newer is needed"'''
PACKAGES = {
    "arch": "sudo pacman -S --needed python-gobject gtk4 libadwaita python-cairo python-numpy python-pillow adwaita-icon-theme librsvg",
    "debian": "sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-4.0 gir1.2-adw-1 python3-numpy python3-pil adwaita-icon-theme librsvg2-common",
    "fedora": "sudo dnf install python3-gobject gtk4 libadwaita python3-cairo python3-numpy python3-pillow adwaita-icon-theme librsvg2",
    "alpine": "sudo apk add py3-gobject3 py3-cairo gtk4.0 libadwaita py3-numpy py3-pillow adwaita-icon-theme librsvg",
}
LIVE = {
    "arch": "sudo pacman -S --needed gcc pkgconf wayland wayland-protocols libglvnd ffmpeg python-opencv",
    "debian": "sudo apt install gcc pkg-config libwayland-dev wayland-protocols libegl-dev libgles-dev libavformat-dev libavcodec-dev ffmpeg python3-opencv procps",
    "fedora": "sudo dnf install gcc pkgconf wayland-devel wayland-protocols-devel libglvnd-devel libavformat-free-devel libavcodec-free-devel ffmpeg-free python3-opencv procps-ng",
    "alpine": "sudo apk add build-base pkgconf wayland-dev wayland-protocols mesa-dev ffmpeg-dev ffmpeg py3-opencv procps",
}
AUTOSTART = (
    Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    / "autostart/org.themeengine.LiveWallpaper.desktop"
)
# in the order in which one may need the other
STOCK = [
    "denial_clock",
    "denial_launcher",
    "denial_top_bar",
    "denial_pets",
    "denial_desktop",
]
OURS = [*STOCK, "denial_lock_studio"]


class Stop(Exception):
    pass


def plugins(*args, check=True):
    try:
        done = subprocess.run(
            ["denial-plugins", *args],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            stdin=subprocess.DEVNULL,
        )
    except FileNotFoundError:
        raise Stop(
            'Denial\'s plugin manager is missing. Install the package "denial-plugin-manager" first.'
        ) from None
    if check and done.returncode:
        raise Stop(
            f"denial-plugins {' '.join(args)} failed:\n"
            + "\n".join((done.stderr or done.stdout).strip().splitlines()[-15:])
        )
    return done.stdout


def selected():
    return {
        p["name"]: p["source"]
        for p in json.loads(plugins("list", "--json"))["plugins"]
        if p["selected"]
    }


def add(source):
    where = (
        []
        if source["kind"] == "local"
        else [
            "--path",
            source.get("path") or ".",
            *(["--ref", source["ref"]] if source.get("ref") else []),
        ]
    )
    plugins(*where, "add", source["location"])


def state():
    try:
        return json.loads(STATE.read_text())
    except FileNotFoundError:
        return {}


def mine(sources):
    return str(HOME) in sources.get("denial_desktop", {}).get("location", "")


def version():
    kit = Path("/usr/lib/denial/plugin-build-kit/kit.json")
    return str(kit.stat().st_mtime_ns) if kit.exists() else ""


def patched(runtime, into):
    """A copy of Denial's sources with our changes, or nothing at all."""
    shutil.rmtree(into, ignore_errors=True)
    shutil.copytree(runtime, into, symlinks=True)
    for path in [into, *into.rglob("*")]:
        if not path.is_symlink():
            path.chmod(path.stat().st_mode | 0o200)
    done = None
    for part in sorted((HERE / "patches").glob("*.patch")):
        done = subprocess.run(
            ["patch", "--batch", "--forward", "--fuzz=2", "-p1", "-i", part],
            cwd=into,
            capture_output=True,
            text=True,
        )
        if done.returncode:
            break
    if done and done.returncode:
        shutil.rmtree(into)
        wrong = [
            l for l in done.stdout.splitlines() if "FAILED" in l or "can't find" in l
        ]
        raise Stop(
            "This Theme Engine does not fit your version of Denial yet. Nothing was changed.\n"
            + "\n".join(wrong[:8])
        )
    island = into / "plugins/denial_desktop/lib/src/widgets/island.dart"
    island.write_text(
        island.read_text().replace(
            "/usr/local/share/denial-island", str(HOME / "package/files/sounds")
        )
    )


def choose(sources):
    """Selects exactly these for the names in OURS."""
    for name in reversed(OURS):
        plugins("remove", name, check=False)
    for name in OURS:
        if name in sources:
            add(sources[name])


def install(say=print):
    before = selected()
    if "denial_desktop" not in before:
        raise Stop(
            'Another desktop than Denial\'s own is selected. Turn "Desktop" on in Settings, Plugins first.'
        )
    runtime = Path(json.loads(plugins("prepare"))["runtime"])
    if not (runtime / "plugins/denial_desktop").is_dir():
        raise Stop(f"Denial's desktop is not among the sources in {runtime}.")
    say("Copying Denial's desktop and adding the theme engine")
    HOME.mkdir(parents=True, exist_ok=True)
    package, shell, old, new = (
        HOME / "package",
        HOME / "shell",
        HOME / "shell.old",
        HOME / "shell.new",
    )
    patched(runtime, new)
    if package != HERE:
        shutil.rmtree(package, ignore_errors=True)
        shutil.copytree(HERE, package)
    if not state():
        STATE.write_text(
            json.dumps(
                {
                    "off": [n for n in STOCK if n not in before],
                    "others": {n: s for n, s in before.items() if n not in OURS},
                }
            )
        )
    shutil.rmtree(old, ignore_errors=True)
    if shell.exists():
        shell.rename(old)
    new.rename(shell)
    say("Building. This takes a few minutes; you can go on using your desktop")
    try:
        choose(
            {
                n: {"kind": "local", "location": str(shell / "plugins" / n)}
                for n in OURS
                if n in before or n == "denial_lock_studio"
            }
        )
        plugins("apply")
    except Stop:
        say("That did not work. Putting the selection back")
        shutil.rmtree(shell)
        if old.exists():
            old.rename(shell)
        choose(before)
        if not mine(before):
            STATE.unlink()
        raise
    shutil.rmtree(old, ignore_errors=True)
    STATE.write_text(json.dumps(state() | {"version": version()}))
    entries()
    say("Done. Open Theme Studio to choose a look")
    for why in (missing(), live()):
        if why:
            say("\n" + why)


def here(commands):
    try:
        system = platform.freedesktop_os_release()
    except OSError:
        return None
    how = next(
        (
            commands[n]
            for n in [system.get("ID", ""), *system.get("ID_LIKE", "").split()]
            if n in commands
        ),
        None,
    )
    if how and how.startswith("sudo pacman") and shutil.which("pacman"):
        # only what is lacking: naming ffmpeg where ffmpeg-denial provides it would replace that one
        *start, first = how.partition("--needed ")
        lacking = subprocess.run(
            ["pacman", "-T", *first.split()], capture_output=True, text=True
        ).stdout.split()
        how = "".join(start) + " ".join(lacking) if lacking else how
    return how


def figure(say=print):
    """The model and its libraries, in our own folder. Denial's phone system brings a finder of its own."""
    if finder := shutil.which("wallpaper-depth"):
        return say(f"Not needed: this system finds figures itself, with {finder}")
    if not state():
        raise Stop("The Theme Engine is not installed.")
    FIGURE.mkdir(parents=True, exist_ok=True)
    say("Getting the libraries (about 120 MB)")
    done = subprocess.run(
        [
            sys.executable,
            "-m",
            "pip",
            "install",
            "--quiet",
            "--disable-pip-version-check",
            "--no-input",
            "--only-binary=:all:",
            "--upgrade",
            "--target",
            FIGURE / "lib",
            "onnxruntime",
            "opencv-python-headless",
            "numpy",
            "pillow",
        ],
        capture_output=True,
        text=True,
    )
    if done.returncode:
        if "No module named pip" in done.stderr:
            raise Stop(
                "Please install pip first: the package is called python-pip on Arch and Fedora, python3-pip on Debian and Ubuntu."
            )
        raise Stop(
            "The libraries could not be installed:\n"
            + "\n".join(done.stderr.strip().splitlines()[-4:])
        )
    say("Getting the model (176 MB)")
    url, wanted = MODEL
    part, model, digest = (
        FIGURE / "model.part",
        FIGURE / "isnet-anime.onnx",
        hashlib.sha256(),
    )
    try:
        with urllib.request.urlopen(url, timeout=60) as source, part.open("wb") as to:
            while piece := source.read(1 << 20):
                to.write(piece)
                digest.update(piece)
    except OSError as error:
        part.unlink(missing_ok=True)
        raise Stop(f"The model could not be downloaded: {error}") from None
    if digest.hexdigest() != wanted:
        part.unlink()
        raise Stop("The model arrived damaged. Please try again.")
    part.rename(model)
    say("Done. Figures are now found by themselves")


def live():
    """Compiles the player of the live wallpapers; what that still needs, as a text for the user, or nothing."""
    if shutil.which("theme_live_wallpaper.py"):
        return ""  # this device has it already
    tools = HOME / "package/files"
    done = subprocess.run(
        ["sh", tools / "live/build.sh", tools / "bin/theme_live_player"],
        capture_output=True,
        text=True,
    )
    lacks = [n for n in ("ffmpeg", "ffprobe", "pgrep") if not shutil.which(n)]
    if done.returncode or lacks:
        how = (
            here(LIVE)
            or "a C compiler, pkg-config, ffmpeg, procps, OpenCV for Python, and the development files of Wayland, wayland-protocols, EGL, OpenGL ES and ffmpeg"
        )
        reason = (
            f"{lacks[0]} not found"
            if lacks
            else next(reversed(done.stderr.strip().splitlines()), "unknown")
        )
        return f"Everything else works, but live wallpapers need more packages. If you want them, install these and then run this installer again:\n\n{how}\n\n({reason})"
    AUTOSTART.parent.mkdir(parents=True, exist_ok=True)
    AUTOSTART.write_text(
        f'[Desktop Entry]\nType=Application\nName=Live wallpaper\nNoDisplay=true\nOnlyShowIn=Denial;\nExec=python3 "{tools}/bin/theme_live_wallpaper.py" run\n'
    )
    return ""


def missing():
    """What the apps still need, as a text for the user, or nothing."""
    done = subprocess.run([sys.executable, "-c", PROBE], capture_output=True, text=True)
    if not done.returncode:
        return ""
    how = (
        here(PACKAGES)
        or "Python with GObject (GTK 4, libadwaita 1.5), cairo, numpy and Pillow"
    )
    reason = next(reversed(done.stderr.strip().splitlines()), "unknown")
    return f"Theme Studio and Theme Engine cannot open yet, some packages are missing. Please install:\n\n{how}\n\n({reason})"


def launch(name):
    """Opens an app from the launcher, where nobody sees an error, so every failure gets a message."""
    why = missing()
    if not why:
        app = (
            [HERE / "files/bin/theme_studio.py"]
            if name == "studio"
            else [HERE / "theme-engine"]
        )
        path = (
            os.environ.get("PATH", "/usr/local/bin:/usr/bin") + f":{HERE}/files/bin"
        )  # last: Denial's phones bring a better wallpaper-depth
        LOG.parent.mkdir(parents=True, exist_ok=True)
        with LOG.open("w") as log:
            code = subprocess.run(
                [sys.executable, *app],
                env=os.environ | {"PATH": path},
                stdout=log,
                stderr=log,
            ).returncode
        said = LOG.read_text(errors="replace").strip()
        if code in (0, -9, -15):  # closed, or ended by somebody
            return
        why = (
            f"The app stopped with an error ({code}). Details are in {LOG}:\n\n"
            + "\n".join(said.splitlines()[-6:])
        )
    print(why, file=sys.stderr)
    if shutil.which("zenity"):
        subprocess.run(
            [
                "zenity",
                "--error",
                "--no-markup",
                "--title=Theme Engine",
                "--width=340",
                f"--text={why}",
            ]
        )
    elif shutil.which("notify-send"):
        subprocess.run(["notify-send", "Theme Engine", why])
    raise SystemExit(1)


def entries():
    folder = DATA / "applications"
    folder.mkdir(parents=True, exist_ok=True)
    for file, (name, comment, run) in ENTRIES.items():
        if "Studio" in name and shutil.which("theme_studio.py"):
            continue  # this device has it already
        (folder / file).write_text(
            f"[Desktop Entry]\nType=Application\nName={name}\nComment={comment}\nCategories=Settings;\nIcon={HOME}/package/files/icon.png\n"
            f'Exec="{HOME}/package/theme-engine" launch {run}\n'
        )


def off(say=print):
    say("Changing to the standard desktop")
    plugins("off")


def on(say=print):
    if not state():
        raise Stop("The Theme Engine is not installed.")
    say("Changing to the Theme Engine")
    plugins("apply")


def remove(say=print):
    was, now = state(), selected()
    if not was:
        raise Stop("The Theme Engine is not installed.")
    say("Building Denial's own desktop again. This takes a few minutes")
    try:
        plugins("remove", "denial_lock_studio", check=False)
        plugins("defaults")
        for name in was["off"]:
            plugins("remove", name)
        # what was added since stays too
        for source in {
            n: s for n, s in (was["others"] | now).items() if n not in OURS and n in now
        }.values():
            add(source)
        plugins("apply")
    except Stop:
        choose({n: s for n, s in now.items() if n in OURS})
        raise
    for file in ENTRIES:
        (DATA / "applications" / file).unlink(missing_ok=True)
    if AUTOSTART.exists():
        subprocess.run(
            [sys.executable, HOME / "package/files/bin/theme_live_wallpaper.py", "off"],
            capture_output=True,
        )
        subprocess.run(
            ["pkill", "-f", f"{HOME}/package/files/bin/theme_live_wallpaper.py run$"]
        )
        AUTOSTART.unlink()
    shutil.rmtree(HOME)
    say("Removed. Your themes are still in ~/.config/denial, in case you come back")


def standard():
    return "standard desktop is running" in plugins("status")


def outdated():
    return state().get("version") != version()


def status(say=print):
    was = state()
    if not was:
        return say("Not installed")
    say("Turned off: the standard desktop is running" if standard() else "Turned on")
    if outdated():
        say("Denial was updated since then. Please install again")


def window():
    import threading
    import gi

    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
    from gi.repository import Adw, Gdk, GLib, Gtk

    def start(app):
        win = Adw.ApplicationWindow(
            application=app, title="Theme Engine", default_width=400, default_height=520
        )
        page = Adw.StatusPage(
            paintable=Gdk.Texture.new_from_filename(str(HERE / "files/icon.png")),
            title="Theme Engine",
        )
        page.add_css_class("compact")
        box = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL, spacing=10, halign=Gtk.Align.CENTER
        )
        spin = Gtk.Spinner(width_request=32, height_request=32)
        view = Adw.ToolbarView(content=page)
        view.add_top_bar(Adw.HeaderBar())
        buttons = {}

        def refresh(text=None):
            lines, shown = [], {"install"}
            try:
                status(lines.append)
                if state():
                    shown = {"remove", "on" if standard() else "off"} | (
                        {"install"} if outdated() else set()
                    )
            except Stop as error:
                lines.append(str(error))
            page.set_description(GLib.markup_escape_text(text or "\n".join(lines)))
            for key, button in buttons.items():
                button.set_visible(key in shown)
                button.set_sensitive(True)
            buttons["install"].set_label("Install again" if state() else "Install")
            spin.stop()
            spin.set_visible(False)

        def run(job):
            for button in buttons.values():
                button.set_sensitive(False)
            spin.start()
            spin.set_visible(True)

            def work():
                said = None
                try:
                    with only_one():
                        job(
                            lambda text: GLib.idle_add(
                                page.set_description, GLib.markup_escape_text(text)
                            )
                        )
                except (Stop, OSError) as error:
                    said = str(error)
                GLib.idle_add(refresh, said)

            threading.Thread(
                target=work
            ).start()  # no daemon: closing the window lets it finish

        for key, label, job, style in (
            ("install", "Install", install, "suggested-action"),
            ("on", "Turn on", on, "suggested-action"),
            ("off", "Turn off", off, None),
            ("remove", "Remove", remove, "destructive-action"),
        ):
            button = buttons[key] = Gtk.Button(
                label=label, width_request=220, height_request=46
            )
            button.add_css_class("pill")
            if style:
                button.add_css_class(style)
            button.connect("clicked", lambda _, job=job: run(job))
            box.append(button)
        box.append(spin)
        page.set_child(box)
        win.set_content(view)
        refresh()
        win.present()

    app = Adw.Application(application_id="org.themeengine.Installer")

    def activate(app):
        try:
            start(app)
        except Exception:  # GTK would go on without a window
            traceback.print_exc()
            os._exit(1)

    app.connect("activate", activate)
    sys.exit(app.run([]))


def only_one():
    lock = open(
        Path(os.environ.get("XDG_RUNTIME_DIR") or tempfile.gettempdir())
        / "theme-engine.lock",
        "w",
    )
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        raise Stop("The Theme Engine is already busy.") from None
    return lock


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else "window"
    if sys.argv[1:] in (["launch", "window"], ["launch", "studio"]):
        launch(sys.argv[2])
        sys.exit()
    if len(sys.argv) > 2 or command not in (
        "window",
        "install",
        "off",
        "on",
        "remove",
        "figure",
        "status",
    ):
        sys.exit(__doc__)
    try:
        if command in ("window", "status"):
            globals()[command]()
        else:
            with only_one():
                globals()[command]()
    except Stop as error:
        sys.exit(str(error))
