#!/usr/bin/env python3
"""Icon packs, shapes and colours for every app, Linux and Android alike.
Draws each app's icon again and puts it where all of them look first (~/.local/share/icons/hicolor); nothing installed is changed.
usage: theme_icons.py apply | off | watch | packs | get PACK | shapes DIR | --check      settings: ~/.config/denial/icons.json"""

import configparser, glob, io, json, math, os, re, subprocess, sys, time, urllib.request, zipfile
from theme_common import load, save

sys.path[:0] = os.environ.get(
    "THEME_LIB_PATHS", "/opt/wallpaper-depth/lib:/opt/theme-studio/lib"
).split(":")
import numpy as np
from PIL import Image, ImageFilter

HOME = os.path.expanduser("~")
CONFIG = os.path.join(os.environ.get("XDG_CONFIG_HOME") or HOME + "/.config", "denial")
DATA = os.environ.get("XDG_DATA_HOME") or HOME + "/.local/share"
ICONS, PACKS, APPS = (
    DATA + "/icons/hicolor",
    DATA + "/icon-packs",
    DATA + "/applications",
)
SLOTS = (
    "512x512",
    "256x256",
)  # taken in turn: a new path is how the shell notices a new picture
ANDROID = os.environ.get(
    "DROIDLOOM_APK_GLOB", "/var/lib/droidloom/users/1000/data/data/app/*/*/base.apk"
)
N = 256
DEFAULT = dict(
    on=False,
    pack="",
    shape="none",
    shapeFile="",
    color="original",
    fg="#ffffff",
    bg="#20202a",
    scale=1.0,
)
FREE = {
    "papirus": ("Papirus", "pacman"),
    "website.leifs.delta.foss": ("Delta", "fdroid"),
    "com.donnnno.arcticons": ("Arcticons", "fdroid"),
    "app.lawnchair.lawnicons": ("Lawnicons", "LawnchairLauncher/lawnicons"),
}
# what an app is called in packs, where its own names do not say it
ALIAS = {
    "com.android.settings": "settings preferences-system",
    "org.denialwm.settings": "settings preferences-system",
    "org.gnome.settings": "settings preferences-system",
    "mobi.phosh.mobilesettings": "settings preferences-system",
    "com.android.documentsui": "files file_manager system-file-manager",
    "org.gnome.nautilus": "files file_manager system-file-manager",
    "org.kde.dolphin": "dolphin files file_manager system-file-manager",
    "com.zhiliaoapp.musically": "tiktok tik_tok",
    "org.gnome.console": "terminal termux utilities-terminal",
    "org.kde.angelfish": "browser internet web-browser",
    "org.kde.koko": "gallery photos",
    "com.aurora.store": "aurora_store aurora play_store",
    "org.kde.discover": "store play_store plasmadiscover",
    "cat.narezany.store": "store play_store",
    "org.kde.kate": "kate text_editor accessories-text-editor",
    "org.kde.kwrite": "kwrite notes accessories-text-editor",
    "org.themeengine.studio": "themes theme_store preferences-desktop-theme",
    "org.gnome.evince": "pdf document_viewer",
    "com.spotify.music": "spotify spotify-client",
}




def rgb(text, fallback=(255, 255, 255)):
    m = re.fullmatch(r"#([0-9a-fA-F]{6})", str(text))
    return tuple(bytes.fromhex(m[1])) if m else fallback


def accent():
    """The system's accent, from the wallpaper or picked, as the desktop portal tells every app."""
    try:
        o = subprocess.run(
            [
                "gdbus",
                "call",
                "--session",
                "-d",
                "org.freedesktop.portal.Desktop",
                "-o",
                "/org/freedesktop/portal/desktop",
                "-m",
                "org.freedesktop.portal.Settings.ReadOne",
                "org.freedesktop.appearance",
                "accent-color",
            ],
            capture_output=True,
            text=True,
            timeout=10,
        ).stdout
        c = [float(v) for v in re.findall(r"\d+\.\d+|\d+", o)][:3]
        if len(c) == 3 and max(c) <= 1:
            return tuple(round(v * 255) for v in c)
    except (OSError, subprocess.SubprocessError):
        pass
    return 208, 188, 255


# --- the apps and their own icons
def apps():
    seen = {}
    for d in (
        APPS,
        HOME + "/.local/share/flatpak/exports/share/applications",
        "/usr/local/share/applications",
        "/usr/share/applications",
    ):
        for f in sorted(glob.glob(d + "/*.desktop")):
            key = os.path.basename(f)
            if key in seen:
                continue
            c = configparser.RawConfigParser(strict=False, interpolation=None)
            c.optionxform = str
            try:
                c.read(f, encoding="utf-8")
                e = c["Desktop Entry"]
            except (configparser.Error, KeyError, UnicodeDecodeError):
                continue
            seen[key] = None
            if (
                e.get("NoDisplay") == "true"
                or e.get("Hidden") == "true"
                or not e.get("Icon")
            ):
                continue
            comp = e.get("X-Droidloom-Component", "")
            seen[key] = dict(
                id=comp.split("/")[0] or key[:-8],
                component=comp,
                name=e.get("Name", ""),
                icon=e["Icon"],
            )
    return [a for a in seen.values() if a]


def own_icon(name):
    if name.startswith("/"):
        return name if os.path.isfile(name) else None
    name = re.sub(r"\.(png|svg|webp)$", "", name)
    sizes = [
        "scalable",
        "512x512",
        "256x256",
        "192x192",
        "128x128",
        "96x96",
        "64x64",
        "48x48",
    ]
    for base in (
        ICONS,
        "/usr/share/icons/hicolor",
        "/usr/share/icons/breeze",
        "/usr/share/icons/Adwaita",
    ):
        for s in sizes:
            if base == ICONS and s in SLOTS:
                continue  # what this script made
            for d in (
                f"{base}/{s}/{k}" if k[-1] != "/" else base + "/" + k + s.split("x")[0]
                for k in ("apps", "devices", "apps/", "devices/")
            ):
                for x in ("svg", "png"):
                    if os.path.isfile(f"{d}/{name}.{x}"):
                        return f"{d}/{name}.{x}"
    for x in ("png", "svg"):
        if os.path.isfile(f"/usr/share/pixmaps/{name}.{x}"):
            return f"/usr/share/pixmaps/{name}.{x}"


def picture(data):
    """Any icon file or its bytes as a square RGBA picture, N across."""
    if isinstance(data, str):
        data = open(data, "rb").read()
    if data[:4] != b"\x89PNG" and (b"<svg" in data[:4096] or data[:5] == b"<?xml"):
        r = subprocess.run(
            ["rsvg-convert", "-w", str(N), "-h", str(N), "-a"],
            input=data,
            capture_output=True,
            timeout=20,
        )
        if r.returncode:
            raise ValueError(r.stderr.decode(errors="replace")[:200])
        data = r.stdout
    i = Image.open(io.BytesIO(data)).convert("RGBA")
    k = N / max(i.size)
    i = i.resize(
        (max(1, round(i.width * k)), max(1, round(i.height * k))), Image.LANCZOS
    )
    o = Image.new("RGBA", (N, N))
    o.paste(i, ((N - i.width) // 2, (N - i.height) // 2))
    return o


# --- packs
class LinuxPack:
    def __init__(self, path):
        self.files = {}
        for f in glob.glob(path + "/*/apps/*.*") + glob.glob(path + "/apps/*/*.*"):
            m = re.search(r"/(\d+)(?:x\d+)?(?:/|$)", f[len(path) :])
            size = int(m[1]) if m else 999
            n, x = os.path.splitext(os.path.basename(f))
            n = n.lower()
            if (
                x in (".svg", ".png")
                and size >= self.files.get(n, ("", 0))[1]
                and os.path.exists(f)
            ):
                self.files[n] = f, size

    def find(self, app):
        for n in names(app):
            if n in self.files:
                return picture(self.files[n][0])

    def finish(self, own):
        return None


class Table:
    """An app's resources.arsc: {id: (type, name)} and {id: [file, colour or other value of each variant]}."""

    def __init__(self, d):
        import struct

        u16, u32 = (
            (lambda o: struct.unpack_from("<H", d, o)[0]),
            (lambda o: struct.unpack_from("<I", d, o)[0]),
        )

        def strings(o):
            n, flags, start = u32(o + 8), u32(o + 16), o + u32(o + 20)

            def one(i):
                p = start + u32(o + 28 + 4 * i)
                if flags & 256:
                    p += 2 if d[p] & 128 else 1
                    k = d[p]
                    p += 1
                    if k & 128:
                        k = (k & 127) << 8 | d[p]
                        p += 1
                    return d[p : p + k].decode("utf-8", "replace")
                k = u16(p)
                p += 2
                if k & 0x8000:
                    k = (k & 0x7FFF) << 16 | u16(p)
                    p += 2
                return d[p : p + 2 * k].decode("utf-16le", "replace")

            return one, n

        self.names, self.values = {}, {}
        at = u16(2)
        pool = None
        while at < len(d):
            kind, size = u16(at), u32(at + 4)
            if kind == 1:
                pool = strings(at)[0]
            elif kind == 0x200:
                pid, types, keys = (
                    u32(at + 8),
                    strings(at + u32(at + 268))[0],
                    strings(at + u32(at + 276))[0],
                )
                p = at + u16(at + 2)
                while p < at + size:
                    if u16(p) == 0x201:
                        tid, flags, count, base = (
                            d[p + 8],
                            d[p + 9],
                            u32(p + 12),
                            p + u32(p + 16),
                        )
                        o = p + u16(p + 2)
                        t = types(tid - 1)
                        for i in range(count):
                            if flags & 1:
                                e, off = (
                                    u16(o + 4 * i),
                                    u16(o + 4 * i + 2) * 4,
                                )  # sparse
                            elif flags & 2:
                                e, off = i, u16(o + 2 * i) * 4
                                off = None if off == 0xFFFF * 4 else off
                            else:
                                e, off = i, u32(o + 4 * i)
                                off = None if off == 0xFFFFFFFF else off
                            if off is None:
                                continue
                            q = base + off
                            f = u16(q + 2)
                            if f & 8:
                                key, vt, v = u16(q), f >> 8, u32(q + 4)  # compact
                            elif f & 1:
                                continue  # a style or array
                            else:
                                key, vt, v = (
                                    u32(q + 4),
                                    d[q + u16(q) + 3],
                                    u32(q + u16(q) + 4),
                                )
                            rid = pid << 24 | tid << 16 | e
                            self.names[rid] = t, keys(key)
                            self.values.setdefault(rid, []).append(
                                pool(v)
                                if vt == 3
                                else "@%08x" % v
                                if vt == 1
                                else "#%08x" % v
                            )
                    p += u32(p + 4)
            at += size
        self.ids = {v: k for k, v in self.names.items()}


class AndroidPack:
    """An Android icon pack: appfilter.xml says which drawable belongs to which app."""

    def __init__(self, path):
        from pyaxmlparser.axmlprinter import AXMLPrinter
        import lxml.etree as E

        self.zip = zipfile.ZipFile(path)
        self.axml = AXMLPrinter
        self.table = Table(self.zip.read("resources.arsc"))
        self.map, self.packages, self.back, self.scale = {}, {}, [], 1.0
        self.paths = {
            os.path.basename(n).split(".")[0]: n
            for n in self.zip.namelist()
            if n.startswith("res/") and n.endswith((".png", ".webp", ".xml"))
        }
        if "assets/appfilter.xml" in self.zip.NameToInfo:
            text = self.zip.read("assets/appfilter.xml")
        else:
            text = self.axml(
                self.zip.read(
                    self.entry("xml", "appfilter")
                    or self.entry("xml", "grayscale_icon_map")
                )
            ).get_xml()
        self.plain = (
            b"component" not in text
        )  # Lawnicons: bare lines, listed by package
        for e in E.fromstring(
            text,
            E.XMLParser(
                recover=True, resolve_entities=False, no_network=True, huge_tree=True
            ),
        ).iter():
            d = e.get("drawable")
            if e.tag == "item" and e.get("component") and d:
                m = re.search(r"\{?([^{}/]+)/([^{}/]+)\}?", e.get("component"))
                if m:
                    self.map.setdefault(f"{m[1]}/{m[2]}".lower(), d)
                    self.packages.setdefault(m[1].lower(), d)
            elif e.tag == "icon" and e.get("package") and d:
                self.packages.setdefault(e.get("package").lower(), self.resolve(d) or d)
            elif e.tag == "iconback":
                self.back = [v for k, v in e.items() if k.startswith("img")]
            elif e.tag == "scale":
                try:
                    self.scale = min(1, max(0.3, float(e.get("factor"))))
                except (TypeError, ValueError):
                    pass
        self.drawables = {
            d.lower(): d for d in (*self.map.values(), *self.packages.values())
        }

    def entry(self, kind, name):
        """The file behind a resource, whatever the build renamed it to."""
        good = [
            v
            for v in self.table.values.get(self.table.ids.get((kind, name)), [])
            if v in self.zip.NameToInfo
        ]
        return (
            max(
                good,
                key=lambda v: (not v.endswith(".xml"), self.zip.getinfo(v).file_size),
            )
            if good
            else self.paths.get(name)
        )

    def draw(self, name, deep=0):
        f = self.entry("drawable", name) or self.entry("mipmap", name)
        if not f:
            return None
        data = self.zip.read(f)
        if not f.endswith(".xml"):
            return picture(data)
        import lxml.etree as E

        root = E.fromstring(self.axml(data).get_xml())
        ns = "{http://schemas.android.com/apk/res/android}"
        if root.tag == "vector":
            return picture(vector_svg(root, ns, self.color).encode())
        if root.tag == "adaptive-icon" and deep < 3:
            o = Image.new("RGBA", (N, N))
            for part in ("background", "foreground"):
                e = root.find(part)
                i = self.layer(e, ns, deep) if e is not None else None
                if i is None:
                    continue
                if (
                    part == "foreground"
                ):  # black on a dark plate: light and dark variants of a pack got mixed
                    v, on = (
                        np.asarray(o.convert("L"), np.float32),
                        np.asarray(i, np.float32),
                    )
                    m = on[..., 3] > 128
                    if m.any() and v[m].mean() < 60 and on[m][:, :3].max() < 60:
                        w = Image.new("RGBA", (N, N), "white")
                        w.putalpha(i.getchannel("A"))
                        i = w
                o.alpha_composite(i)
            c = N / 6
            return o.crop((round(c), round(c), round(N - c), round(N - c))).resize(
                (N, N), Image.LANCZOS
            )  # the outer sixth is for parallax
        return None

    def layer(self, e, ns, deep):
        """What an element of an icon shows: a picture, a colour, or the layers inside it."""
        ref = e.get(ns + "drawable")
        if ref:
            n = (
                self.resolve(ref)
                if self.table.names.get(
                    int(ref[1:], 16) if ref[0] == "@" else 0, ("",)
                )[0]
                != "color"
                else None
            )
            i = self.draw(n, deep + 1) if n else None
            if i is None:
                c = self.color(ref)
                i = Image.new("RGBA", (N, N), c) if c else None
        elif e.tag == "vector":
            i = picture(vector_svg(e, ns, self.color).encode())
        else:
            i = Image.new("RGBA", (N, N))
            for c in e:
                q = self.layer(c, ns, deep)
                if q is not None:
                    i.alpha_composite(q)
        m = re.match(r"([\d.]+)%", e.get(ns + "inset") or "")
        if i is not None and m and float(m[1]) < 49:
            k = round(N * (1 - float(m[1]) / 50))
            o = Image.new("RGBA", (N, N))
            o.paste(i.resize((k, k), Image.LANCZOS), ((N - k) // 2, (N - k) // 2))
            i = o
        return i

    def resolve(self, ref):
        try:
            return (
                self.table.names[int(ref[1:], 16)][1] if ref.startswith("@") else None
            )
        except (KeyError, ValueError):
            return None

    def color(self, v):
        for _ in range(8):
            if not v or not v.startswith("@"):
                break
            try:
                vs = self.table.values[int(v[1:], 16)]
                v = next(
                    (x for x in vs if x[0] == "#"), vs[0]
                )  # a fixed colour before one only Android knows
            except (KeyError, ValueError):
                return 255, 255, 255, 255  # the system's own colour
        m = re.fullmatch(r"#([0-9a-fA-F]{8}|[0-9a-fA-F]{6})", v or "")
        if not m:
            return None
        h = m[1]
        return (*bytes.fromhex(h[-6:]), int(h[:2], 16) if len(h) == 8 else 255)

    def find(self, app):
        c = app["component"].lower()
        d = self.map.get(c) or self.packages.get(c.split("/")[0]) if c else None
        for n in [d] if d else []:
            i = self.draw(n)
            if i:
                return i
        for n in names(app):
            n = self.drawables.get(re.sub(r"[^a-z0-9]+", "_", n))
            i = self.draw(n) if n else None
            if i:
                return i

    def finish(self, own):
        """An app the pack does not know, on the pack's own plate."""
        back = self.draw(self.back[0]) if self.back else None
        if back is None:
            return None
        k = round(N * self.scale * 0.8)
        back.alpha_composite(
            own.resize((k, k), Image.LANCZOS), ((N - k) // 2, (N - k) // 2)
        )
        return back


def vector_svg(root, ns, color):
    """An Android vector drawable as SVG."""
    from xml.sax.saxutils import quoteattr

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {float(root.get(ns + "viewportWidth", 24)):g} {float(root.get(ns + "viewportHeight", 24)):g}">'
    ]

    def walk(e):
        for c in e:
            g = lambda k, d="": c.get(ns + k, d)
            if c.tag == "group":
                f = lambda k, d: float(g(k, d))
                px, py = f("pivotX", 0), f("pivotY", 0)
                out.append(
                    f'<g transform="translate({f("translateX", 0) + px} {f("translateY", 0) + py}) rotate({f("rotation", 0)}) scale({f("scaleX", 1)} {f("scaleY", 1)}) translate({-px} {-py})">'
                )
                walk(c)
                out.append("</g>")
            elif c.tag == "path":

                def paint(k, alpha):
                    v = color(g(k))
                    return (
                        ("none", 0)
                        if not v
                        else ("#%02x%02x%02x" % v[:3], v[3] / 255 * float(g(alpha, 1)))
                    )

                fill, stroke = (
                    paint("fillColor", "fillAlpha"),
                    paint("strokeColor", "strokeAlpha"),
                )
                pick = lambda k, names: names.get(g(k), names[""])
                out.append(
                    f'<path d={quoteattr(g("pathData"))} fill="{fill[0]}" fill-opacity="{fill[1]:g}" stroke="{stroke[0]}" stroke-opacity="{stroke[1]:g}" stroke-width="{float(g("strokeWidth", 0)):g}" '
                    f'stroke-linecap="{pick("strokeLineCap", {"": "butt", "1": "round", "round": "round", "2": "square", "square": "square"})}" stroke-linejoin="{pick("strokeLineJoin", {"": "miter", "1": "round", "round": "round", "2": "bevel", "bevel": "bevel"})}" '
                    f'fill-rule="{pick("fillType", {"": "nonzero", "1": "evenodd", "evenOdd": "evenodd"})}"/>'
                )

    walk(root)
    return "".join(out) + "</svg>"


def names(app):
    base = [
        app["icon"],
        app["id"],
        app["name"],
        app["name"].replace(" ", "-"),
        app["id"].split(".")[-1],
    ]
    return list(
        dict.fromkeys(
            n.lower()
            for n in [*base[:2], *ALIAS.get(app["id"].lower(), "").split(), *base[2:]]
            if n and not n.startswith(("/", "droidloom-"))
        )
    )


def packs():
    """What can be picked: {id: (name, kind, path)}."""
    out = {}
    for d in sorted(glob.glob("/usr/share/icons/*/") + glob.glob(DATA + "/icons/*/")):
        n = os.path.basename(d[:-1])
        if (
            n != "hicolor"
            and len(glob.glob(d + "*/apps/*")) + len(glob.glob(d + "apps/*/*")) > 60
            and not n.startswith("Adwaita")
        ):
            out["linux:" + n] = n, "linux", d[:-1]
    cache = CONFIG + "/../../.cache/denial/icon-packs-2.json"
    known, new = load(cache), {}
    for f in sorted(glob.glob(PACKS + "/*.apk")) + sorted(glob.glob(ANDROID)):
        key = f"{f}:{os.path.getmtime(f)}"
        v = known.get(key)
        if v is None:
            v = ""
            try:
                with zipfile.ZipFile(f) as z:
                    if (
                        "assets/appfilter.xml" in z.namelist()
                        or f.startswith(PACKS)
                        or any(
                            n.startswith("res/") and "appfilter" in n
                            for n in z.namelist()
                        )
                    ):
                        v = (
                            os.path.basename(f)[:-4]
                            if f.startswith(PACKS)
                            else f.split("/")[-2].split("-")[0]
                        )
            except (OSError, zipfile.BadZipFile):
                pass
        new[key] = v
        if v:
            out["android:" + v] = (
                FREE.get(v, (v.split(".")[-1].replace("_", " ").title(),))[0],
                "android",
                f,
            )
    if new != known:
        save(cache, new)
    return out


def get(name):
    title, how = FREE[name]
    if how == "pacman":
        return subprocess.run(
            ["pacman", "-S", "--noconfirm", "--needed", "papirus-icon-theme"],
            check=True,
        )
    os.makedirs(PACKS, exist_ok=True)
    part = f"{PACKS}/{name}.part"

    def ask(url):
        return json.load(urllib.request.urlopen(url, timeout=30))

    for attempt in range(3):
        try:
            if how == "fdroid":
                url = f"https://f-droid.org/repo/{name}_{int(ask(f'https://f-droid.org/api/v1/packages/{name}')['suggestedVersionCode'])}.apk"
            else:
                url = next(
                    a["browser_download_url"]
                    for a in ask(f"https://api.github.com/repos/{how}/releases/latest")[
                        "assets"
                    ]
                    if a["name"].endswith(".apk")
                )
            with urllib.request.urlopen(url, timeout=60) as r, open(part, "wb") as o:
                while b := r.read(1 << 18):
                    o.write(b)
            zipfile.ZipFile(part).getinfo("AndroidManifest.xml")
            return os.replace(part, f"{PACKS}/{name}.apk")
        except (OSError, zipfile.BadZipFile) as e:
            if os.path.exists(part):
                os.remove(part)
            if attempt == 2:
                sys.exit(f"{title}: {e}")
            time.sleep(5)


# --- shapes: how far the edge is from the centre at an angle, 1 at the picture's side
def shape(kind, file=""):
    if kind == "custom":
        a = np.asarray(picture(file), np.float32)
        m = (
            a[..., 3] if a[..., 3].min() < 250 else 255 - a[..., :3].mean(-1)
        )  # a drawing without transparency: its dark part
        return np.clip(m / 255, 0, 1)
    S = N * 4
    y, x = np.mgrid[0:S, 0:S].astype(np.float32)
    x, y = (x + 0.5) / S * 2 - 1, (y + 0.5) / S * 2 - 1
    r, a = np.hypot(x, y), np.arctan2(y, x)
    ax, ay = abs(x), abs(y)

    def box(c):
        return np.hypot(np.maximum(ax - (1 - c), 0), np.maximum(ay - (1 - c), 0)) <= c

    if kind == "circle":
        m = r <= 1
    elif kind == "squircle":
        m = ax**4 + ay**4 <= 1
    elif kind == "rounded":
        m = box(0.46)
    elif kind == "square":
        m = box(0.14)
    elif kind == "teardrop":
        m = np.where((x > 0) & (y > 0), box(0.2), r <= 1)
    elif kind == "leaf":
        m = np.where(x * y > 0, box(0.16), r <= 1)
    elif kind == "hexagon":
        m = np.maximum(ax * 0.8660254 + ay * 0.5, ay) <= 0.866
    elif kind == "flower":
        m = r <= 0.87 + 0.13 * np.cos(8 * a)
    elif kind == "cookie":
        m = r <= 0.955 + 0.045 * np.cos(12 * a)
    elif kind == "clover":
        m = (
            np.minimum.reduce(
                [
                    np.hypot(x - sx * 0.47, y - sy * 0.47)
                    for sx in (-1, 1)
                    for sy in (-1, 1)
                ]
            )
            <= 0.53
        )
        m |= np.maximum(ax, ay) <= 0.47
    elif kind == "star":
        m = r <= 0.80 + 0.20 * np.cos(5 * (a + math.pi / 2)) * 0.9
    elif kind == "heart":
        X, Y = x * 1.18, -y * 1.12 + 0.12
        m = (X * X + Y * Y - 0.92) ** 3 - 1.35 * X * X * Y**3 <= 0
    elif kind == "shield":
        m = np.where(
            y < 0, box(0.22), ax <= np.sqrt(np.clip(1 - np.clip(y, 0, 1) ** 2.2, 0, 1))
        )
    else:
        return None
    return m.reshape(N, 4, N, 4).mean((1, 3)).astype(np.float32)


SHAPES = (
    "circle",
    "squircle",
    "rounded",
    "square",
    "teardrop",
    "leaf",
    "hexagon",
    "flower",
    "cookie",
    "clover",
    "star",
    "heart",
    "shield",
)


def smooth(v, a, b):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def take_apart(icon):
    """An icon as (plate colour or None, the picture on it, how strongly each pixel belongs to that picture)."""
    a = np.asarray(icon, np.float32) / 255
    al = a[..., 3]
    box = icon.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox()
    if not box:
        return None, icon, al
    l, t, r, b = box
    w, h = r - l, b - t
    solid = (al[t:b, l:r] > 0.9).mean()
    # a plate fills its box like a rounded square or a circle does, and is even along its rim
    if solid < 0.74 or min(w, h) / max(w, h) < 0.85:
        return None, icon, al
    cy, cx = (t + b) / 2, (l + r) / 2
    ang = np.linspace(0, 2 * math.pi, 96, endpoint=False)
    ys = np.clip(cy + np.sin(ang) * h * 0.46, 0, N - 1).astype(int)
    xs = np.clip(cx + np.cos(ang) * w * 0.46, 0, N - 1).astype(int)
    rim = a[ys, xs]
    rim = rim[rim[:, 3] > 0.9][:, :3]
    if len(rim) < 40:
        return None, icon, al
    plate = np.median(rim, 0)
    even = np.abs(rim - plate).max(1) < 0.16
    if even.mean() < 0.6:
        return (
            tuple(plate),
            icon.crop(box).resize((N, N), Image.LANCZOS),
            None,
        )  # a photo or gradient: only its outline can change
    full = np.asarray(icon.crop(box).resize((N, N), Image.LANCZOS), np.float32) / 255
    y, x = np.mgrid[0:N, 0:N] / N  # the plate may shade from top to bottom
    top, bottom = (
        np.median(p, 0) if len(p) > 4 else plate
        for p in (rim_part(a, box, 0), rim_part(a, box, 1))
    )
    back = top + (bottom - top) * y[..., None]
    far = np.sqrt(((full[..., :3] - back) ** 2).sum(-1))
    return (
        tuple(plate),
        icon.crop(box).resize((N, N), Image.LANCZOS),
        smooth(far, 0.12, 0.42) * full[..., 3],
    )


def rim_part(a, box, low):
    l, t, r, b = box
    h = b - t
    y = int(b - h * 0.07) if low else int(t + h * 0.07)
    s = a[min(y, N - 1), int(l + (r - l) * 0.35) : int(l + (r - l) * 0.65)]
    return s[s[:, 3] > 0.9][:, :3]


def centred(alpha, share):
    """A glyph as large as [share] of the plate, in its middle."""
    i = Image.fromarray((np.clip(alpha, 0, 1) * 255).astype(np.uint8))
    box = i.point(lambda v: 255 if v > 50 else 0).getbbox()
    if not box:
        return np.zeros((N, N), np.float32)
    i = i.crop(box)
    k = N * share / max(i.size)
    i = i.resize(
        (max(1, round(i.width * k)), max(1, round(i.height * k))), Image.LANCZOS
    )
    o = Image.new("L", (N, N))
    o.paste(i, ((N - i.width) // 2, (N - i.height) // 2))
    return np.asarray(o, np.float32) / 255


def restyle(icon, s, mask, acc):
    """One icon in the chosen shape and colours."""
    color, scale = s["color"], min(1.4, max(0.5, float(s["scale"])))
    if mask is None and color == "original":
        return icon
    plate, art, strong = take_apart(icon)
    arr = np.asarray(art, np.float32) / 255
    edge = (
        mask
        if mask is not None
        else (
            np.asarray(icon, np.float32)[..., 3] / 255
            if plate is None
            else shape("squircle")
        )
    )
    base = np.array(acc, np.float32) / 255
    out = np.zeros((N, N, 4), np.float32)
    if color in ("themed", "light", "glass", "custom", "outline"):
        if strong is None:  # no glyph to lift out: its light and dark in place of one
            g = arr[..., :3] @ np.array([0.299, 0.587, 0.114], np.float32)
            strong = smooth(g, np.quantile(g, 0.35), np.quantile(g, 0.9)) * arr[..., 3]
        elif plate is None:  # a free shape keeps its inside as shades of itself
            g = arr[..., :3] @ np.array([0.299, 0.587, 0.114], np.float32)
            on = arr[..., 3] > 0.5
            if on.any():
                lo, hi = np.quantile(g[on], [0.05, 0.95])
                strong = arr[..., 3] * (
                    1
                    if hi - lo < 0.12
                    else 0.38 + 0.62 * np.clip((g - lo) / (hi - lo), 0, 1)
                )
        glyph = centred(strong, 0.56 * scale)
        dark = base * 0.22 + 0.03
        bg, fg = {
            "themed": (dark, base * 0.35 + 0.65),
            "light": (base * 0.25 + 0.75, base * 0.45),
            "glass": (np.ones(3), np.ones(3)),
            "outline": (dark, base * 0.4 + 0.6),
            "custom": (np.array(rgb(s["bg"])) / 255, np.array(rgb(s["fg"])) / 255),
        }[color]
        if mask is None:
            edge = shape("squircle")
        k = (
            np.full((N, N), {"glass": 0.2, "outline": 0}.get(color, 1.0), np.float32)
            * edge
        )
        if color in ("glass", "outline"):
            e = Image.fromarray(np.pad((edge * 255).astype(np.uint8), 12))
            w = 9 if color == "outline" else 5
            inner = (
                np.asarray(e.filter(ImageFilter.MinFilter(w)), np.float32)[
                    12:-12, 12:-12
                ]
                / 255
            )
            k = np.maximum(k, (edge - inner) * (1 if color == "outline" else 0.55))
        total = glyph + k * (1 - glyph)
        out[..., 3] = total * (edge if color != "outline" else 1)
        out[..., :3] = (
            fg * glyph[..., None]
            + (fg if color == "outline" else bg) * (k * (1 - glyph))[..., None]
        ) / np.maximum(total, 1e-4)[..., None]
    else:
        if (
            plate is None and mask is not None
        ):  # a free shape goes on a plate that sets it off
            on = arr[..., 3] > 0.5
            mean = arr[on][:, :3].mean(0) if on.any() else np.ones(3)
            back = mean * 0.16 + 0.84 if mean.mean() < 0.72 else mean * 0.2 + 0.05
            k = round(N * 0.68 * scale)
            small = art.crop(art.getbbox() or (0, 0, N, N))
            f = k / max(small.size)
            small = small.resize(
                (max(1, round(small.width * f)), max(1, round(small.height * f))),
                Image.LANCZOS,
            )
            o = Image.new("RGBA", (N, N), (*(int(v * 255) for v in back), 255))
            o.alpha_composite(small, ((N - small.width) // 2, (N - small.height) // 2))
            arr = np.asarray(o, np.float32) / 255
        elif plate is not None and mask is not None:
            k = round(N * (1.04 if strong is None else 1.0) * scale)
            o = Image.new("RGBA", (N, N), (*(int(v * 255) for v in plate), 255))
            o.alpha_composite(
                art.resize((k, k), Image.LANCZOS).crop(
                    (
                        max(0, (k - N) // 2),
                        max(0, (k - N) // 2),
                        max(0, (k - N) // 2) + min(N, k),
                        max(0, (k - N) // 2) + min(N, k),
                    )
                ),
                (max(0, (N - k) // 2), max(0, (N - k) // 2)),
            )
            arr = np.asarray(o, np.float32) / 255
        c = arr[..., :3].copy()
        if color == "tint":  # its own light and dark, in the accent's hue
            g = (c @ np.array([0.299, 0.587, 0.114], np.float32))[..., None]
            c = np.where(
                g < 0.5,
                base * 0.18 + (base - base * 0.18) * g * 2,
                base + (1 - base) * (g * 2 - 1),
            )
        elif color == "grey":
            c = np.repeat(
                (c @ np.array([0.299, 0.587, 0.114], np.float32))[..., None], 3, -1
            )
        out[..., :3], out[..., 3] = (
            c,
            arr[..., 3] * edge if mask is not None else arr[..., 3],
        )
    return Image.fromarray((np.clip(out, 0, 1) * 255).round().astype(np.uint8), "RGBA")


def apply():
    s = DEFAULT | load(CONFIG + "/icons.json")
    look = load(CONFIG + "/look.json")
    if not s["on"]:
        return off()
    old = look.get("iconSlot")
    slot = SLOTS[1] if old == SLOTS[0] else SLOTS[0]
    to = f"{ICONS}/{slot}/apps"
    os.makedirs(to, exist_ok=True)
    mine = load(CONFIG + "/icons-made.json").get("files", [])
    pack, missing, made = None, 0, []
    if s["pack"]:
        p = packs().get(s["pack"])
        try:
            pack = p and {"linux": LinuxPack, "android": AndroidPack}[p[1]](p[2])
        except Exception as e:
            print(f"pack {s['pack']}: {e}", file=sys.stderr)
    try:
        mask = None if s["shape"] == "none" else shape(s["shape"], s["shapeFile"])
    except (OSError, ValueError) as e:
        print(f"shape: {e}", file=sys.stderr)
        mask = None
    acc = accent()
    for app in {a["icon"]: a for a in reversed(apps())}.values():
        if app["icon"].startswith("/"):
            continue  # names a file, not an icon: nothing can stand in for it
        try:
            icon = None
            if pack:
                try:
                    icon = pack.find(app)
                except Exception as e:
                    print(f"{app['name']} in the pack: {e}", file=sys.stderr)
            if icon is None:
                f = own_icon(app["icon"])
                if not f:
                    continue
                missing += bool(pack)
                own = picture(f)
                icon = pack and pack.finish(own) or own
            name = f"{re.sub(r'[.](png|svg|webp)$', '', app['icon'])}.png"
            restyle(icon, s, mask, acc).save(
                f"{to}/{name}.new", "PNG", compress_level=3
            )
            os.replace(f"{to}/{name}.new", f"{to}/{name}")
            made.append(f"{slot}/apps/{name}")
        except Exception as e:
            print(f"{app['name']}: {e}", file=sys.stderr)
    save(CONFIG + "/icons-made.json", {"files": made})
    announce(slot)
    for f in set(mine) - set(made):
        try:
            os.remove(f"{ICONS}/{f}")
        except OSError:
            pass
    print(f"{len(made)} icons" + (f", {missing} not in the pack" if missing else ""))


def announce(slot):
    look = load(
        CONFIG + "/look.json"
    )  # read just now: the app may have changed it while the icons were drawn
    look.update(icons=int(look.get("icons", 0)) + 1, iconSlot=slot)
    save(CONFIG + "/look.json", look)
    # the shell lists the apps again when an entry changes
    os.makedirs(APPS, exist_ok=True)
    with open(APPS + "/org.themeengine.IconsChanged.desktop", "w") as o:
        o.write(
            f"[Desktop Entry]\nType=Application\nName=Icons\nNoDisplay=true\nExec=true\nX-Count={look['icons']}\n"
        )
    subprocess.run(
        ["gtk-update-icon-cache", "-qtf", ICONS], capture_output=True
    ) if os.path.exists(ICONS + "/index.theme") else os.utime(ICONS)


def off():
    for f in load(CONFIG + "/icons-made.json").get("files", []):
        try:
            os.remove(f"{ICONS}/{f}")
        except OSError:
            pass
    save(CONFIG + "/icons-made.json", {"files": []})
    announce("")
    print("original icons")


def kde(c):
    """KDE's apps take their accent from here."""
    path = os.path.join(os.path.dirname(CONFIG), "kdeglobals")
    g = configparser.RawConfigParser(strict=False, interpolation=None)
    g.optionxform = str
    try:
        g.read(path, encoding="utf-8")
    except (configparser.Error, UnicodeDecodeError):
        return  # someone's own: leave it
    v = ",".join(map(str, c))
    on = "20,20,24" if sum(c) > 380 else "255,255,255"
    want = {
        ("General", "AccentColor"): v,
        ("Colors:Selection", "BackgroundNormal"): v,
        ("Colors:Selection", "ForegroundNormal"): on,
        **{
            (f"Colors:{p}", k): v
            for p in ("View", "Window", "Button")
            for k in ("DecorationFocus", "DecorationHover")
        },
    }
    if all(g.get(*k, fallback=None) == x for k, x in want.items()):
        return
    for (part, k), x in want.items():
        if not g.has_section(part):
            g.add_section(part)
        g.set(part, k, x)
    with open(path + ".new", "w") as o:
        g.write(o, space_around_delimiters=False)
    os.replace(path + ".new", path)


def watch():
    """New apps, updated icons and a new accent get the look too."""
    dirs = [
        d
        for d in (APPS, ICONS + "/128x128/apps", "/usr/share/applications")
        if os.path.isdir(d)
    ]
    seen = None
    while True:
        now = (
            sorted(
                (f, os.path.getmtime(f))
                for d in dirs
                for f in glob.glob(d + "/*")
                if "IconsChanged" not in f and os.path.exists(f)
            ),
            accent(),
        )
        if (
            seen is not None
            and now != seen
            and (DEFAULT | load(CONFIG + "/icons.json"))["on"]
        ):
            time.sleep(3)
            subprocess.run([sys.argv[0], "apply"])
        seen = now
        kde(now[1])
        try:
            subprocess.run(
                [
                    "inotifywait",
                    "-qq",
                    "-t",
                    "600",
                    "-e",
                    "close_write,moved_to,delete",
                    *dirs,
                    CONFIG,
                    HOME + "/.local/state/denial",
                ],
                timeout=700,
            )
        except (OSError, subprocess.TimeoutExpired):
            time.sleep(60)
        time.sleep(1)


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "apply":
        apply()
    elif what == "off":
        off()
    elif what == "watch":
        watch()
    elif what == "shapes" and len(sys.argv) == 3:
        os.makedirs(sys.argv[2], exist_ok=True)
        for k in SHAPES:
            i = Image.new("RGBA", (N, N), "white")
            i.putalpha(Image.fromarray((shape(k) * 255).astype(np.uint8)))
            i.resize((96, 96), Image.LANCZOS).save(f"{sys.argv[2]}/{k}.png")
    elif what == "packs":
        print(json.dumps({k: v[0] for k, v in packs().items()}))
    elif what == "get" and len(sys.argv) == 3 and sys.argv[2] in FREE:
        get(sys.argv[2])
    elif what == "--check":
        plate = Image.new("RGBA", (N, N), (20, 90, 200, 255))
        plate.paste((255, 255, 255, 255), (90, 90, 166, 166))
        free = Image.new("RGBA", (N, N))
        free.paste((240, 120, 30, 255), (60, 100, 200, 150))
        assert take_apart(plate)[0] is not None and take_apart(free)[0] is None
        for k in SHAPES:
            m = shape(k)
            assert 0.5 < m.mean() < 1 and m[0, 0] < 0.5 and m[N // 2, N // 2] == 1, (
                k,
                m.mean(),
            )
            for c in (
                "original",
                "themed",
                "light",
                "glass",
                "custom",
                "outline",
                "tint",
                "grey",
            ):
                for i in (plate, free):
                    assert (
                        restyle(
                            i, DEFAULT | dict(color=c), m, (208, 188, 255)
                        ).getpixel((0, 0))[3]
                        < 128
                    ), (k, c)
        print("ok")
    else:
        sys.exit(__doc__)
