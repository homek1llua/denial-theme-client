#!/usr/bin/env python3
"""Theme Studio: icons, fingerprint, battery, colours, unlock animation, app animations, lock screen clock, dynamic island and system look of the Denial shell.
Every change is saved at once in ~/.config/denial (look, icons, unlock-animation, lock-clock, island .json); the shell follows them. Icons are drawn by theme_icons.py."""

import glob, json, math, os, shutil, subprocess, sys, time
from theme_common import cache_dir, load, save

DEFAULT = dict(
    start="point",
    x=0.5,
    y=0.891,
    order="near",
    path="arc",
    lockExit="up",
    widgetsDrop=True,
    fade=False,
    ms=950,
    stagger=0.55,
    bounce=0.5,
    arc=0.27,
    spin=-52,
    flip=0,
    size=0.15,
)
PRESETS = {
    "Fingerprint burst": {},
    "iOS zoom": dict(
        start="zoom",
        order="middle",
        ms=1300,
        stagger=0.35,
        bounce=0,
        arc=0,
        spin=0,
        size=3.6,
        lockExit="glide",
        widgetsDrop=False,
    ),
    "Tornado": dict(
        start="outside",
        order="random",
        path="spiral",
        ms=1700,
        stagger=0.5,
        bounce=0,
        arc=1,
        spin=720,
        size=0.3,
        lockExit="swirl",
        widgetsDrop=False,
    ),
    "Galaxy": dict(
        x=0.5,
        y=0.5,
        order="middle",
        path="spiral",
        ms=1800,
        stagger=0.5,
        bounce=0.2,
        arc=0.75,
        spin=360,
        size=0,
        lockExit="shrink",
        widgetsDrop=False,
    ),
    "Hyperspace": dict(
        start="zoom",
        order="random",
        path="spiral",
        ms=1300,
        stagger=0.6,
        bounce=0,
        arc=0.2,
        spin=0,
        size=4,
        lockExit="shrink",
        widgetsDrop=False,
        fade=True,
    ),
    "Glitch": dict(
        start="place",
        order="random",
        path="glitch",
        ms=1100,
        stagger=0.5,
        bounce=0,
        arc=0.7,
        spin=0,
        size=1,
        lockExit="glide",
        widgetsDrop=False,
    ),
    "Bouncy balls": dict(
        start="above",
        order="random",
        path="bounce",
        ms=1800,
        stagger=0.6,
        bounce=0,
        spin=180,
        size=1,
        lockExit="fall",
        widgetsDrop=False,
    ),
    "Flip board": dict(
        start="place",
        order="top",
        ms=1300,
        stagger=0.8,
        bounce=0,
        arc=0,
        spin=0,
        flip=540,
        size=1,
        lockExit="left",
        widgetsDrop=False,
    ),
    "Snake": dict(
        start="left",
        order="top",
        path="wave",
        ms=1700,
        stagger=1,
        bounce=0.1,
        arc=1,
        spin=40,
        size=0.8,
        lockExit="right",
    ),
    "Popcorn": dict(
        start="below",
        order="random",
        ms=1200,
        stagger=0.8,
        bounce=1,
        arc=0.5,
        spin=400,
        size=0.3,
        lockExit="down",
        widgetsDrop=False,
    ),
    "Total chaos": dict(
        start="scatter",
        order="random",
        path="spiral",
        ms=2000,
        stagger=0.4,
        bounce=0.6,
        arc=-1,
        spin=720,
        flip=900,
        size=3,
        lockExit="swirl",
        widgetsDrop=False,
        fade=True,
    ),
    "Black hole": dict(
        x=0.5,
        y=0.45,
        order="near",
        ms=1300,
        stagger=0.45,
        bounce=0.15,
        arc=1,
        spin=-360,
        size=0,
        widgetsDrop=False,
        fade=True,
    ),
    "Rain": dict(
        start="above",
        order="bottom",
        ms=1100,
        stagger=0.8,
        bounce=0.6,
        arc=0,
        spin=0,
        size=1,
    ),
    "Rise": dict(
        start="below",
        order="top",
        ms=900,
        stagger=0.7,
        bounce=0.45,
        arc=0,
        spin=0,
        size=0.7,
        fade=True,
    ),
    "Implosion": dict(
        start="outside",
        order="random",
        ms=900,
        stagger=0.4,
        bounce=0.3,
        arc=0.25,
        spin=120,
        size=2.6,
        fade=True,
    ),
    "Card deal": dict(
        x=1,
        y=1,
        order="top",
        ms=1300,
        stagger=0.85,
        bounce=0.2,
        arc=0.35,
        spin=180,
        size=0.8,
        lockExit="left",
    ),
    "Scatter": dict(
        start="scatter",
        order="random",
        ms=1000,
        stagger=0.35,
        bounce=0.7,
        arc=0.6,
        spin=200,
        size=0.2,
        fade=True,
        widgetsDrop=False,
    ),
    "Slingshot": dict(
        start="left",
        order="bottom",
        ms=900,
        stagger=0.6,
        bounce=1,
        arc=0,
        spin=-20,
        size=1,
        lockExit="right",
    ),
    "Pop": dict(
        start="place",
        order="top",
        ms=800,
        stagger=0.7,
        bounce=0.8,
        arc=0,
        spin=0,
        size=0,
        widgetsDrop=False,
    ),
    "Calm": dict(
        start="place",
        order="near",
        ms=500,
        stagger=0,
        bounce=0,
        arc=0,
        spin=0,
        size=0.88,
        fade=True,
        widgetsDrop=False,
    ),
}
PRESETS = {k: DEFAULT | v for k, v in PRESETS.items()}
CONFIG = os.path.join(
    os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "denial"
)
(
    FILE,
    CLOCK_FILE,
    ISLAND_FILE,
    LOOK_FILE,
    ICONS_FILE,
    SETTINGS_FILE,
    THEMES_FILE,
    VIZ_FILE,
) = (
    os.path.join(CONFIG, n + ".json")
    for n in (
        "unlock-animation",
        "lock-clock",
        "island",
        "look",
        "icons",
        "settings",
        "themes",
        "visualizer",
    )
)
LIVE = "theme_live_wallpaper.py"
LIVE_FILE = os.path.join(CONFIG, "live-wallpaper.json")
LIVE_DIR = os.path.join(
    os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"),
    "denial",
    "live",
)
CUT = os.path.join(os.environ.get("XDG_RUNTIME_DIR") or "/tmp", "theme-studio-cutout")
DEPTH = os.path.join(
    cache_dir(),
    "denial",
    "wallpaper_depth.py",
)
VIZ = dict(
    enabled=True,
    style="bars",
    color="white",
    color2="accent",
    gradient=False,
    opacity=0.85,
    sensitivity=1.0,
    smooth=0.5,
    spread=0.5,
    count=56,
    thickness=0.55,
    round=True,
    order="low",
    grow="up",
    height=0.16,
    bottom=0.0,
    width=1.0,
    glow=0.2,
    peaks=True,
    depth=True,
    cover=True,
    size=0.42,
    x=0.5,
    y=0.6,
    spin=0.0,
    pulse=0.4,
)
VIZ_STYLES = [
    ("bars", "Bars"),
    ("mirror", "Mirror"),
    ("aurora", "Aurora"),
    ("ring", "Ring"),
    ("dots", "Dots"),
    ("wave", "Wave"),
]
VIZ_LOOKS = {
    "Classic": {},
    "Album": dict(color="cover", color2="cover", gradient=True, glow=0.35),
    "Neon": dict(
        color="#4df3ff",
        color2="#ff4df0",
        gradient=True,
        glow=0.8,
        opacity=1.0,
        thickness=0.4,
    ),
    "Skyline": dict(
        count=28,
        round=False,
        thickness=0.85,
        spread=0.2,
        peaks=False,
        height=0.22,
        opacity=0.6,
    ),
    "Needles": dict(count=110, thickness=0.3, spread=0.8, order="middle", height=0.2),
    "Heartbeat": dict(grow="both", order="middle", bottom=0.3, height=0.2, peaks=False),
    "Northern lights": dict(
        style="aurora",
        color="#5dffb0",
        color2="#7a5cff",
        gradient=True,
        height=0.3,
        glow=0.6,
        opacity=1.0,
    ),
    "Record": dict(
        style="ring",
        color="cover",
        color2="white",
        gradient=True,
        spin=12.0,
        count=72,
        size=0.6,
        y=0.55,
    ),
    "Arcade": dict(
        style="dots",
        color="#4dff88",
        color2="#ffd166",
        round=False,
        count=32,
        thickness=0.8,
        height=0.2,
    ),
}
ISLAND = dict(
    enabled=False, media=True, notifications=True, events=True, sounds=True, camera=57
)
CLOCK = dict(
    big=False,
    material="glass",
    depth=True,
    height=0.3,
    weight=1000,
    top=0.09,
    width=1.0,
    x=0.5,
    stacked=False,
    colon=True,
    font="tall",
    fontFile="",
    color="white",
    color2="#7c9cff",
    glow=0.0,
    shrink=True,
    date=True,
    note="",
)
FACES = {
    "Tall glass": {},
    "Stacked": dict(stacked=True, height=0.12, width=0.8, top=0.07),
    "Frosted": dict(material="frost", font="clean", height=0.0, top=0.1),
    "Contour": dict(material="outline", height=0.45, glow=0.6),
    "Neon": dict(
        material="outline", font="gothic", height=0.1, color="accent", glow=1.0
    ),
    "Sunset": dict(material="gradient", height=0.55, color="#ffd166", color2="#ff4d8d"),
    "Serif": dict(material="glass", font="serif", height=0.25, colon=False),
    "Corner": dict(
        font="clean", width=0.42, x=0.0, height=0.0, material="solid", top=0.1
    ),
    "Script": dict(font="script", material="solid", height=0.0, width=0.8, glow=0.3),
    "Big stack": dict(
        stacked=True,
        font="gothic",
        height=0.1,
        width=0.95,
        material="glass",
        colon=False,
    ),
}
FACE_KEYS = (
    "material",
    "height",
    "weight",
    "top",
    "width",
    "x",
    "stacked",
    "colon",
    "font",
    "color",
    "color2",
    "glow",
)
MATERIALS = [
    ("glass", "Liquid glass"),
    ("frost", "Frosted glass"),
    ("solid", "Solid"),
    ("gradient", "Two colours"),
    ("outline", "Contour only"),
]
# for the preview: Pango's name; the shell loads the same files itself
CLOCK_FONTS = [
    ("tall", "Tall", "OPPO Big-Clock 06"),
    ("clean", "Clean", "Adwaita Sans"),
    ("serif", "Serif", "Nimbus Roman Bold"),
    ("gothic", "Round", "URW Gothic Semi-Bold"),
    ("mono", "Mono", "Adwaita Mono Bold"),
    ("script", "Script", "Z003 Medium Italic"),
]
W, H = 432.0, 960.0
LOOK = dict(
    mark="ring",
    markFile="",
    markWhen="always",
    markSize=1.0,
    markColor="white",
    unlock="none",
    battery="stock",
    batteryPercent=True,
    batteryColor="auto",
    cardRadius=52,
    screenRadius=22,
    openMs=400,
    closeMs=460,
    bounce=0.06,
    appFrom="icon",
)
APP_KEYS = (
    "cardRadius",
    "openMs",
    "closeMs",
    "bounce",
    "appFrom",
)  # screenRadius belongs to the phone, not to a style
APPS = {
    "Standard": {},
    "Fluid": dict(cardRadius=60, openMs=520, closeMs=560, bounce=0.1),
    "Quick": dict(cardRadius=44, openMs=260, closeMs=280, bounce=0),
    "Bouncy": dict(cardRadius=64, openMs=520, closeMs=560, bounce=0.28),
    "Slide up": dict(cardRadius=44, openMs=420, closeMs=380, bounce=0, appFrom="below"),
    "Zoom": dict(openMs=340, closeMs=320, bounce=0.05, appFrom="middle"),
    "Dreamy": dict(cardRadius=80, openMs=850, closeMs=800, bounce=0.12),
    "Square": dict(cardRadius=8, openMs=330, closeMs=360, bounce=0),
}
# the shell's own settings: section, key, title, kind, default
SHELL = [
    (
        "Animations",
        [
            (
                "animations",
                "durationScale",
                "Animation length",
                (0.5, 2, 0.05, lambda v: f"{v:.0%}"),
                1.0,
            ),
            ("appearance", "liquidAnimations", "Liquid controls", None, True),
            ("animations", "animateLockScreen", "Animate the lock screen", None, True),
            (
                "animations",
                "shadeStyle",
                "Notification panel",
                [("sheet", "Slides down"), ("fade", "Fades in")],
                "sheet",
            ),
        ],
    ),
    (
        "Shape",
        [
            (
                "appearance",
                "windowCornerRadiusScale",
                "Panels and windows",
                (0, 2, 0.05, lambda v: f"{v:.0%}"),
                0.5,
            ),
            (
                "appearance",
                "interfaceCornerRadiusScale",
                "Buttons, tiles and cards",
                (0, 2, 0.05, lambda v: f"{v:.0%}"),
                1.2,
            ),
        ],
    ),
    (
        "Material",
        [
            (
                "appearance",
                "transparencyMode",
                "Panels are",
                [("glass", "Liquid glass"), ("blur", "Blurred"), ("off", "Solid")],
                "glass",
            ),
            (
                "appearance",
                "panelOpacity",
                "Panel opacity",
                (0.05, 1, 0.05, lambda v: f"{v:.0%}"),
                0.5,
            ),
            (
                "appearance",
                "cardOpacity",
                "Card opacity",
                (0, 1, 0.05, lambda v: f"{v:.0%}"),
                0.45,
            ),
            (
                "glass",
                "blurSigma",
                "Glass blur",
                (0, 30, 0.5, lambda v: f"{v:.0f}"),
                16,
            ),
            (
                "glass",
                "refraction",
                "Glass bends light",
                (0, 1, 0.05, lambda v: f"{v:.0%}"),
                0.4,
            ),
            (
                "glass",
                "dispersion",
                "Rainbow edges",
                (0, 1, 0.05, lambda v: f"{v:.0%}"),
                0,
            ),
            (
                "glass",
                "saturation",
                "Glass colour strength",
                (0.5, 2, 0.05, lambda v: f"{v:.0%}"),
                1,
            ),
        ],
    ),
    (
        "Home screen",
        [
            (
                "appearance",
                "homeLabelSize",
                "Size of the names",
                (11, 18, 0.5, lambda v: f"{v:g}"),
                13,
            ),
            ("appearance", "hideGesturePills", "Hide the gesture bar", None, False),
        ],
    ),
]
ICON = dict(
    on=False,
    pack="",
    shape="none",
    shapeFile="",
    color="original",
    fg="#ffffff",
    bg="#20202a",
    scale=1.0,
)
MARKS = [
    ("ring", "Ring"),
    ("lines", "Print"),
    ("ripple", "Ripples"),
    ("orbit", "Orbit"),
    ("halo", "Halo"),
    ("pulse", "Heartbeat"),
    ("petals", "Flower"),
    ("image", "Picture or GIF…"),
    ("none", "Nothing"),
]
WHEN = [
    ("always", "Always"),
    ("touch", "While a finger is on it"),
    ("unlock", "When it unlocks"),
]
EFFECTS = [
    ("none", "None"),
    ("wave", "Shockwave"),
    ("sparks", "Sparks"),
    ("zoom", "Fingerprint zooms out"),
]
BATTERIES = [
    ("stock", "Standard"),
    ("outlined", "Outlined"),
    ("filled", "Filled"),
    ("pill", "Number"),
    ("circle", "Ring"),
    ("text", "Text only"),
    ("line", "Line"),
    ("bar", "Upright"),
    ("blocks", "Blocks"),
    ("dots", "Dots"),
    ("drop", "Ball"),
    ("heart", "Heart"),
]
SHAPES = [
    (n, n.title())
    for n in (
        "none",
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
] + [("custom", "Own picture…")]
COLOURS = [
    ("original", "Original"),
    ("themed", "Themed dark"),
    ("light", "Themed light"),
    ("tint", "Tinted"),
    ("glass", "Glass"),
    ("outline", "Outline"),
    ("grey", "Grey"),
    ("custom", "My colours"),
]
SHAPE_PICTURES = "/usr/local/share/theme-studio/shapes"
ACCENTS = [
    "#d0bcff",
    "#7c9cff",
    "#3fb8ff",
    "#2fd6b5",
    "#5fd35f",
    "#d8d13a",
    "#ffa63d",
    "#ff6b5e",
    "#ff5fa8",
    "#c65cff",
    "#b0b8c4",
]
# icons and look go back to the default where a theme leaves them out; clock, accent and animation then stay as they are
THEMES = {
    "Original": {},
    "Material": dict(
        icons=dict(on=True, shape="cookie", color="themed"),
        look=dict(
            mark="petals",
            markColor="accent",
            battery="circle",
            batteryColor="accent",
            unlock="wave",
        ),
        accent="wallpaper",
        animation="Rise",
    ),
    "Glass": dict(
        icons=dict(on=True, shape="squircle", color="glass"),
        look=dict(mark="ripple", battery="pill", **APPS["Fluid"]),
        clock=dict(big=True) | FACES["Frosted"],
        animation="iOS zoom",
    ),
    "Neon": dict(
        icons=dict(on=True, shape="circle", color="outline"),
        look=dict(
            mark="halo",
            markColor="accent",
            battery="blocks",
            batteryColor="accent",
            unlock="wave",
        ),
        accent="#ff3fd0",
        animation="Hyperspace",
    ),
    "Terminal": dict(
        icons=dict(on=True, shape="square", color="custom", fg="#4dff88", bg="#07140b"),
        look=dict(
            mark="lines",
            markColor="#4dff88",
            battery="text",
            batteryColor="#4dff88",
            **APPS["Square"],
        ),
        accent="#4dff88",
        animation="Glitch",
    ),
    "Candy": dict(
        icons=dict(on=True, shape="flower", color="light"),
        look=dict(
            mark="pulse",
            markColor="#ff8fc7",
            battery="heart",
            batteryColor="#ff8fc7",
            unlock="sparks",
            **APPS["Bouncy"],
        ),
        accent="#ff7fc0",
        animation="Popcorn",
    ),
    "Ink": dict(
        icons=dict(on=True, shape="rounded", color="grey"),
        look=dict(mark="orbit", battery="line", **APPS["Quick"]),
        accent="#b0b8c4",
        animation="Calm",
    ),
}
# editable presets live in files/data/presets.json; the tables above are the fallback
try:
    _p = json.load(
        open(
            os.path.join(
                os.path.dirname(os.path.realpath(__file__)),
                "..",
                "data",
                "presets.json",
            )
        )
    )
    for _k in (
        "PRESETS",
        "VIZ_LOOKS",
        "FACES",
        "THEMES",
        "APPS",
        "MARKS",
        "WHEN",
        "EFFECTS",
        "BATTERIES",
        "SHAPES",
        "COLOURS",
        "VIZ_STYLES",
        "MATERIALS",
        "CLOCK_FONTS",
        "ACCENTS",
    ):
        if _k in _p:
            globals()[_k] = _p[_k]
except (OSError, ValueError):
    pass


def pose(s, p, drop, cx, cy, tw, th):
    """unlockFlightPose of Denial's unlock_flight.dart: (dx, dy, scale, angle, opacity, width), None before the tile appears."""

    def chance(salt):
        v = math.sin(cx * 12.9898 + cy * 78.233 + salt) * 43758
        return v - math.floor(v)

    unit = lambda v: min(1.0, max(0.0, v))
    falls = drop and s["widgetsDrop"]
    ox, oy = cx - W / 2, cy - H / 2
    far = math.hypot(ox, oy)
    fx, fy = (
        (cx, -th / 2 - 24)
        if falls
        else {
            "above": (cx, -th),
            "below": (cx, H + th),
            "left": (-tw, cy),
            "right": (W + tw, cy),
            "outside": (cx + ox / far * 0.75 * H, cy + oy / far * 0.75 * H)
            if far >= 1
            else (cx, cy - 0.75 * H),
            "scatter": (chance(1) * W, chance(2) * H),
            "place": (cx, cy),
            "zoom": (W / 2 + ox * s["size"], H / 2 + oy * s["size"]),
        }.get(s["start"], (s["x"] * W, s["y"] * H))
    )
    wx, wy = cx - fx, cy - fy
    near = unit(math.hypot(wx, wy) / H)
    turn = {
        "far": 1 - near,
        "middle": unit(far / (0.5 * H)),
        "top": unit(cy / H),
        "bottom": 1 - unit(cy / H),
        "random": chance(3),
    }.get(s["order"], near)
    spread = 0.6 * s["stagger"]
    t = unit((p - spread * (0.5 if falls else turn)) / (1 - spread))
    if t <= 0:
        return None
    u = t - 1
    land = lambda over: 1 + (over + 1) * u**3 + over * u * u
    alpha = min(1.0, t * 2.5) if s["fade"] else 1.0
    m = land(1.5 * s["bounce"]) - 1
    if falls:
        return wx * m, wy * m, 1.0, 0.0, alpha, 1.0
    side, path, arc = -1.0 if wx < 0 else 1.0, s["path"], s["arc"]
    if path == "bounce":
        m = bounce_out(t) - 1
    dx, dy = wx * m, wy * m
    scale = s["size"] + (1 - s["size"]) * land(
        (1.5 if s["start"] == "zoom" else 3.5) * s["bounce"]
    )
    if path == "spiral":
        a = arc * 4 * math.pi * u * u
        x, y = ox + dx, oy + dy
        dx, dy = (
            x * math.cos(a) - y * math.sin(a) - ox,
            x * math.sin(a) + y * math.cos(a) - oy,
        )
    elif path == "wave":
        n = math.hypot(wx, wy)
        ax, ay = (0, 1) if n < 1 else (wx / n, wy / n)
        sway = 0.35 * W * arc * math.sin(4 * math.pi * t) * (1 - t)
        dx -= ay * sway
        dy += ax * sway
    elif path == "glitch" and t < 0.85:
        k = math.floor(t * 14)
        dx += (chance(k + 10) - 0.5) * W * arc
        dy += (chance(k + 30) - 0.5) * 0.3 * H * arc
        scale *= 0.7 + 0.8 * chance(k + 70)
        if chance(k + 50) < 0.25:
            alpha = 0.0
    elif path == "arc":
        bow = 0.6 * arc * side * math.sin(math.pi * t) * (1 - t)
        dx -= wy * bow
        dy += wx * bow
    width = math.cos(math.radians(s["flip"]) * u * u)
    return (
        dx,
        dy,
        max(0.0, scale),
        math.radians(s["spin"]) * side * u * u,
        alpha,
        width if abs(width) >= 0.02 else 0.02,
    )


def bounce_out(t):  # Flutter's Curves.bounceOut
    for edge, back, up in ((1, 0, 0), (2, 1.5, 0.75), (2.5, 2.25, 0.9375)):
        if t < edge / 2.75:
            return 7.5625 * (t - back / 2.75) ** 2 + up
    return 7.5625 * (t - 2.625 / 2.75) ** 2 + 0.984375


def app_ends(s):
    """Where an app starts and ends: centre x, y, width, height."""
    return {
        "below": (W / 2, 1.42 * H + 8, 0.84 * W, 0.84 * H),
        "middle": (W / 2, H / 2, 0.56 * 0.58 * H, 0.58 * H),
    }.get(s["appFrom"], (164, 608, 60, 60)), (W / 2, H / 2, W, H)


def app_pose(s, t, back):
    """The app's rectangle [t] seconds after it began to open or, [back], to close; the last value is what is left of the way."""
    a, b = app_ends(s)
    bounce = min(0.6, s["bounce"] * 2) if back else s["bounce"]
    w = 2 * math.pi / (s["closeMs" if back else "openMs"] / 1000)
    z = 1 - bounce  # Flutter's CupertinoMotion
    left = (
        math.exp(-w * t) * (1 + w * t)
        if z >= 1
        else math.exp(-z * w * t)
        * (
            math.cos(w * math.sqrt(1 - z * z) * t)
            + z / math.sqrt(1 - z * z) * math.sin(w * math.sqrt(1 - z * z) * t)
        )
    )
    k = left if back else 1 - left
    return (*(x + (y - x) * k for x, y in zip(a, b)), left if t else 0)


def app_radius(s, width):
    """As in Denial's app_flight_layer.dart: an icon's corners, then a card's, then the screen's."""
    a = app_ends(s)[0][2]
    ease = lambda t: (lambda x: x * x * (3 - 2 * x))(min(1, max(0, t)))
    card = 0.7 * W
    flying = s["screenRadius"] + (s["cardRadius"] - s["screenRadius"]) * min(
        1, max(0, (W - width) / (W - card))
    )
    k = ease((width - a) / (W - a) / 0.3)
    return max(0, width) * 0.24 * (1 - k) + flying * k


def clock_shape(s):
    """As in Denial's big_clock.dart: rise and fall of a line, its stretch, and all lines' height, for one unit of font size."""
    tall = s["font"] == "tall"
    rise, fall = (
        (0.671, 0.0725 + 0.00347 * (1 + 999 * s["height"])) if tall else (0.74, 0.015)
    )
    stretch = 1 if tall else 1 + 2.4 * s["height"]
    line = (rise + fall) * stretch
    return rise, line, stretch, 2 * line + 0.12 if s["stacked"] else line




def clean(d, defaults):
    return defaults | {
        k: d[k]
        for k, v in defaults.items()
        if isinstance(d, dict)
        and k in d
        and isinstance(d[k], (int, float) if isinstance(v, (int, float)) else str)
    }




def read():
    d = load(FILE)
    saved = d.get("saved") if isinstance(d.get("saved"), dict) else {}
    return (
        clean(d.get("active"), DEFAULT),
        {str(k): clean(v, DEFAULT) for k, v in saved.items()},
        d.get("shade") is not False,
    )


def viz_values(s, t):
    """A made-up tune for the preview: bar heights and peaks, placed as in Denial's visualizer.dart."""
    n = int(s["count"])
    beat = abs(math.sin(t * 3.6)) ** 3
    v = [
        min(
            1,
            s["sensitivity"]
            * (
                (1 - i / n) ** 1.2
                * (0.25 + 0.75 * beat)
                * (0.6 + 0.4 * math.sin(i * 1.9 + t * 5))
                + 0.55
                * max(
                    0, math.sin(i * 23 / n + t * 1.7) * math.sin(i * 61 / n - t * 2.3)
                )
                ** 2
            ),
        )
        for i in range(n)
    ]
    if s["spread"]:
        k = 0.35 + 0.55 * s["spread"]
        for i in range(1, n):
            v[i] = max(v[i], v[i - 1] * k)
        for i in range(n - 2, -1, -1):
            v[i] = max(v[i], v[i + 1] * k)
    order = "middle" if s["style"] == "mirror" else s["order"]
    if order != "low":
        out = [(abs(2 * i + 1 - n) - (n % 2 == 0)) / (n - 1) for i in range(n)]
        v = [
            v[min(n - 1, max(0, round((o if order == "middle" else 1 - o) * (n - 1))))]
            for o in out
        ]
    return v, [min(1, x * 1.12 + 0.03) for x in v], beat


if "--check" in sys.argv:
    for k, name in VIZ_STYLES:
        for n in (8, 31, 128):
            v, p, _ = viz_values(VIZ | dict(style=k, count=n), 1.3)
            assert (
                len(v) == n
                and all(0 <= a <= b + 1e-9 <= 1.1 for a, b in zip(v, p))
                and (k != "mirror" or v == v[::-1])
            ), name
    for name, l in VIZ_LOOKS.items():
        assert (
            set(l) <= set(VIZ)
            and l.get("style", "bars") in dict(VIZ_STYLES)
            and clean(l, VIZ) == VIZ | l
        ), name
    for name, s in PRESETS.items():
        for drop in (False, True):
            assert pose(s, 0, drop, 60, 300, 90, 100) is None, name
            assert (
                max(
                    abs(a - b)
                    for a, b in zip(
                        pose(s, 1, drop, 60, 300, 90, 100), (0, 0, 1, 0, 1, 1)
                    )
                )
                < 1e-9
            ), name
    for name, f in FACES.items():
        assert (
            set(f) <= set(FACE_KEYS)
            and f.get("material", "glass") in dict(MATERIALS)
            and f.get("font", "tall") in [k for k, *_ in CLOCK_FONTS]
            and clock_shape(CLOCK | f)[3] > 0.5
        ), name
    for name, a in APPS.items():
        assert set(a) <= set(APP_KEYS), name
        for back in (False, True):
            assert (
                max(
                    abs(x - y)
                    for x, y in zip(
                        app_pose(LOOK | a, 0, back), (*app_ends(LOOK | a)[back], 0)
                    )
                )
                < 0.5
                and max(
                    abs(x - y)
                    for x, y in zip(
                        app_pose(LOOK | a, 9, back), (*app_ends(LOOK | a)[not back], 0)
                    )
                )
                < 0.5
            ), name
        assert abs(app_radius(LOOK | a, W) - LOOK["screenRadius"]) < 1e-9, name
    for name, t in THEMES.items():
        assert (
            t.get("animation", "Fingerprint burst") in PRESETS
            and set(t.get("icons", {})) <= set(ICON)
            and set(t.get("look", {})) <= set(LOOK)
            and set(t.get("clock", {})) <= set(CLOCK)
        ), name
        for key, options in (
            ("mark", MARKS),
            ("unlock", EFFECTS),
            ("battery", BATTERIES),
        ):
            assert t.get("look", {}).get(key, options[0][0]) in dict(options), name
    print("ok")
    sys.exit()

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Adw, Gdk, GdkPixbuf, Gio, GLib, Gtk, Pango, PangoCairo
import cairo

COLORS = [
    (0.98, 0.42, 0.42),
    (1, 0.66, 0.3),
    (0.98, 0.84, 0.35),
    (0.45, 0.85, 0.5),
    (0.35, 0.8, 0.85),
    (0.4, 0.6, 1),
    (0.65, 0.5, 1),
    (0.95, 0.5, 0.8),
]
TILES = [(216.0, 170.0, 330.0, 130.0, None)] + [
    (60.0 + 104 * c, 372.0 + 118 * r, 90.0, 100.0, COLORS[(r * 3 + c * 5) % 8])
    for r in range(5)
    for c in range(4)
    if (r, c) not in ((3, 3), (3, 2))
]
CHOICES = [
    (
        "start",
        "Icons start",
        [
            ("point", "Where you tap above"),
            ("above", "Above the screen"),
            ("below", "Below the screen"),
            ("left", "Left of the screen"),
            ("right", "Right of the screen"),
            ("outside", "All around the screen"),
            ("scatter", "Scattered"),
            ("place", "In their place"),
            ("zoom", "Zoomed in"),
        ],
    ),
    (
        "order",
        "First to land",
        [
            ("near", "Nearest to the start"),
            ("far", "Farthest from the start"),
            ("middle", "Middle of the screen"),
            ("top", "Top of the screen"),
            ("bottom", "Bottom of the screen"),
            ("random", "Random"),
        ],
    ),
    (
        "path",
        "Flight path",
        [
            ("arc", "Curve"),
            ("spiral", "Spiral"),
            ("wave", "Wave"),
            ("bounce", "Bouncing ball"),
            ("glitch", "Glitch"),
        ],
    ),
    (
        "lockExit",
        "Lock screen leaves",
        [
            ("up", "Up"),
            ("down", "Down"),
            ("left", "Left"),
            ("right", "Right"),
            ("glide", "Up, wallpaper stays"),
            ("shrink", "Into the fingerprint"),
            ("swirl", "Swirl away"),
            ("fall", "Falls off"),
        ],
    ),
]
SLIDERS = [
    ("ms", "Length", 200, 3000, 50, lambda v: f"{v / 1000:.2f} s"),
    ("stagger", "One after another", 0, 1, 0.05, lambda v: f"{v:.0%}"),
    ("bounce", "Bounce", 0, 1, 0.05, lambda v: f"{v:.0%}"),
    ("arc", "Path strength", -1, 1, 0.05, lambda v: f"{v:+.0%}"),
    ("spin", "Spin", -720, 720, 10, lambda v: f"{v:+.0f}°"),
    ("flip", "Flip over", -1080, 1080, 30, lambda v: f"{v:+.0f}°"),
    ("size", "Starting size", 0, 4, 0.05, lambda v: f"{v:.0%}"),
]
SWITCHES = [("widgetsDrop", "Clock and widgets drop from the top"), ("fade", "Fade in")]


def paint(c, w, s, ms):
    """The preview, [ms] after the unlock."""

    def box(x, y, w, h, r):
        c.new_sub_path()
        c.arc(x + w - r, y + r, r, -math.pi / 2, 0)
        c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
        c.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
        c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
        c.close_path()

    def clock(size, x, y):
        text = time.strftime("%H:%M")
        c.set_font_size(size)
        e = c.text_extents(text)
        c.move_to(x - e.width / 2 - e.x_bearing, y)
        c.show_text(text)

    c.scale(w / W, w / W)
    box(0, 0, W, H, 40)
    c.clip()
    c.set_source_rgb(0.1, 0.11, 0.2)
    c.paint()
    c.set_source_rgba(0.35, 0.3, 0.7, 0.35)
    c.arc(330, 260, 330, 0, 7)
    c.fill()
    c.set_source_rgba(0.1, 0.45, 0.6, 0.3)
    c.arc(60, 820, 300, 0, 7)
    c.fill()
    for cx, cy, tw, th, color in TILES:
        q = pose(s, min(1, max(0, ms / s["ms"])), color is None, cx, cy, tw, th)
        if not q or not q[2] or not q[4]:
            continue
        c.save()
        c.translate(cx + q[0], cy + q[1])
        c.rotate(q[3])
        c.scale(q[2] * q[5], q[2])
        if color:
            box(-30, -40, 60, 60, 17)
            c.set_source_rgba(*color, q[4])
            c.fill()
            box(-24, 30, 48, 8, 4)
            c.set_source_rgba(1, 1, 1, 0.7 * q[4])
            c.fill()
        else:
            c.set_source_rgba(1, 1, 1, q[4])
            clock(96, 0, 30)
        c.restore()
    out, leave = 1 - (1 - min(1, max(0, ms / 400))) ** 3, s["lockExit"]
    if out < 1:
        c.save()
        if leave == "glide":
            c.set_source_rgba(0.05, 0.05, 0.09, 1 - out)
            c.paint()
        x, y = {
            "down": (0, out),
            "left": (-out, 0),
            "right": (out, 0),
            "shrink": (0, 0),
            "swirl": (0, 0),
            "fall": (0, 1.3 * out * out),
        }.get(leave, (0, -out))
        c.translate(x * W, y * H)
        px, py, turn, k = {
            "shrink": (W / 2, 0.891 * H, 0, 1 - out),
            "swirl": (W / 2, H / 2, 6 * out, 1 - out),
            "fall": (0, H, 0.5 * out, 1),
        }.get(leave, (0, 0, 0, 1))
        c.translate(px, py)
        c.rotate(turn)
        c.scale(k, k)
        c.translate(-px, -py)
        if leave != "glide":
            c.rectangle(0, 0, W, H)
            c.set_source_rgb(0.05, 0.05, 0.09)
            c.fill()
        c.set_source_rgb(1, 1, 1)
        clock(110, W / 2, 250)
        c.new_path()
        c.arc(W / 2, 0.891 * H, 34, 0, 7)
        c.set_source_rgba(1, 1, 1, 0.25)
        c.fill()
        c.restore()
    if s["start"] == "point":
        c.set_source_rgba(1, 1, 1, 0.8)
        c.set_line_width(4)
        c.arc(s["x"] * W, s["y"] * H, 14, 0, 7)
        c.stroke()


def slider(title, lo, hi, step, show, start, changed):
    value = Gtk.Label(label=show(start), css_classes=["dim-label", "numeric"])
    head = Gtk.Box(margin_start=12, margin_end=12, margin_top=10)
    head.append(Gtk.Label(label=title, xalign=0, hexpand=True))
    head.append(value)
    scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, lo, hi, step)
    scale.set_draw_value(False)
    scale.set_margin_bottom(4)
    scale.set_value(start)
    scale.update_property([Gtk.AccessibleProperty.LABEL], [title])
    if lo < 0:
        scale.add_mark(0, Gtk.PositionType.BOTTOM, None)
    scale.connect(
        "value-changed",
        lambda w: (
            value.set_label(show(w.get_value())),
            changed(round(round(w.get_value() / step) * step, 4)),
        ),
    )
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    box.append(head)
    box.append(scale)
    return Gtk.ListBoxRow(child=box, activatable=False, focusable=False), scale


def rgba(c):
    v = Gdk.RGBA()
    v.parse(c)
    return v


def hexed(v):
    return "#%02x%02x%02x" % tuple(round(x * 255) for x in (v.red, v.green, v.blue))


class App(Adw.Application):
    def __init__(self):
        super().__init__(application_id="org.themeengine.Studio")

    def read_clock(self):
        d = load(CLOCK_FILE)
        if "material" not in d and d.get("glass") is False:
            d["material"] = "solid"
        return clean(d, CLOCK)

    def do_activate(self):
        try:
            self.build()
        except Exception:  # GTK would go on without a window
            import traceback

            traceback.print_exc()
            os._exit(1)

    def build(self):
        if self.get_active_window():
            return self.get_active_window().present()
        Adw.StyleManager.get_default().set_color_scheme(Adw.ColorScheme.PREFER_DARK)
        self.s, self.saved, self.shade = read()
        self.clock = self.read_clock()
        self.isle = clean(load(ISLAND_FILE), ISLAND)
        self.busy = False
        self.t0 = time.monotonic()
        win = Adw.ApplicationWindow(
            application=self,
            title="Theme Studio",
            default_width=432,
            default_height=900,
        )
        bar = Adw.HeaderBar()
        self.look, self.icon = (
            clean(load(LOOK_FILE), LOOK),
            clean(load(ICONS_FILE), ICON),
        )
        self.themes = load(THEMES_FILE)
        self.job = None
        self.again = False
        self.timer = 0
        self.made = lambda: None
        for icon, tip, call, attr in (
            ("user-trash-symbolic", "Delete this animation", self.delete, "trash"),
            ("document-save-symbolic", "Save as…", self.save_as, "keep"),
        ):
            b = Gtk.Button(icon_name=icon, tooltip_text=tip)
            b.connect("clicked", call)
            setattr(self, attr, b)
            bar.pack_end(b)
        self.area = Gtk.DrawingArea(
            content_width=180,
            content_height=400,
            halign=Gtk.Align.CENTER,
            margin_top=6,
            margin_bottom=6,
        )
        self.area.set_draw_func(self.draw)
        self.area.add_tick_callback(lambda a, c: a.queue_draw() or True)
        drag = Gtk.GestureDrag()
        drag.connect("drag-begin", lambda g, x, y: self.aim(x, y))
        drag.connect(
            "drag-update",
            lambda g, dx, dy: self.aim(
                g.get_start_point()[1] + dx, g.get_start_point()[2] + dy
            ),
        )
        self.area.add_controller(drag)
        self.names = Gtk.Box(
            spacing=8, margin_start=12, margin_end=12, margin_top=6, margin_bottom=10
        )
        strip = Gtk.ScrolledWindow(
            vscrollbar_policy=Gtk.PolicyType.NEVER,
            hscrollbar_policy=Gtk.PolicyType.EXTERNAL,
            child=self.names,
        )
        self.rows = {}
        pick, tune = Adw.PreferencesGroup(), Adw.PreferencesGroup()
        for key, title, options in CHOICES:
            r = Adw.ComboRow(
                title=title, model=Gtk.StringList.new([n for _, n in options])
            )
            r.keys = [k for k, _ in options]
            r.connect(
                "notify::selected",
                lambda r, _, key=key: self.change(key, r.keys[r.get_selected()]),
            )
            pick.add(r)
            self.rows[key] = r
        for key, title in SWITCHES:
            r = Adw.SwitchRow(title=title)
            r.connect(
                "notify::active", lambda r, _, key=key: self.change(key, r.get_active())
            )
            pick.add(r)
            self.rows[key] = r
        r = Adw.SwitchRow(
            title="Play when notifications open",
            subtitle="Icons fly off, and back in as the panel closes",
            active=self.shade,
        )

        def follow(r, _):
            self.shade = r.get_active()
            self.write()

        r.connect("notify::active", follow)
        pick.add(r)
        for key, title, lo, hi, step, show in SLIDERS:
            row, self.rows[key] = slider(
                title,
                lo,
                hi,
                step,
                show,
                self.s[key],
                lambda v, key=key: self.change(key, v),
            )
            tune.add(row)
        page = Adw.PreferencesPage()
        page.add(pick)
        page.add(tune)
        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        for w in (self.area, strip, page):
            body.append(w)
        page.set_vexpand(True)
        self.nav = Adw.NavigationView()
        pages = {}

        def add(tag, title, body, head=None):
            body.set_margin_bottom(
                28
            )  # Denial's gesture bar lies over the window's last pixels
            view = Adw.ToolbarView(content=body)
            view.add_top_bar(head or Adw.HeaderBar())
            self.nav.add(Adw.NavigationPage(child=view, title=title, tag=tag))

        self.home = Adw.PreferencesPage()
        add("home", "Theme Studio", self.home)
        self.start_page()
        for tag, title, build in (
            ("icons", "Icons", self.icons_page),
            ("finger", "Fingerprint", self.finger_page),
            ("battery", "Battery", self.battery_page),
            ("colour", "Colours", self.colour_page),
            ("clock", "Lock screen clock", self.clock_page),
            ("wall", "Wallpaper and depth", self.wallpaper_page),
            ("music", "Music visualizer", self.music_page),
            ("island", "Dynamic island", self.island_page),
            ("apps", "Apps opening and closing", self.apps_page),
            ("shell", "System look and motion", self.shell_page),
        ):
            add(tag, title, build())
        add("move", "Unlock animation", body, bar)
        head = Adw.HeaderBar()
        b = Gtk.Button(label="Save", css_classes=["suggested-action"])
        b.connect("clicked", lambda _: self.cut_save())
        head.pack_end(b)
        add("cutout", "Select the figure", self.cutout_page(), head)

        def shown(n, _):  # they may have changed meanwhile
            tag = n.get_visible_page() and n.get_visible_page().get_tag()
            if tag == "clock":
                self.find_wallpaper()
            elif tag == "wall":
                self.list_walls()

        self.nav.connect("notify::visible-page", shown)
        self.toast = Adw.ToastOverlay(child=self.nav)
        win.set_content(self.toast)
        self.show()
        win.present()

    # --- pages
    def start_page(self):
        g = Adw.PreferencesGroup(
            title="Themes",
            description="One tap for icons, colours, fingerprint, battery and more",
        )
        self.theme_box = Gtk.FlowBox(
            selection_mode=Gtk.SelectionMode.NONE,
            max_children_per_line=3,
            column_spacing=6,
            row_spacing=6,
            homogeneous=True,
        )
        g.add(self.theme_box)
        b = Gtk.Button(
            icon_name="document-save-symbolic",
            tooltip_text="Save the current look as a theme",
            valign=Gtk.Align.CENTER,
            css_classes=["flat"],
        )
        b.connect("clicked", self.save_theme)
        g.set_header_suffix(b)
        self.home.add(g)
        self.list_themes()
        g = Adw.PreferencesGroup()
        for tag, title, sub, icon in (
            (
                "wall",
                "Wallpaper and depth",
                "Videos, GIFs, and what stands before the clock",
                "preferences-desktop-wallpaper-symbolic",
            ),
            (
                "icons",
                "Icons",
                "Icon packs, shapes and colours",
                "view-app-grid-symbolic",
            ),
            (
                "colour",
                "Colours",
                "One accent for the system and its apps",
                "color-select-symbolic",
            ),
            (
                "finger",
                "Fingerprint",
                "Animations, pictures and GIFs",
                "auth-fingerprint-symbolic",
            ),
            ("battery", "Battery", "Twelve indicators", "battery-good-symbolic"),
            (
                "music",
                "Music visualizer",
                "Moves on the lock screen while music plays",
                "audio-x-generic-symbolic",
            ),
            (
                "move",
                "Unlock animation",
                "How the home screen flies in",
                "media-playback-start-symbolic",
            ),
            (
                "apps",
                "Apps opening and closing",
                "Corners, speed, bounce and direction",
                "view-fullscreen-symbolic",
            ),
            (
                "shell",
                "System look and motion",
                "Animation speed, roundness, glass, labels",
                "preferences-desktop-appearance-symbolic",
            ),
            (
                "clock",
                "Lock screen clock",
                "Fonts, glass, glow, colours, place and size",
                "preferences-system-time-symbolic",
            ),
            (
                "island",
                "Dynamic island",
                "Music, notifications, sounds",
                "audio-x-generic-symbolic",
            ),
        ):
            r = Adw.ActionRow(title=title, subtitle=sub, activatable=True)
            r.add_prefix(Gtk.Image(icon_name=icon))
            r.add_suffix(Gtk.Image(icon_name="go-next-symbolic"))
            r.connect("activated", lambda r, tag=tag: self.nav.push_by_tag(tag))
            g.add(r)
        self.home.add(g)

    def combo(self, group, title, options, now, changed, sub=""):
        r = Adw.ComboRow(
            title=title, subtitle=sub, model=Gtk.StringList.new([n for _, n in options])
        )
        r.keys = [k for k, _ in options]
        r.set_selected(r.keys.index(now) if now in r.keys else 0)
        r.connect("notify::selected", lambda r, _: changed(r.keys[r.get_selected()]))
        group.add(r)
        return r

    def chips(self, options, now, picked, picture=None):
        """A wrapping row of buttons, one of them on."""
        box = Gtk.FlowBox(
            selection_mode=Gtk.SelectionMode.NONE,
            max_children_per_line=5 if picture else 4,
            column_spacing=4,
            row_spacing=4,
        )
        buttons = {}

        def mark(k):
            for n, b in buttons.items():
                (b.add_css_class if n == k else b.remove_css_class)("suggested-action")

        for k, name in options:
            p = picture and picture(k)
            b = Gtk.Button(tooltip_text=name) if p else Gtk.Button(label=name)
            if p:
                i = Gtk.Image.new_from_file(p)
                i.set_pixel_size(40)
                b.set_child(i)
                b.update_property([Gtk.AccessibleProperty.LABEL], [name])
            b.connect("clicked", lambda b, k=k: picked(k))
            box.append(b)
            buttons[k] = b
        mark(now)
        box.mark = mark
        return box

    def colour_row(self, group, title, options, now, changed):
        """Named colours, or one's own."""
        own = now if now.startswith("#") else "#d0bcff"
        button = Gtk.ColorDialogButton(
            dialog=Gtk.ColorDialog(with_alpha=False),
            rgba=rgba(own),
            valign=Gtk.Align.CENTER,
        )

        def pick(k):
            button.set_visible(k == "own")
            changed(hexed(button.get_rgba()) if k == "own" else k)

        r = self.combo(
            group,
            title,
            [*options, ("own", "My colour")],
            "own" if now.startswith("#") else now,
            pick,
        )
        r.add_suffix(button)
        button.set_visible(now.startswith("#"))
        button.connect(
            "notify::rgba",
            lambda b, _: b.get_visible() and changed(hexed(b.get_rgba())),
        )
        self.last_ink = button
        return r

    def choose_file(self, title, name, patterns, done):
        kinds = Gtk.FileFilter(name=name)
        for p in patterns:
            kinds.add_pattern(p)
            kinds.add_pattern(p.upper())
        d = Gtk.FileDialog(title=title, default_filter=kinds)

        def finish(d, result):
            try:
                path = d.open_finish(result).get_path()
            except GLib.Error:
                return
            try:
                done(path)
            except OSError as e:
                self.toast.add_toast(Adw.Toast(title=str(e)))

        d.open(self.get_active_window(), None, finish)

    def set_look(self, **new):
        self.look |= new
        save(
            LOOK_FILE, load(LOOK_FILE) | self.look
        )  # theme_icons.py keeps its count in there

    def finger_page(self):
        page = Adw.PreferencesPage()
        g = Adw.PreferencesGroup(
            title="Style",
            description="Every change is played on the sensor, over this window",
        )

        def picked(k):
            if k != "image":
                self.set_look(mark=k)
                return chips.mark(k)

            def use(path):
                for old in glob.glob(os.path.join(CONFIG, "fingerprint-mark-*")):
                    os.remove(old)
                to = os.path.join(
                    CONFIG,
                    f"fingerprint-mark-{int(time.time())}{os.path.splitext(path)[1].lower()}",
                )
                shutil.copyfile(path, to)
                self.set_look(mark="image", markFile=to)
                chips.mark("image")

            self.choose_file(
                "Picture for the fingerprint",
                "Pictures and GIFs",
                ("*.gif", "*.webp", "*.png", "*.jpg", "*.jpeg"),
                use,
            )

        chips = self.chips(MARKS, self.look["mark"], picked)
        g.add(chips)
        page.add(g)
        g = Adw.PreferencesGroup()
        self.combo(
            g, "Moves", WHEN, self.look["markWhen"], lambda k: self.set_look(markWhen=k)
        )
        self.colour_row(
            g,
            "Colour",
            [("white", "White"), ("accent", "System accent")],
            self.look["markColor"],
            lambda c: self.set_look(markColor=c),
        )
        g.add(
            slider(
                "Size",
                0.5,
                2.5,
                0.05,
                lambda v: f"{v:.0%}",
                self.look["markSize"],
                lambda v: self.set_look(markSize=float(v)),
            )[0]
        )
        page.add(g)
        g = Adw.PreferencesGroup()
        self.combo(
            g,
            "Effect after unlocking",
            EFFECTS,
            self.look["unlock"],
            lambda k: self.set_look(unlock=k),
            "Bursts out of the sensor",
        )
        page.add(g)
        return page

    # --- apps opening and closing; the shell follows the look file at once
    def apps_page(self):
        area = Gtk.DrawingArea(
            content_width=180,
            content_height=400,
            halign=Gtk.Align.CENTER,
            margin_top=6,
            margin_bottom=6,
        )
        born = time.monotonic()

        def draw(a, c, w, h):
            s = self.look
            one, two = s["openMs"] / 1000 * 1.6 + 0.5, s["closeMs"] / 1000 * 1.6 + 0.5
            t = (time.monotonic() - born) % (one + two)
            back = t > one
            x, y, aw, ah, _ = app_pose(s, t - one if back else t, back)

            def box(x, y, w, h, r):
                r = max(0, min(r, w / 2, h / 2))
                c.new_sub_path()
                [
                    c.arc(px, py, r, q, q + math.pi / 2)
                    for px, py, q in (
                        (x + w - r, y + r, -math.pi / 2),
                        (x + w - r, y + h - r, 0),
                        (x + r, y + h - r, math.pi / 2),
                        (x + r, y + r, math.pi),
                    )
                ]
                c.close_path()

            c.scale(w / W, w / W)
            box(0, 0, W, H, s["screenRadius"])
            c.clip()
            c.set_source_rgb(0.13, 0.16, 0.34)
            c.paint()
            for cx, cy, _, _, color in TILES:
                if color and not (
                    s["appFrom"] == "icon" and (cx, cy) == (164.0, 608.0)
                ):
                    box(cx - 30, cy - 30, 60, 60, 17)
                    c.set_source_rgb(*color)
                    c.fill()
            grown = min(1, max(0, (aw - app_ends(s)[0][2]) / (W - app_ends(s)[0][2])))
            alpha = 1 if s["appFrom"] == "icon" else min(1, grown / 0.3)
            if aw <= 0 or ah <= 0:
                return
            box(x - aw / 2, y - ah / 2, aw, ah, app_radius(s, aw))
            c.set_source_rgba(0.96, 0.96, 0.98, alpha)
            c.fill_preserve()
            c.clip()
            k = aw / W
            c.translate(x - aw / 2, y - ah / 2)
            c.scale(k, k)
            for i in range(9):
                box(28, 110 + 92 * i, 376, 70, 18)
                c.set_source_rgba(0.45, 0.5, 0.95, (0.75 if i == 0 else 0.22) * alpha)
                c.fill()

        area.set_draw_func(draw)
        area.add_tick_callback(lambda a, _: a.queue_draw() or True)
        page = Adw.PreferencesPage(vexpand=True)
        g = Adw.PreferencesGroup(title="Style")
        scales = {}
        busy = [False]
        style = lambda s: next(
            (
                n
                for n, a in APPS.items()
                if all(s[k] == (LOOK | a)[k] for k in APP_KEYS)
            ),
            None,
        )

        def put(k, v):
            if not busy[0] and self.look[k] != v:
                self.set_look(**{k: v})
                chips.mark(style(self.look))

        def picked(n):
            self.set_look(**{k: (LOOK | APPS[n])[k] for k in APP_KEYS})
            busy[0] = True
            for k, w in scales.items():
                w.set_value(self.look[k])
            origin.set_selected(origin.keys.index(self.look["appFrom"]))
            busy[0] = False
            chips.mark(n)

        chips = self.chips([(n, n) for n in APPS], style(self.look), picked)
        g.add(chips)
        page.add(g)
        g = Adw.PreferencesGroup()
        origin = self.combo(
            g,
            "Apps come from",
            [
                ("icon", "Their icon"),
                ("middle", "The middle of the screen"),
                ("below", "Below the screen"),
            ],
            self.look["appFrom"],
            lambda k: put("appFrom", k),
        )
        ms = lambda v: f"{v / 1000:.2f} s"
        for k, title, lo, hi, step, show, whole in (
            (
                "cardRadius",
                "Corners in flight and in recents",
                0,
                90,
                1,
                lambda v: f"{v:.0f}",
                True,
            ),
            ("openMs", "Opening takes", 150, 1200, 10, ms, True),
            ("closeMs", "Closing takes", 150, 1200, 10, ms, True),
            ("bounce", "Bounce", 0, 0.5, 0.01, lambda v: f"{v:.0%}", False),
        ):
            row, scales[k] = slider(
                title,
                lo,
                hi,
                step,
                show,
                self.look[k],
                lambda v, k=k, whole=whole: put(k, int(v) if whole else float(v)),
            )
            g.add(row)
        page.add(g)
        g = Adw.PreferencesGroup(
            description="An app reaches these corners as it fills the screen. Set them to match the glass of the phone."
        )
        g.add(
            slider(
                "The phone's own corners",
                0,
                60,
                1,
                lambda v: f"{v:.0f}",
                self.look["screenRadius"],
                lambda v: put("screenRadius", int(v)),
            )[0]
        )
        page.add(g)
        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        body.append(area)
        body.append(page)
        return body

    # --- Denial's own settings, in the same file its Settings app writes
    def shell_page(self):
        page = Adw.PreferencesPage()
        now = load(SETTINGS_FILE)
        part = lambda d, n: (
            d.setdefault("appearance", {}).setdefault("glass", {})
            if n == "glass"
            else d.setdefault(n, {})
        )
        self.waiting = {}

        def put(n, k, v):
            self.waiting[n, k] = v
            if getattr(self, "later", 0):
                GLib.source_remove(self.later)

            def write():
                self.later = 0
                d = load(SETTINGS_FILE)
                if not d:
                    self.toast.add_toast(
                        Adw.Toast(title="The shell has no settings file yet")
                    )
                    return False
                for (n, k), v in self.waiting.items():
                    part(d, n)[k] = v
                self.waiting = {}
                save(SETTINGS_FILE, d)
                return False

            self.later = GLib.timeout_add(250, write)  # one write for a whole drag

        for title, rows in SHELL:
            g = Adw.PreferencesGroup(title=title)
            page.add(g)
            for n, k, name, kind, default in rows:
                v = part(now, n).get(k, default)
                if kind is None:
                    r = Adw.SwitchRow(title=name, active=v is True)
                    r.connect(
                        "notify::active",
                        lambda r, _, n=n, k=k: put(n, k, r.get_active()),
                    )
                    g.add(r)
                elif isinstance(kind, list):
                    self.combo(g, name, kind, v, lambda v, n=n, k=k: put(n, k, v))
                else:
                    g.add(
                        slider(
                            name,
                            *kind,
                            v if isinstance(v, (int, float)) else default,
                            lambda v, n=n, k=k: put(n, k, float(v)),
                        )[0]
                    )
        return page

    def battery_page(self):
        page = Adw.PreferencesPage()
        g = Adw.PreferencesGroup(
            title="Style", description="Look at the status bar: it changes at once"
        )

        def picked(k):
            self.set_look(battery=k)
            chips.mark(k)

        chips = self.chips(BATTERIES, self.look["battery"], picked)
        g.add(chips)
        page.add(g)
        g = Adw.PreferencesGroup()
        r = Adw.SwitchRow(
            title="Percentage next to it",
            subtitle="Number, Ring and Text only show it themselves",
            active=self.look["batteryPercent"],
        )
        r.connect(
            "notify::active", lambda r, _: self.set_look(batteryPercent=r.get_active())
        )
        g.add(r)
        self.colour_row(
            g,
            "Colour",
            [
                ("auto", "Like the text"),
                ("accent", "System accent"),
                ("level", "Red to green"),
            ],
            self.look["batteryColor"],
            lambda c: self.set_look(batteryColor=c),
        )
        page.add(g)
        return page

    def colour_page(self):
        page = Adw.PreferencesPage()
        g = Adw.PreferencesGroup(
            title="Accent",
            description="Used by the shell, Linux apps, Android apps and themed icons",
        )
        now = load(SETTINGS_FILE).get("appearance", {})
        own = "#%06x" % (now.get("customAccentColor", 0xD0BCFF) & 0xFFFFFF)
        r = Adw.SwitchRow(
            title="From the wallpaper", active=now.get("accentSource") == "wallpaper"
        )
        g.add(r)
        page.add(g)
        box = Gtk.FlowBox(
            selection_mode=Gtk.SelectionMode.NONE,
            max_children_per_line=6,
            column_spacing=6,
            row_spacing=6,
            margin_top=12,
        )
        button = Gtk.ColorDialogButton(
            dialog=Gtk.ColorDialog(with_alpha=False), rgba=rgba(own)
        )
        for c in ACCENTS:
            b = Gtk.Button(
                css_classes=["circular", "flat"],
                tooltip_text=c,
                halign=Gtk.Align.CENTER,
            )
            a = Gtk.DrawingArea(content_width=30, content_height=30)
            a.set_draw_func(
                lambda a, cr, w, h, c=rgba(c): (
                    cr.set_source_rgb(c.red, c.green, c.blue),
                    cr.arc(w / 2, h / 2, w / 2, 0, 7),
                    cr.fill(),
                )
            )
            b.set_child(a)
            b.connect("clicked", lambda b, c=c: button.set_rgba(rgba(c)))
            box.append(b)

        def follow(r, _):
            self.set_accent("wallpaper" if r.get_active() else hexed(button.get_rgba()))

        def mine(b, _):
            r.set_active(False)
            self.set_accent(hexed(b.get_rgba()))

        r.connect("notify::active", follow)
        button.connect("notify::rgba", mine)
        g = Adw.PreferencesGroup(title="Or your own")
        g.add(box)
        row = Adw.ActionRow(title="Any colour")
        button.set_valign(Gtk.Align.CENTER)
        row.add_suffix(button)
        g.add(row)
        page.add(g)
        return page

    def set_accent(self, c):
        d = load(SETTINGS_FILE)
        if not d:
            return self.toast.add_toast(
                Adw.Toast(title="The shell has no settings file yet")
            )  # never write one without the rest of it
        a = d.setdefault("appearance", {})
        a["accentSource"] = "wallpaper" if c == "wallpaper" else "custom"
        if c != "wallpaper":
            a["customAccentColor"] = 0xFF000000 | int(c[1:], 16)
        save(SETTINGS_FILE, d)
        self.watch()  # icons and KDE apps follow through theme_icons.py

    def watch(self):
        if subprocess.run(
            ["pgrep", "-f", "theme_icons.py watch"], capture_output=True
        ).returncode:
            subprocess.Popen(
                ["theme_icons.py", "watch"],
                start_new_session=True,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

    # --- icons
    def icons_page(self):
        page = Adw.PreferencesPage()
        g = Adw.PreferencesGroup()
        on = Adw.SwitchRow(
            title="Change the icons",
            subtitle="Off puts the original ones back",
            active=self.icon["on"],
        )
        g.add(on)
        self.sample = Gtk.FlowBox(
            selection_mode=Gtk.SelectionMode.NONE,
            max_children_per_line=6,
            min_children_per_line=6,
            column_spacing=6,
            row_spacing=6,
            margin_top=12,
        )
        self.wait = Gtk.Label(css_classes=["dim-label"], margin_top=6)
        g.add(self.sample)
        g.add(self.wait)
        page.add(g)
        rest = []

        def change(**new):
            self.icon |= new
            self.draw_icons()

        on.connect("notify::active", lambda r, _: change(on=r.get_active()))
        g = Adw.PreferencesGroup(title="Shape")

        def shaped(k):
            if k != "custom":
                change(shape=k)
                return shapes.mark(k)

            def use(path):
                to = os.path.join(
                    CONFIG, "icon-shape" + os.path.splitext(path)[1].lower()
                )
                shutil.copyfile(path, to)
                change(shape="custom", shapeFile=to)
                shapes.mark("custom")

            self.choose_file(
                "Shape: a picture with a see-through background",
                "Pictures",
                ("*.png", "*.svg", "*.webp"),
                use,
            )

        def picture(k):
            p = f"{SHAPE_PICTURES}/{k}.png"
            return p if os.path.exists(p) else None

        shapes = self.chips(SHAPES, self.icon["shape"], shaped, picture)
        g.add(shapes)
        page.add(g)
        rest.append(g)
        g = Adw.PreferencesGroup(title="Colours")

        def coloured(k):
            change(color=k)
            colours.mark(k)
            mine.set_visible(k == "custom")

        colours = self.chips(COLOURS, self.icon["color"], coloured)
        g.add(colours)
        mine = Adw.ActionRow(
            title="Picture and background", visible=self.icon["color"] == "custom"
        )
        for key, tip in (("fg", "Picture"), ("bg", "Background")):
            b = Gtk.ColorDialogButton(
                dialog=Gtk.ColorDialog(with_alpha=False),
                rgba=rgba(self.icon[key]),
                valign=Gtk.Align.CENTER,
                tooltip_text=tip,
            )
            b.connect(
                "notify::rgba",
                lambda b, _, key=key: change(**{key: hexed(b.get_rgba())}),
            )
            mine.add_suffix(b)
        g.add(mine)
        g.add(
            slider(
                "Size of the picture",
                0.5,
                1.4,
                0.05,
                lambda v: f"{v:.0%}",
                self.icon["scale"],
                lambda v: change(scale=float(v)),
            )[0]
        )
        page.add(g)
        rest.append(g)
        g = Adw.PreferencesGroup(
            title="Icon pack",
            description="Linux icon themes and Android icon packs. Packs you install as an Android app show up here too.",
        )
        page.add(g)
        rest.append(g)
        rows = []

        def fill():
            for r in rows:
                g.remove(r)
            rows.clear()
            try:
                packs = json.loads(
                    subprocess.run(
                        ["theme_icons.py", "packs"],
                        capture_output=True,
                        text=True,
                        timeout=60,
                    ).stdout
                )
            except (OSError, ValueError, subprocess.SubprocessError):
                packs = {}
            first = None
            for key, name in {"": "None", **packs}.items():
                c = Gtk.CheckButton(
                    active=key == self.icon["pack"],
                    valign=Gtk.Align.CENTER,
                    group=first,
                )
                first = first or c
                r = Adw.ActionRow(
                    title=GLib.markup_escape_text(name),
                    subtitle={"l": "Linux", "a": "Android"}.get(
                        key[:1], "Each app keeps its own icon"
                    ),
                    activatable_widget=c,
                )
                r.add_prefix(c)
                c.connect(
                    "toggled",
                    lambda c, key=key: (
                        c.get_active() and self.icon["pack"] != key and change(pack=key)
                    ),
                )
                g.add(r)
                rows.append(r)
            for key, name in (
                ("papirus", "Papirus"),
                ("website.leifs.delta.foss", "Delta"),
                ("com.donnnno.arcticons", "Arcticons"),
                ("app.lawnchair.lawnicons", "Lawnicons"),
            ):
                if (
                    "android:" + key in packs
                    or key == "papirus"
                    and "linux:Papirus" in packs
                ):
                    continue
                r = Adw.ActionRow(title=name, subtitle="Free, not downloaded yet")
                b = Gtk.Button(
                    icon_name="folder-download-symbolic",
                    tooltip_text=f"Download {name}",
                    valign=Gtk.Align.CENTER,
                    css_classes=["flat"],
                )
                r.add_suffix(b)
                g.add(r)
                rows.append(r)

                def fetch(b, key=key, name=name):
                    b.set_sensitive(False)
                    b.set_icon_name("content-loading-symbolic")

                    def done(p, res):
                        ok = p.wait_finish(res) and p.get_successful()
                        self.toast.add_toast(
                            Adw.Toast(
                                title=f"{name} is ready"
                                if ok
                                else f"{name} could not be downloaded"
                            )
                        )
                        fill()

                    Gio.Subprocess.new(
                        ["theme_icons.py", "get", key], Gio.SubprocessFlags.NONE
                    ).wait_async(None, done)

                b.connect("clicked", fetch)
            r = Adw.ActionRow(
                title="Open an icon pack file…", subtitle=".apk", activatable=True
            )

            def use(path):
                d = os.path.join(
                    os.environ.get("XDG_DATA_HOME")
                    or os.path.expanduser("~/.local/share"),
                    "icon-packs",
                )
                os.makedirs(d, exist_ok=True)
                shutil.copy(path, d)
                fill()

            r.connect(
                "activated",
                lambda r: self.choose_file(
                    "Icon pack", "Android apps", ("*.apk",), use
                ),
            )
            g.add(r)
            rows.append(r)

        fill()
        for r in rest:
            on.bind_property("active", r, "sensitive", 2)
        self.show_icons()
        return page

    def draw_icons(self):
        save(ICONS_FILE, self.icon)
        if self.timer:
            GLib.source_remove(self.timer)

        def go():
            self.timer = 0
            if self.job:
                self.again = True
                return False

            def done(p, res):
                p.wait_finish(res)
                self.job = None
                if self.again:
                    self.again = False
                    self.draw_icons()
                else:
                    self.show_icons()

            self.wait.set_label("Drawing the icons…")
            try:
                self.job = Gio.Subprocess.new(
                    ["theme_icons.py", "apply"], Gio.SubprocessFlags.NONE
                )
                self.job.wait_async(None, done)
            except GLib.Error as e:
                self.wait.set_label(e.message)
            return False

        self.timer = GLib.timeout_add(500, go)

    def show_icons(self):
        while c := self.sample.get_first_child():
            self.sample.remove(c)
        base = os.path.join(
            os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"),
            "icons/hicolor",
        )
        made = load(os.path.join(CONFIG, "icons-made.json")).get("files", [])
        for f in sorted(made, key=lambda f: "droidloom-" not in f)[:12]:
            try:
                i = Gtk.Image.new_from_paintable(
                    Gdk.Texture.new_from_filename(os.path.join(base, f))
                )
            except GLib.Error:
                continue
            i.set_pixel_size(44)
            self.sample.append(i)
        self.wait.set_label(f"{len(made)} icons" if made else "")
        self.watch() if made else None

    # --- whole themes
    def list_themes(self):
        while c := self.theme_box.get_first_child():
            self.theme_box.remove(c)
        for name, t in (*THEMES.items(), *self.themes.items()):
            b = Gtk.Button(label=name, css_classes=["pill"])
            b.get_child().set_ellipsize(Pango.EllipsizeMode.END)
            b.connect("clicked", lambda b, n=name, t=t: self.wear(n, t))
            self.theme_box.append(b)

    def wear(self, name, t):
        self.look = clean(t.get("look"), LOOK) | {
            "screenRadius": self.look["screenRadius"]
        }
        self.set_look()
        self.icon = clean(t.get("icons"), ICON)
        self.draw_icons()
        if "clock" in t:
            self.clock = clean(t["clock"], CLOCK)
            save(CLOCK_FILE, self.clock)
        if a := t.get("animation"):
            self.s = dict(PRESETS[a] if isinstance(a, str) else clean(a, DEFAULT))
            self.write()
        if "accent" in t:
            self.set_accent(t["accent"])
        self.toast.add_toast(Adw.Toast(title=f"{name} is on"))
        self.rebuild()

    def rebuild(self):
        """The pages show what was just put on."""
        for tag, build in (
            ("icons", self.icons_page),
            ("finger", self.finger_page),
            ("battery", self.battery_page),
            ("colour", self.colour_page),
            ("clock", self.clock_page),
            ("apps", self.apps_page),
            ("shell", self.shell_page),
        ):
            body = build()
            body.set_margin_bottom(28)
            self.nav.find_page(tag).get_child().set_content(body)
        self.show()

    def save_theme(self, _):
        entry = Gtk.Entry(
            placeholder_text="Name", activates_default=True, max_length=20
        )
        d = Adw.AlertDialog(heading="Save the current look", extra_child=entry)
        d.add_response("no", "Cancel")
        d.add_response("ok", "Save")
        d.set_default_response("ok")
        d.set_close_response("no")
        d.set_response_appearance("ok", Adw.ResponseAppearance.SUGGESTED)

        def done(d, r):
            n = entry.get_text().strip()
            if r != "ok" or not n:
                return
            if n in THEMES:
                return self.toast.add_toast(
                    Adw.Toast(title="A theme already has that name")
                )
            a = load(SETTINGS_FILE).get("appearance", {})
            accent = (
                "wallpaper"
                if a.get("accentSource") == "wallpaper"
                else "#%06x" % (a.get("customAccentColor", 0xD0BCFF) & 0xFFFFFF)
            )
            self.themes[n] = dict(
                look=self.look,
                icons=self.icon,
                clock=self.clock,
                animation=self.s,
                accent=accent,
            )
            save(THEMES_FILE, self.themes)
            self.list_themes()

        d.connect("response", done)
        d.present(self.get_active_window())
        entry.grab_focus()

    def write(self):
        save(FILE, {"active": self.s, "saved": self.saved, "shade": self.shade})

    # --- the clock tab
    def clock_page(self):
        self.picture = self.cut = None
        self.box = (0, 0, W, H)
        page = Adw.PreferencesPage(vexpand=True)
        rows, scales, busy = [], {}, [False]
        self.face = Gtk.DrawingArea(
            content_width=180,
            content_height=400,
            halign=Gtk.Align.CENTER,
            margin_top=6,
            margin_bottom=6,
        )
        self.face.set_draw_func(self.draw_clock)
        style = lambda: next(
            (
                n
                for n, f in FACES.items()
                if all(self.clock[k] == (CLOCK | f)[k] for k in FACE_KEYS)
            ),
            None,
        )

        def put(k, v):
            if not busy[0] and self.clock[k] != v:
                self.set_clock(k, v)
                chips.mark(style())

        def follow():
            """The controls show what is set."""
            busy[0] = True
            for k, w in scales.items():
                v = self.clock[k]
                if isinstance(w, Adw.ComboRow):
                    w.set_selected(w.keys.index(v) if v in w.keys else 0)
                elif isinstance(w, Adw.SwitchRow):
                    w.set_active(v)
                else:
                    w.set_value(v)
            busy[0] = False
            chips.mark(style())

        def picked(n):
            self.clock |= {k: (CLOCK | FACES[n])[k] for k in FACE_KEYS}
            save(CLOCK_FILE, self.clock)
            self.face.queue_draw()
            follow()

        # the clock follows the finger; its lower edge stretches it
        drag = Gtk.GestureDrag()
        held = {}

        def begin(g, x, y):
            k = self.face.get_width() / W
            bx, by, bw, bh = self.box
            held.clear()
            held.update(self.clock, edge=abs(y / k - by - bh) < 45, tall=bh)

        def move(g, dx, dy):
            if not self.clock["big"] or not held:
                return
            k = self.face.get_width() / W
            free = (W - 48) * (1 - held["width"])
            if held["edge"]:
                self.clock["height"] = round(
                    min(1, max(0, held["height"] + dy / k / 420)), 3
                )
            else:
                self.clock["top"] = round(
                    min(0.6, max(0.03, held["top"] + dy / k / H)), 3
                )
                self.clock["x"] = (
                    round(min(1, max(0, held["x"] + dx / k / free)), 3)
                    if free > 8
                    else held["x"]
                )
            self.face.queue_draw()

        def end(*_):
            if held and self.clock["big"]:
                save(CLOCK_FILE, self.clock)
                follow()

        drag.connect("drag-begin", begin)
        drag.connect("drag-update", move)
        drag.connect("drag-end", end)
        self.face.add_controller(drag)

        def switch(g, key, title, sub=""):
            r = Adw.SwitchRow(title=title, subtitle=sub, active=self.clock[key])
            r.connect("notify::active", lambda r, _: put(key, r.get_active()))
            g.add(r)
            scales[key] = r
            return r

        def slide(g, key, title, lo, hi, step, show):
            row, scales[key] = slider(
                title, lo, hi, step, show, self.clock[key], lambda v: put(key, float(v))
            )
            g.add(row)

        percent = lambda v: f"{v:.0%}"
        g = Adw.PreferencesGroup()
        big = switch(g, "big", "Own lock screen clock", "Off: the clock from Settings")
        page.add(g)

        def group(*a, **k):
            g = Adw.PreferencesGroup(*a, **k)
            rows.append(g)
            page.add(g)
            return g

        g = group(
            title="Style",
            description="Drag the clock in the picture to move it, pull its lower edge to stretch it",
        )
        chips = self.chips([(n, n) for n in FACES], style(), picked)
        g.add(chips)
        g = group(title="Digits")

        def font(k):
            if k != "own":
                return put("font", k)
            if busy[0]:
                return

            def use(path):
                folder = os.path.expanduser("~/.local/share/fonts")
                os.makedirs(folder, exist_ok=True)
                for old in glob.glob(os.path.join(folder, "theme-studio-clock-*")):
                    os.remove(old)
                to = os.path.join(
                    folder,
                    f"theme-studio-clock-{int(time.time())}{os.path.splitext(path)[1].lower()}",
                )
                shutil.copyfile(path, to)
                self.clock["fontFile"] = to
                self.clock["font"] = "own"
                save(CLOCK_FILE, self.clock)
                self.face.queue_draw()
                follow()

            self.choose_file("Font for the clock", "Fonts", ("*.ttf", "*.otf"), use)

        scales["font"] = self.combo(
            g,
            "Font",
            [(k, n) for k, n, _ in CLOCK_FONTS] + [("own", "My own font…")],
            self.clock["font"],
            font,
        )
        switch(g, "stacked", "Hours over minutes")
        switch(g, "colon", "Colon")
        for a in (
            ("height", "Stretch", 0, 1, 0.01, percent),
            ("width", "Width", 0.25, 1, 0.01, percent),
            ("weight", "Thickness", 1, 1000, 10, lambda v: f"{v / 10:.0f} %"),
        ):
            slide(g, *a)
        g = group(title="Material")
        scales["material"] = self.combo(
            g,
            "Made of",
            MATERIALS,
            self.clock["material"],
            lambda k: put("material", k),
        )
        plain = [("white", "White"), ("accent", "System accent")]
        self.colour_row(
            g, "Colour", plain, self.clock["color"], lambda c: put("color", c)
        )
        self.colour_row(
            g, "Second colour", plain, self.clock["color2"], lambda c: put("color2", c)
        )
        slide(g, "glow", "Contour glow", 0, 1, 0.05, percent)
        g = group(title="Place")
        slide(g, "top", "Height on the screen", 0.03, 0.6, 0.005, percent)
        slide(g, "x", "Left to right", 0, 1, 0.01, percent)
        g = group(title="Around it")
        switch(g, "depth", "Depth effect", "The figure stands in front of the clock")
        switch(
            g,
            "shrink",
            "Make room for notifications",
            "The clock gets smaller while there are some",
        )
        switch(g, "date", "Date")
        note = Adw.EntryRow(
            title="Your own words next to the date",
            text=self.clock["note"],
            show_apply_button=True,
        )
        note.connect("apply", lambda e: put("note", e.get_text().strip()[:40]))
        g.add(note)
        for w in rows:
            big.bind_property("active", w, "sensitive", 2)
        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        body.append(self.face)
        body.append(page)
        self.find_wallpaper()
        return body

    # --- the music visualizer; the shell follows this file at once
    def music_page(self):
        s = self.viz = clean(load(VIZ_FILE), VIZ)
        page = Adw.PreferencesPage(vexpand=True)
        rows, scales, busy, only = [], {}, [False], []
        area = Gtk.DrawingArea(
            content_width=180,
            content_height=400,
            halign=Gtk.Align.CENTER,
            margin_top=6,
            margin_bottom=6,
        )
        area.set_draw_func(self.draw_music)
        area.add_tick_callback(lambda a, _: a.queue_draw() or True)
        same = lambda k, v: abs(s[k] - v) < 1e-6 if isinstance(v, float) else s[k] == v

        def follow():
            busy[0] = True
            for k, w in scales.items():
                if isinstance(w, Adw.SwitchRow):
                    w.set_active(s[k])
                elif isinstance(w, Adw.ComboRow):
                    own = s[k].startswith("#")
                    w.set_selected(w.keys.index("own" if own else s[k]))
                    own and w.ink.set_rgba(rgba(s[k]))
                else:
                    w.set_value(s[k])
            styles.mark(s["style"])
            looks.mark(
                next(
                    (
                        n
                        for n, l in VIZ_LOOKS.items()
                        if all(
                            same(k, v) for k, v in (VIZ | l).items() if k != "enabled"
                        )
                    ),
                    None,
                )
            )
            busy[0] = False
            for w, on in only:
                w.set_visible(s["style"] in on)

        def put(k, v):
            if busy[0] or s[k] == v:
                return
            s[k] = v
            save(VIZ_FILE, s)
            follow() if k in ("style",) else looks.mark(None)

        def wear(n):
            s.update(VIZ | VIZ_LOOKS[n] | {"enabled": s["enabled"]})
            save(VIZ_FILE, s)
            follow()

        percent = lambda v: f"{v:.0%}"

        def group(title, desc=""):
            g = Adw.PreferencesGroup(title=title, description=desc)
            page.add(g)
            rows.append(g)
            return g

        def switch(g, k, title, sub="", on=None):
            r = Adw.SwitchRow(title=title, subtitle=sub, active=s[k])
            r.connect("notify::active", lambda r, _: put(k, r.get_active()))
            g.add(r)
            scales[k] = r
            on and only.append((r, on))
            return r

        def slide(g, k, title, lo, hi, step, show=percent, on=None, whole=False):
            row, scales[k] = slider(
                title,
                lo,
                hi,
                step,
                show,
                s[k],
                lambda v: put(k, int(v) if whole else float(v)),
            )
            g.add(row)
            on and only.append((row, on))

        def ink(g, k, title):
            r = self.colour_row(
                g,
                title,
                [
                    ("white", "White"),
                    ("accent", "System accent"),
                    ("cover", "Album cover"),
                ],
                s[k],
                lambda c: put(k, c),
            )
            r.ink = self.last_ink
            scales[k] = r

        flat = ("bars", "mirror", "aurora", "dots", "wave")
        round_ = ("ring",)
        g = Adw.PreferencesGroup()
        page.add(g)
        big = switch(
            g, "enabled", "Music visualizer", "On the lock screen while music plays"
        )
        g = group("Style")
        styles = self.chips(VIZ_STYLES, s["style"], lambda k: put("style", k))
        g.add(styles)
        g = group("Ready-made looks")
        looks = self.chips([(n, n) for n in VIZ_LOOKS], None, wear)
        g.add(looks)
        g = group("Colour")
        ink(g, "color", "Colour")
        ink(g, "color2", "Second colour")
        switch(
            g,
            "gradient",
            "Blend both colours",
            "Off: the second one is for the peaks only",
        )
        slide(g, "opacity", "Strength", 0.05, 1, 0.05)
        slide(g, "glow", "Glow", 0, 1, 0.05)
        g = group("Movement")
        slide(g, "sensitivity", "Sensitivity", 0.2, 3, 0.05)
        slide(g, "smooth", "Smoothness", 0, 1, 0.05)
        slide(g, "spread", "Peaks lift their neighbours", 0, 1, 0.05)
        slide(g, "pulse", "Ring moves with the beat", 0, 1, 0.05, on=round_)
        slide(
            g,
            "spin",
            "Ring turns",
            -90,
            90,
            1,
            lambda v: f"{v:+.0f}° a second",
            on=round_,
        )
        g = group("Shape")
        slide(g, "count", "Number of bars", 8, 128, 1, lambda v: f"{v:.0f}", whole=True)
        slide(g, "thickness", "Thickness", 0.1, 1, 0.05)
        switch(g, "round", "Round ends", on=("bars", "ring", "dots"))
        switch(g, "peaks", "Show the peaks", on=("bars", "mirror", "dots", "wave"))
        scales["order"] = self.combo(
            g,
            "Bass",
            [
                ("low", "On the left"),
                ("middle", "In the middle"),
                ("edges", "At the edges"),
            ],
            s["order"],
            lambda k: put("order", k),
        )
        only.append((scales["order"], ("bars", "aurora", "ring", "dots", "wave")))
        scales["grow"] = self.combo(
            g,
            "Grows",
            [("up", "Up"), ("both", "Both ways"), ("down", "Down")],
            s["grow"],
            lambda k: put("grow", k),
        )
        only.append((scales["grow"], ("bars", "mirror", "dots", "wave")))
        g = group("Place")
        slide(g, "height", "Height", 0.03, 0.7, 0.01, on=flat)
        slide(g, "bottom", "Above the lower edge", 0, 0.9, 0.01, on=flat)
        slide(g, "width", "Width", 0.2, 1, 0.01, on=flat)
        slide(g, "size", "Size", 0.15, 1, 0.01, on=round_)
        slide(g, "x", "Left to right", 0, 1, 0.01, on=round_)
        slide(g, "y", "Top to bottom", 0, 1, 0.01, on=round_)
        switch(g, "cover", "Album cover inside", on=round_)
        switch(g, "depth", "Behind the figure", "The depth effect of your wallpaper")
        # the finger moves it in the picture
        drag = Gtk.GestureDrag()
        held = {}
        drag.connect("drag-begin", lambda *_: held.update(s))

        def move(_, dx, dy):
            k = area.get_width() / W
            clamp = lambda v, hi=1: round(min(hi, max(0, v)), 3)
            if s["style"] == "ring":
                s["x"], s["y"] = (
                    clamp(held["x"] + dx / k / W),
                    clamp(held["y"] + dy / k / H),
                )
            else:
                s["bottom"] = clamp(held["bottom"] - dy / k / H, 0.9)

        drag.connect("drag-update", move)
        drag.connect("drag-end", lambda *_: (save(VIZ_FILE, s), follow()))
        area.add_controller(drag)
        for w in rows:
            big.bind_property("active", w, "sensitive", 2)
        follow()
        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        body.append(area)
        body.append(page)
        return body

    def draw_music(self, area, c, w, h):
        """As Denial's visualizer.dart paints it."""
        s, t = self.viz, time.monotonic()
        c.scale(w / W, w / W)
        c.new_sub_path()
        [
            c.arc(x, y, 40, a, a + math.pi / 2)
            for x, y, a in (
                (W - 40, 40, -math.pi / 2),
                (W - 40, H - 40, 0),
                (40, H - 40, math.pi / 2),
                (40, 40, math.pi),
            )
        ]
        c.close_path()
        c.clip()
        if getattr(self, "picture", None):
            Gdk.cairo_set_source_pixbuf(
                c,
                self.picture,
                W / 2 - self.picture.get_width() / 2,
                H / 2 - self.picture.get_height() / 2,
            )
        else:
            c.set_source_rgb(0.1, 0.11, 0.2)
        c.paint()
        c.set_source_rgba(0, 0, 0, 0.24)
        c.paint()
        if not s["enabled"]:
            return
        accent = (
            "#%06x"
            % (
                load(SETTINGS_FILE)
                .get("appearance", {})
                .get("customAccentColor", 0xD0BCFF)
                & 0xFFFFFF
            )
            if int(t) != getattr(self, "viz_second", None)
            else self.viz_accent
        )
        self.viz_second, self.viz_accent = int(t), accent

        def ink(k, second):
            v = rgba(
                {
                    "white": "#ffffff",
                    "accent": accent,
                    "cover": "#ffb35c" if second else "#ff5c7a",
                }.get(s[k], s[k])
            )
            return v.red, v.green, v.blue

        a, b, o = ink("color", False), ink("color2", True), s["opacity"]
        v, peaks, beat = viz_values(s, t)
        n = len(v)
        bw, bh = W * s["width"], H * s["height"]
        left, floor = (W - bw) / 2, H * (1 - s["bottom"])
        top = floor - bh
        both, down = s["grow"] == "both", s["grow"] == "down"
        span = lambda tall: (
            (top, top + tall)
            if down
            else (top + bh / 2 - tall / 2, top + bh / 2 + tall / 2)
            if both
            else (floor - tall, floor)
        )

        def fill(alpha, foot=1.0):
            g = cairo.LinearGradient(0, top, 0, floor)
            tip = b if s["gradient"] else a
            for at, col, al in (
                ((0, a, foot), (1, tip, 1))
                if down
                else ((0, tip, 1), (0.5, a, foot), (1, tip, 1))
                if both
                else ((0, tip, 1), (1, a, foot))
            ):
                g.add_color_stop_rgba(at, *col, al * alpha)
            c.set_source(g)

        def lit(stroke=0):
            if s["glow"]:
                p = c.copy_path()
                src = c.get_source()
                for wide in (14, 8):
                    c.set_source_rgba(*a, o * s["glow"] * 0.16)
                    c.set_line_width(wide + stroke)
                    c.stroke()
                    c.append_path(p)
                c.set_source(src)
            if stroke:
                c.set_line_width(stroke)
                c.stroke()
            else:
                c.fill()

        def bar(x, y, wide, tall):
            r = min(wide, tall) / 2 if s["round"] else 0
            if r < 0.6:
                c.rectangle(x, y, wide, tall)
                return
            c.new_sub_path()
            c.arc(x + r, y + r, r, math.pi, 0)
            c.arc(x + wide - r, y + tall - r, r, 0, math.pi)
            c.close_path()

        k = s["style"]
        place = bw / n
        wide = place * s["thickness"]
        if k == "bars":
            for i, x in enumerate(v):
                y0, y1 = span(max(wide if s["round"] else 1.5, x * bh))
                bar(left + place * i + (place - wide) / 2, y0, wide, y1 - y0)
            fill(o)
            lit()
            if s["peaks"]:
                for i, x in enumerate(peaks):
                    y0, y1 = span(x * bh)
                    for y in ([y0 - 5] if not down else []) + (
                        [y1 + 3] if both or down else []
                    ):
                        c.rectangle(left + place * i + (place - wide) / 2, y, wide, 2)
                c.set_source_rgba(*b, o * 0.9)
                c.fill()
        elif k == "dots":
            many = max(2, int(bh / place))
            lit_up = [max(1, round(x * many)) for x in v]

            def put(i, r):
                bar(
                    left + place * i + (place - wide) / 2,
                    top + place * r
                    if down
                    else top
                    + bh / 2
                    + place * ((r + 1) // 2) * (1 if r % 2 == 0 else -1)
                    if both
                    else floor - place * (r + 1),
                    wide,
                    wide,
                )

            for i, m in enumerate(lit_up):
                [put(i, r) for r in range(m)]
            fill(o)
            lit()
            if s["peaks"]:
                [
                    put(i, round(x * many))
                    for i, x in enumerate(peaks)
                    if round(x * many) > lit_up[i]
                ]
                c.set_source_rgba(*b, o)
                c.fill()
        elif k in ("mirror", "wave"):
            step = bw / (n - 1)

            def line(vs, under=False, back=False, on=False):
                pts = [
                    (left + step * i, span(x * bh)[1 if under or down else 0])
                    for i, x in enumerate(vs)
                ]
                pts = pts[::-1] if back else pts
                (c.line_to if on else c.move_to)(*pts[0])
                for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                    m = (x0 + x1) / 2
                    c.curve_to(m, y0, m, y1, x1, y1)

            line(v)
            if both:
                line(v, True, True, True)
            else:
                foot = top if down else floor
                c.line_to(left + bw, foot)
                c.line_to(left, foot)
            c.close_path()
            fill(o * 0.75, 0.25)
            c.fill()
            line(v)
            both and line(v, True)
            c.set_source_rgba(*a, o)
            lit(1 + 2 * s["thickness"])
            if s["peaks"]:
                line(peaks)
                c.set_source_rgba(*b, o * 0.6)
                c.set_line_width(1.2)
                c.stroke()
        elif k == "aurora":
            m = max(48, 2 * n)
            at = lambda f: v[min(n - 1, int(f * (n - 1)))]
            c.set_operator(cairo.OPERATOR_ADD)
            c.set_antialias(cairo.ANTIALIAS_NONE)
            thread = lambda f, j: (
                floor
                - bh * 0.16
                + bh
                * 0.13
                * (0.35 + beat)
                * math.sin(f * 5 + t * (0.7 + 0.13 * j) + j * 0.9)
                + bh * 0.05 * at(f) * math.sin(f * 46 + t * 3 + j * 2.1)
            )
            for i in range(m):
                f = i / m
                x, y = at(f), thread(f, 0)
                reach = bh * (0.32 + 0.62 * x * s["thickness"])
                ray = 0.55 + 0.45 * math.sin(i * 2.4 + t * 0.9) * math.sin(i * 0.71 - t)
                g = cairo.LinearGradient(0, y - reach, 0, y)
                g.add_color_stop_rgba(0, *(b if s["gradient"] else a), 0)
                g.add_color_stop_rgba(1, *a, o * (0.12 + 0.88 * x) * ray)
                c.set_source(g)
                c.rectangle(left + bw * f, y - reach, bw / m + 0.5, reach)
                c.fill()
            c.set_antialias(cairo.ANTIALIAS_DEFAULT)
            for j in range(3):
                for wide, light in (
                    (6 + 22 * s["glow"], 0.1),
                    (6, 0.16),
                    (1.6, 0.45 if j else 0.95),
                ):
                    [
                        c.line_to(left + bw * i / m, thread(i / m, j))
                        for i in range(m + 1)
                    ]
                    c.set_source_rgba(*a, o * light)
                    c.set_line_width(wide)
                    c.stroke()
            c.set_operator(cairo.OPERATOR_OVER)
        else:
            whole = W * s["size"] / 2
            r = whole * 0.5 * (1 + 0.12 * s["pulse"] * beat)
            wide = 2 * math.pi * r / n * s["thickness"]
            c.translate(W * s["x"], H * s["y"])
            c.rotate(math.radians(s["spin"]) * t)
            if s["cover"]:
                g = cairo.LinearGradient(-r, -r, r, r)
                g.add_color_stop_rgb(0, 1, 0.45, 0.55)
                g.add_color_stop_rgb(1, 0.35, 0.3, 0.9)
                c.set_source(g)
                c.arc(0, 0, r * 0.94, 0, 7)
                c.fill()
            for i, x in enumerate(v):
                c.save()
                c.rotate(2 * math.pi * i / n - math.pi / 2)
                c.rectangle(r + 4, -wide / 2, max(wide, x * whole * 0.5), wide)
                c.restore()
            g = cairo.RadialGradient(0, 0, whole * 0.5, 0, 0, whole)
            g.add_color_stop_rgba(0, *a, o)
            g.add_color_stop_rgba(1, *(b if s["gradient"] else a), o)
            c.set_source(g)
            lit()
            c.arc(0, 0, r, 0, 7)
            c.set_source_rgba(*a, o * 0.8)
            c.set_line_width(1.5)
            c.stroke()

    # --- the island tab; the shell follows this file at once
    # --- wallpapers that move, and what stands in front of the clock
    def live(self, *args, done=None):
        """runs theme_live_wallpaper.py beside the app; done(ok, what it said)"""
        try:
            p = Gio.Subprocess.new(
                [LIVE, *args],
                Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_PIPE,
            )
        except GLib.Error as e:
            return self.say(e.message)

        def end(p, result):
            _, out, err = p.communicate_utf8_finish(result)
            ok = p.get_successful()
            if not ok:
                self.say(
                    (err or "").strip().splitlines()[-1][:120]
                    if (err or "").strip()
                    else "That did not work"
                )
            done and done(ok, (out or "").strip())

        p.communicate_utf8_async(None, None, end)

    def say(self, text):
        self.toast.add_toast(Adw.Toast(title=text))

    def live_name(self):
        return load(LIVE_FILE).get("name") or ""

    def follow_figure(self, name):
        subprocess.Popen(
            [LIVE, "mask", name],
            start_new_session=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        tries = [12]  # it goes on when the app closes

        def look():
            tries[0] -= 1
            return (
                not self.show_progress() and tries[0] > 0
            )  # it takes a moment to begin

        GLib.timeout_add(400, look)

    def wallpaper_page(self):
        page = Adw.PreferencesPage(vexpand=True)
        self.walls = Gtk.FlowBox(
            selection_mode=Gtk.SelectionMode.NONE,
            max_children_per_line=3,
            min_children_per_line=3,
            column_spacing=8,
            row_spacing=8,
            homogeneous=True,
        )
        g = Adw.PreferencesGroup(
            title="Live wallpapers",
            description="Videos and GIFs, up to a minute long. They only play while you see them.",
        )
        g.add(self.walls)
        page.add(g)
        g = Adw.PreferencesGroup()
        self.work = Adw.ActionRow(title="", visible=False)
        self.work.bar = Gtk.ProgressBar(valign=Gtk.Align.CENTER, width_request=110)
        self.work.add_suffix(self.work.bar)
        g.add(self.work)
        self.live_off = Adw.ActionRow(
            title="Back to the normal wallpaper", activatable=True
        )
        self.live_off.connect(
            "activated", lambda _: self.live("off", done=lambda *_: self.list_walls())
        )
        g.add(self.live_off)
        self.live_drop = Adw.ActionRow(
            title="Delete this live wallpaper", activatable=True, css_classes=["error"]
        )
        self.live_drop.connect(
            "activated",
            lambda _: self.live(
                "remove", self.live_name(), done=lambda *_: self.list_walls()
            ),
        )
        g.add(self.live_drop)
        page.add(g)
        g = Adw.PreferencesGroup(
            title="Depth",
            description="The figure stands in front of the lock screen clock",
        )
        r = Adw.SwitchRow(title="Depth effect", active=self.clock["depth"])
        r.connect(
            "notify::active", lambda r, _: self.set_clock("depth", r.get_active())
        )
        g.add(r)
        r = Adw.ActionRow(
            title="Select the figure yourself",
            subtitle="Paint what belongs in front, for pictures and videos",
            activatable=True,
        )
        r.add_suffix(Gtk.Image(icon_name="go-next-symbolic"))
        r.connect("activated", lambda _: self.open_cutout())
        g.add(r)
        page.add(g)
        ours = os.path.dirname(os.path.realpath(__file__))
        finder = shutil.which("wallpaper_depth.py")
        get = os.path.join(ours, "../../theme-engine")
        if (
            finder
            and os.path.dirname(os.path.realpath(finder)) == ours
            and os.path.exists(get)
            and not os.path.exists(
                os.path.join(
                    os.path.dirname(os.path.dirname(LIVE_DIR)),
                    "theme-engine/figure/isnet-anime.onnx",
                )
            )
        ):
            r = Adw.ActionRow(
                title="Find figures automatically",
                subtitle="A one-time download of about 300 MB",
                activatable=True,
            )
            r.add_suffix(Gtk.Image(icon_name="folder-download-symbolic"))
            g.add(r)

            def fetch(_):
                r.set_sensitive(False)
                r.set_subtitle("Downloading. You can go on using the app")
                p = Gio.Subprocess.new(
                    [sys.executable, get, "figure"],
                    Gio.SubprocessFlags.STDOUT_SILENCE
                    | Gio.SubprocessFlags.STDERR_PIPE,
                )

                def end(p, result):
                    _, _, err = p.communicate_utf8_finish(result)
                    ok = p.get_successful()
                    r.set_sensitive(not ok)
                    r.set_subtitle(
                        "Ready. It works on the next wallpaper you choose"
                        if ok
                        else GLib.markup_escape_text(
                            (err or "").strip()[-300:] or "That did not work"
                        )
                    )

                p.communicate_utf8_async(None, None, end)

            r.connect("activated", fetch)
        self.list_walls()
        return page

    def list_walls(self):
        self.walls.remove_all()
        now = self.live_name()
        for d in sorted(glob.glob(os.path.join(LIVE_DIR, "*", "poster.jpg"))):
            name = os.path.basename(os.path.dirname(d))
            i = Gtk.Picture(
                content_fit=Gtk.ContentFit.COVER, height_request=190, can_shrink=True
            )
            try:
                i.set_paintable(
                    Gdk.Texture.new_for_pixbuf(
                        GdkPixbuf.Pixbuf.new_from_file_at_scale(d, 216, 480, True)
                    )
                )
            except GLib.Error:
                continue
            b = Gtk.Button(
                child=i,
                tooltip_text=name,
                css_classes=["suggested-action"] if name == now else ["flat"],
            )
            b.update_property([Gtk.AccessibleProperty.LABEL], [name])
            b.connect(
                "clicked",
                lambda _, n=name: self.live(
                    "use", n, done=lambda *_: self.list_walls()
                ),
            )
            self.walls.append(b)
        b = Gtk.Button(
            icon_name="list-add-symbolic",
            tooltip_text="Add a video or GIF",
            height_request=190,
        )
        b.connect(
            "clicked",
            lambda _: self.choose_file(
                "Video or GIF",
                "Videos and GIFs",
                ("*.mp4", "*.webm", "*.mkv", "*.mov", "*.gif", "*.m4v", "*.avi"),
                self.add_video,
            ),
        )
        self.walls.append(b)
        self.live_off.set_visible(bool(now))
        self.live_drop.set_visible(bool(now))
        self.show_progress()

    def add_video(self, path):
        os.makedirs(CUT, exist_ok=True)
        still = CUT + "/new.jpg"
        if os.path.exists(still):
            os.remove(still)
        for at in ("1", "0"):  # some are shorter than a second
            os.path.exists(still) or subprocess.run(
                [
                    "ffmpeg",
                    "-loglevel",
                    "error",
                    "-nostdin",
                    "-y",
                    "-ss",
                    at,
                    "-i",
                    path,
                    "-frames:v",
                    "1",
                    "-vf",
                    "scale='min(960,iw)':-2",
                    "-update",
                    "1",
                    still,
                ],
                timeout=20,
            )
        try:
            pic = GdkPixbuf.Pixbuf.new_from_file(still)
        except GLib.Error:
            return self.say("This file has no video in it")

        def go(focus=0.5):
            self.work.set_title("Getting the video ready")
            self.work.set_visible(True)
            self.work.bar.pulse()
            pulse = GLib.timeout_add(150, lambda: self.work.bar.pulse() or True)

            def done(ok, name):
                GLib.source_remove(pulse)
                self.work.set_visible(False)
                if ok:
                    self.live(
                        "use",
                        name,
                        done=lambda *_: (self.follow_figure(name), self.list_walls()),
                    )

            self.live("import", path, f"{focus:.3f}", done=done)

        w, h = pic.get_width(), pic.get_height()
        s = self.get_active_window().get_display().get_monitors()[0].get_geometry()
        part = h * s.width / s.height / w
        if part > 0.93:
            return go()
        # wider than the screen: which part of it
        area = Gtk.DrawingArea(content_width=300, content_height=round(300 * h / w))
        at = Gtk.Adjustment(value=0.5, lower=0, upper=1, step_increment=0.01)

        def draw(_, c, aw, ah):
            c.save()
            c.scale(aw / w, ah / h)
            Gdk.cairo_set_source_pixbuf(c, pic, 0, 0)
            c.paint()
            c.restore()
            x = at.get_value() * (1 - part) * aw
            c.set_source_rgba(0, 0, 0, 0.65)
            c.rectangle(0, 0, x, ah)
            c.rectangle(x + part * aw, 0, aw, ah)
            c.fill()

        area.set_draw_func(draw)
        at.connect("value-changed", lambda _: area.queue_draw())
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        box.append(area)
        s = Gtk.Scale(adjustment=at, draw_value=False)
        s.update_property([Gtk.AccessibleProperty.LABEL], ["Part of the video"])
        box.append(s)
        d = Adw.AlertDialog(
            heading="Which part?",
            body="The video is wider than your screen.",
            extra_child=box,
        )
        d.add_response("no", "Cancel")
        d.add_response("yes", "Use it")
        d.set_response_appearance("yes", Adw.ResponseAppearance.SUGGESTED)
        d.set_default_response("yes")
        d.set_close_response("no")
        d.connect("response", lambda _, r: r == "yes" and go(at.get_value()))
        d.present(self.get_active_window())

    def show_progress(self):
        """What theme_live_wallpaper.py is doing with the wallpaper in use, looked up twice a second while it lasts."""
        p = load(os.path.join(LIVE_DIR, self.live_name() or "-", "progress.json"))
        busy = bool(p) and os.path.exists(f"/proc/{p.get('pid')}")
        if busy:
            self.work.set_title(p.get("text", ""))
            self.work.bar.set_fraction(p.get("share", 0))
        self.work.set_visible(busy)
        if busy and not getattr(self, "looking", 0):

            def again():
                self.looking = 0
                self.show_progress()
                return False

            self.looking = GLib.timeout_add(500, again)
        return busy

    def cutout_page(self):
        self.cut_area = a = Gtk.DrawingArea(vexpand=True, hexpand=True)
        a.set_draw_func(self.draw_cutout)
        self.pen = "smart"
        self.pen_size = 40.0
        self.at = None
        self.busy_cut = False
        a.update_property(
            [Gtk.AccessibleProperty.LABEL],
            ["The wallpaper. Paint what stands in front of the clock."],
        )

        def pick(k):
            self.pen = k
            pens.mark(k)

        pens = self.chips(
            [
                ("smart", "Smart"),
                ("brush", "Brush"),
                ("smart-", "Unselect"),
                ("eraser", "Eraser"),
            ],
            self.pen,
            pick,
        )
        drag = Gtk.GestureDrag()
        zoom = Gtk.GestureZoom()
        held = {}

        def begin(_, x, y):
            if self.busy_cut or not self.mask:
                return
            self.undo_list.append(self.bytes_of(self.mask))
            del self.undo_list[:-30]
            self.stroke = self.new_mask()
            held["line"] = [self.to_mask(x, y)]
            held["from"] = (x, y)
            self.dab(held["line"])

        def move(_, dx, dy):
            if held.get("line"):
                held["line"].append(
                    self.to_mask(held["from"][0] + dx, held["from"][1] + dy)
                )
                self.dab(held["line"][-2:])

        def end(*_):
            if held.pop("line", None):
                self.stroke_done()

        drag.connect("drag-begin", begin)
        drag.connect("drag-update", move)
        drag.connect("drag-end", end)

        def pinch(g, _):
            if held.pop("line", None):
                self.stroke = None
                self.set_bytes(
                    self.undo_list.pop()
                )  # the first finger had begun to paint
            _, x, y = g.get_bounding_box_center()
            held.update(view=self.view, px=x, py=y)

        def pinched(g, s):
            _, x, y = g.get_bounding_box_center()
            z0, ox, oy = held["view"]
            z = min(8, max(1, z0 * s))
            self.view = (
                (z, x - (held["px"] - ox) * z / z0, y - (held["py"] - oy) * z / z0)
                if z > 1
                else (1, 0, 0)
            )
            a.queue_draw()

        zoom.connect("begin", pinch)
        zoom.connect("scale-changed", pinched)
        a.add_controller(drag)
        a.add_controller(zoom)
        size, self.pen_scale = slider(
            "Size",
            6,
            160,
            2,
            lambda v: f"{v:.0f}",
            self.pen_size,
            lambda v: setattr(self, "pen_size", v),
        )
        self.film = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.film_at = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 1, 1)
        self.film_at.set_draw_value(False)
        self.film_at.update_property(
            [Gtk.AccessibleProperty.LABEL], ["Place in the video"]
        )
        wait = [0]

        def turn(s):
            if wait[0]:
                GLib.source_remove(wait[0])

            def now():
                wait[0] = 0
                self.show_frame(int(s.get_value()))
                return False

            wait[0] = GLib.timeout_add(180, now)

        self.film_at.connect("value-changed", turn)
        self.film.append(self.film_at)
        self.film_auto = Adw.SwitchRow(
            title="Find the figure by itself as well",
            subtitle="Off: only what you painted, followed through the video",
        )
        film_list = Gtk.ListBox(
            css_classes=["boxed-list"], selection_mode=Gtk.SelectionMode.NONE
        )
        film_list.append(self.film_auto)
        self.film.append(film_list)
        row = Gtk.Box(spacing=6)
        self.cut_auto = Gtk.Button(label="Automatic")
        for b, f in (
            (Gtk.Button(label="Undo"), self.cut_undo),
            (Gtk.Button(label="Clear"), self.cut_clear),
            (self.cut_auto, self.cut_automatic),
        ):
            b.set_hexpand(True)
            b.connect("clicked", lambda _, f=f: f())
            row.append(b)
        tools = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=6,
            margin_start=10,
            margin_end=10,
            margin_top=6,
        )
        size_list = Gtk.ListBox(
            css_classes=["boxed-list"], selection_mode=Gtk.SelectionMode.NONE
        )
        size_list.append(size)
        for w in (self.film, pens, size_list, row):
            tools.append(w)
        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        body.append(a)
        body.append(tools)
        self.mask = self.shot = self.stroke = None
        self.view = (1, 0, 0)
        return body

    # the mask is a grey picture of its own, 1200 long at most
    def new_mask(self):
        return cairo.ImageSurface(cairo.FORMAT_A8, *self.cut_size)

    def bytes_of(self, s):
        s.flush()
        return bytes(s.get_data())

    def set_bytes(self, b):
        self.mask.flush()
        self.mask.get_data()[:] = b
        self.mask.mark_dirty()
        self.cut_area.queue_draw()

    def fit(self):
        w, h = self.cut_area.get_width(), self.cut_area.get_height()
        mw, mh = self.cut_size
        k = min(w / mw, h / mh)
        z, ox, oy = self.view
        return k * z, ox + (w - mw * k) / 2 * z, oy + (h - mh * k) / 2 * z

    def to_mask(self, x, y):
        k, ox, oy = self.fit()
        return (x - ox) / k, (y - oy) / k

    def dab(self, line):
        for s, wanted in (
            (self.stroke, True),
            (self.mask, not self.pen.startswith("smart")),
        ):
            if not wanted:
                continue
            c = cairo.Context(s)
            c.set_operator(
                cairo.OPERATOR_DEST_OUT
                if s is self.mask and self.pen == "eraser"
                else cairo.OPERATOR_OVER
            )
            c.set_line_width(self.pen_size / self.view[0])
            c.set_line_cap(cairo.LINE_CAP_ROUND)
            c.set_line_join(cairo.LINE_JOIN_ROUND)
            c.move_to(*line[0])
            [c.line_to(x + 0.01, y) for x, y in line]
            c.stroke()
        self.cut_area.queue_draw()

    def stroke_done(self):
        self.touched()
        if not self.pen.startswith("smart"):
            self.stroke = None
            self.cut_area.queue_draw()
            return
        pen, at, out = self.pen, self.at, CUT + "/smart.png"
        self.grey_png(self.stroke, CUT + "/stroke.png")
        self.busy_cut = True

        def done(ok, _):
            self.busy_cut = False
            self.stroke = None
            if ok and at == self.at:
                c = cairo.Context(self.mask)
                c.set_operator(
                    cairo.OPERATOR_DEST_OUT if pen == "smart-" else cairo.OPERATOR_OVER
                )
                c.mask_surface(self.mask_from(out))
                self.touched()
            self.cut_area.queue_draw()

        self.live("smart", self.shot_file, CUT + "/stroke.png", out, done=done)

    def touched(self):
        if self.at is None:
            return
        if not self.drawn and not self.keys:
            self.film_auto.set_active(False)
        self.drawn[self.at] = self.bytes_of(self.mask)
        self.mark_frames()

    def grey_png(self, s, path):
        o = cairo.ImageSurface(cairo.FORMAT_RGB24, *self.cut_size)
        c = cairo.Context(o)
        c.set_source_rgb(1, 1, 1)
        c.mask_surface(s)
        o.write_to_png(path + ".new")
        os.replace(path + ".new", path)

    def mask_from(self, path):
        s = self.new_mask()
        w, h = self.cut_size
        p = GdkPixbuf.Pixbuf.new_from_file_at_scale(path, w, h, False)
        b, n, r, d, t = (
            p.get_pixels(),
            p.get_n_channels(),
            p.get_rowstride(),
            s.get_data(),
            s.get_stride(),
        )
        for y in range(h):
            d[y * t : y * t + w] = b[y * r : y * r + w * n][3 if n == 4 else 0 :: n]
        s.mark_dirty()
        return s

    def open_cutout(self):
        os.makedirs(CUT, exist_ok=True)
        self.undo_list = []
        self.drawn = {}
        self.keys = set()
        self.view = (1, 0, 0)
        self.cut_name = name = self.live_name()
        self.mask = self.shot = self.stroke = None
        self.film.set_visible(bool(name))
        self.cut_auto.set_label("Reset frame" if name else "Automatic")
        if name:
            d = os.path.join(LIVE_DIR, name)
            info = load(d + "/info.json")
            self.at = None
            self.keys = {
                int(os.path.basename(f)[:-4]) for f in glob.glob(d + "/keys/*.png")
            }
            self.film_auto.set_active(info.get("auto", True))
            self.film_at.set_range(0, max(1, info.get("frames", 1) - 1))
            self.film_at.set_value(0)
            self.mark_frames()
            self.show_frame(0)
        else:
            self.at = None
            path = self.wallpaper_path()
            if not path:
                return self.say("There is no wallpaper of your own yet")
            self.show_picture(
                path,
                os.path.join(DEPTH, "lock-mask.png")
                if load(os.path.join(DEPTH, "lock-mask.json")).get("wallpaper") == path
                else None,
            )
        self.nav.push_by_tag("cutout")

    def show_picture(self, path, mask):
        try:
            self.shot = GdkPixbuf.Pixbuf.new_from_file_at_scale(
                path, 2400, 2400, True
            ).apply_embedded_orientation()
            self.shot_file = path
            w, h = self.shot.get_width(), self.shot.get_height()
            k = 1200 / max(w, h)
            self.cut_size = (round(w * k), round(h * k))
            self.mask = (
                self.mask_from(mask)
                if mask and os.path.exists(mask)
                else self.new_mask()
            )
        except GLib.Error as e:
            self.say(e.message)
        self.cut_area.queue_draw()

    def show_frame(self, n):
        if n == self.at and self.shot:
            return
        self.at = n
        path = CUT + "/frame.jpg"
        self.busy_cut = True

        def done(ok, _):
            if n != self.at:
                return
            self.busy_cut = False
            self.undo_list = []
            if ok:
                self.show_picture(path, path + ".mask.png")
                n in self.drawn and self.set_bytes(self.drawn[n])

        self.live("frame", self.cut_name, str(n), path, done=done)

    def mark_frames(self):
        self.film_at.clear_marks()
        [
            self.film_at.add_mark(k, Gtk.PositionType.TOP, None)
            for k in sorted(self.keys | set(self.drawn))
        ]

    def cut_undo(self):
        if self.undo_list and not self.busy_cut:
            self.set_bytes(self.undo_list.pop())
            self.touched()

    def cut_clear(self):
        if self.mask and not self.busy_cut:
            self.undo_list.append(self.bytes_of(self.mask))
            self.set_bytes(bytes(len(self.undo_list[-1])))
            self.touched()

    def cut_automatic(self):
        if self.busy_cut or not self.mask:
            return
        if self.cut_name:
            self.drawn.pop(self.at, None)
            self.keys.discard(self.at)
            if not self.drawn and not self.keys:
                self.film_auto.set_active(True)
            self.mark_frames()
            return self.say("This frame follows the others again once you save")
        path = self.shot_file
        self.say("Looking for the figure")
        p = Gio.Subprocess.new(
            ["wallpaper_depth.py", "mask", path], Gio.SubprocessFlags.NONE
        )

        def done(p, result):
            if p.wait_finish(result) and p.get_successful() and self.shot_file == path:
                self.undo_list.append(self.bytes_of(self.mask))
                self.mask = self.mask_from(os.path.join(DEPTH, "lock-mask.png"))
                self.cut_area.queue_draw()
            elif not p.get_successful():
                self.say(
                    "Nothing finds figures here yet. Wallpaper and depth has the download"
                )

        p.wait_async(None, done)

    def cut_save(self):
        if self.busy_cut or not self.mask:
            return
        if self.cut_name:
            d = os.path.join(LIVE_DIR, self.cut_name)
            now = self.mask
            for f in glob.glob(d + "/keys/*.png"):
                int(os.path.basename(f)[:-4]) in self.keys or os.remove(f)
            for n, b in self.drawn.items():
                self.mask = self.new_mask()
                self.set_bytes(b)
                self.grey_png(self.mask, f"{d}/keys/{n:05}.png")
            self.mask = now
            save(
                d + "/info.json",
                load(d + "/info.json") | {"auto": self.film_auto.get_active()},
            )
            self.follow_figure(self.cut_name)
            self.say("Following your selection through the video")
        else:
            o = cairo.ImageSurface(cairo.FORMAT_ARGB32, *self.cut_size)
            c = cairo.Context(o)
            c.set_source_rgb(1, 1, 1)
            c.mask_surface(self.mask)
            os.makedirs(DEPTH, exist_ok=True)
            o.write_to_png(os.path.join(DEPTH, "lock-mask.png.new"))
            os.replace(
                os.path.join(DEPTH, "lock-mask.png.new"),
                os.path.join(DEPTH, "lock-mask.png"),
            )
            save(os.path.join(DEPTH, "lock-mask.json"), {"wallpaper": self.shot_file})
            subprocess.Popen(
                ["wallpaper_depth.py", "background"],
                start_new_session=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            self.say("Saved")
        self.nav.pop()

    def draw_cutout(self, _, c, w, h):
        if not self.shot or not self.mask:
            return
        k, ox, oy = self.fit()
        mw, mh = self.cut_size
        c.translate(ox, oy)
        c.scale(k, k)
        c.rectangle(0, 0, mw, mh)
        c.clip()
        c.save()
        c.scale(mw / self.shot.get_width(), mh / self.shot.get_height())
        Gdk.cairo_set_source_pixbuf(c, self.shot, 0, 0)
        c.paint()
        c.restore()
        c.push_group()
        c.set_source_rgba(0.05, 0.02, 0.15, 0.72)
        c.paint()
        c.set_operator(cairo.OPERATOR_DEST_OUT)
        c.mask_surface(self.mask)
        c.pop_group_to_source()
        c.paint()  # what stays behind the clock is dark
        if self.stroke and self.pen.startswith("smart"):
            c.set_source_rgba(
                *((1, 0.35, 0.3, 0.7) if self.pen == "smart-" else (0.3, 1, 0.5, 0.7))
            )
            c.mask_surface(self.stroke)

    def island_page(self):
        def put(key, v):
            if self.isle[key] != v:
                self.isle[key] = v
                save(ISLAND_FILE, self.isle)

        page, first, rest, last = (
            Adw.PreferencesPage(),
            Adw.PreferencesGroup(),
            Adw.PreferencesGroup(),
            Adw.PreferencesGroup(),
        )
        for key, title, sub, group in (
            ("enabled", "Dynamic island", "Grows out of the camera", first),
            (
                "media",
                "Music",
                "Tap opens the app, hold or pull down for the controls",
                rest,
            ),
            (
                "notifications",
                "Notifications",
                "Tap to open, swipe up to hide, sideways to dismiss",
                rest,
            ),
            ("events", "Charging and unlocking", "", rest),
            ("sounds", "Sounds", "", rest),
        ):
            r = Adw.SwitchRow(title=title, subtitle=sub, active=self.isle[key])
            r.connect("notify::active", lambda r, _, key=key: put(key, r.get_active()))
            group.add(r)
            if key == "enabled":
                r.bind_property("active", rest, "sensitive", 2)
                r.bind_property("active", last, "sensitive", 2)
        last.add(
            slider(
                "Height on the screen",
                20,
                120,
                1,
                lambda v: f"{v:.0f} px",
                self.isle["camera"],
                lambda v: put("camera", int(v)),
            )[0]
        )
        b = Gtk.Button(
            label="Try a notification",
            css_classes=["pill"],
            halign=Gtk.Align.CENTER,
            margin_top=18,
        )

        def notify(_):
            Gio.bus_get_sync(Gio.BusType.SESSION).call(
                "org.freedesktop.Notifications",
                "/org/freedesktop/Notifications",
                "org.freedesktop.Notifications",
                "Notify",
                GLib.Variant(
                    "(susssasa{sv}i)",
                    (
                        "Theme Studio",
                        0,
                        "org.themeengine.Studio",
                        "Hello from the island",
                        "Swipe me up to hide me.",
                        ["nice", "Nice", "close", "Close"],
                        {},
                        -1,
                    ),
                ),
                None,
                Gio.DBusCallFlags.NONE,
                -1,
                None,
                None,
            )

        b.connect("clicked", notify)
        last.add(b)
        for g in (first, rest, last):
            page.add(g)
        return page

    def set_clock(self, key, v):
        if self.clock[key] == v:
            return
        self.clock[key] = v
        save(CLOCK_FILE, self.clock)
        self.face.queue_draw()
        if key == "depth" and v:
            self.find_wallpaper()

    def wallpaper_path(self):
        """the lock screen's own, or the home screen's"""
        state = os.path.join(
            os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state"),
            "denial",
            "wallpaper",
        )
        path = str(
            load(os.path.join(CONFIG, "settings.json"))
            .get("lockScreen", {})
            .get("wallpaper")
            or load(state).get("all")
            or ""
        )
        return path[5:] if path.startswith("file:") else ""

    def find_wallpaper(self):
        path = self.wallpaper_path()
        self.picture = self.cut = None
        self.face.queue_draw()
        if not path:
            return
        try:
            _, w, h = GdkPixbuf.Pixbuf.get_file_info(path)
            k = max(W / w, H / h)
            self.picture = GdkPixbuf.Pixbuf.new_from_file_at_scale(
                path, math.ceil(w * k), math.ceil(h * k), False
            )
        except (GLib.Error, TypeError):
            return

        def cut(*_):
            if load(os.path.join(DEPTH, "lock-mask.json")).get("wallpaper") != path:
                return False
            try:
                self.cut = GdkPixbuf.Pixbuf.new_from_file_at_scale(
                    os.path.join(DEPTH, "lock-mask.png"),
                    self.picture.get_width(),
                    self.picture.get_height(),
                    False,
                )
            except GLib.Error:
                return False
            self.face.queue_draw()
            return True

        if not cut() and self.clock["depth"]:
            try:
                Gio.Subprocess.new(
                    ["wallpaper_depth.py", "mask", path], Gio.SubprocessFlags.NONE
                ).wait_async(None, cut)
            except GLib.Error:
                pass

    def draw_clock(self, area, c, w, h):
        k = w / W
        c.scale(k, k)
        s = self.clock
        c.new_sub_path()
        [
            c.arc(x, y, 40, a, a + math.pi / 2)
            for x, y, a in (
                (W - 40, 40, -math.pi / 2),
                (W - 40, H - 40, 0),
                (40, H - 40, math.pi / 2),
                (40, 40, math.pi),
            )
        ]
        c.close_path()
        c.clip()

        def wall(grow=1):
            if not self.picture:
                c.set_source_rgb(0.16, 0.2, 0.42)
                return
            # a restore would drop the source again, so the scale is undone by hand
            c.translate(W / 2, H / 2)
            c.scale(grow, grow)
            Gdk.cairo_set_source_pixbuf(
                c,
                self.picture,
                -self.picture.get_width() / 2,
                -self.picture.get_height() / 2,
            )
            c.scale(1 / grow, 1 / grow)
            c.translate(-W / 2, -H / 2)

        def dim(a=0.24):
            c.set_source_rgba(0, 0, 0, a)
            c.paint()

        wall()
        c.paint()
        dim()

        def text(string, family, size, y, variations=None):
            l = PangoCairo.create_layout(c)
            f = (
                Pango.FontDescription(family)
                if not variations
                else Pango.FontDescription()
            )
            variations and f.set_family(family)
            f.set_absolute_size(size * Pango.SCALE)
            if variations:
                f.set_variations(variations)
            l.set_font_description(f)
            l.set_text(string, -1)
            return l, l.get_pixel_extents()[1].width, l.get_baseline() / Pango.SCALE

        now = time.localtime()
        accent = "#%06x" % (
            load(SETTINGS_FILE).get("appearance", {}).get("customAccentColor", 0xD0BCFF)
            & 0xFFFFFF
        )
        tint = lambda n: rgba({"white": "#ffffff", "accent": accent}.get(n, n))
        if s["big"]:
            rise, line, stretch, all_lines = clock_shape(s)
            family = (
                next((f for k, _, f in CLOCK_FONTS if k == s["font"]), None)
                or subprocess.run(
                    ["fc-scan", "-f", "%{family[0]}", s["fontFile"]],
                    capture_output=True,
                    text=True,
                ).stdout
                or "Sans"
            )
            v = (
                "wght=%g,HGHT=%g" % (s["weight"], 1 + 999 * s["height"])
                if s["font"] == "tall"
                else "wght=%g" % s["weight"]
                if s["font"] == "clean"
                else None
            )

            def digits(t, size):
                l = PangoCairo.create_layout(c)
                f = Pango.FontDescription(family) if not v else Pango.FontDescription()
                v and (f.set_family(family), f.set_variations(v))
                f.set_absolute_size(size * Pango.SCALE)
                l.set_font_description(f)
                l.set_text(t, -1)
                return l, l.get_pixel_extents()[1].width, l.get_baseline() / Pango.SCALE

            hhmm = time.strftime("%H:%M", now)
            lines = (
                hhmm.split(":")
                if s["stacked"]
                else [hhmm if s["colon"] else hhmm.replace(":", "")]
            )
            box = (W - 48) * s["width"]
            size = min(
                100
                * box
                / max(
                    1,
                    digits(
                        "00" if s["stacked"] else "00:00" if s["colon"] else "0000", 100
                    )[1],
                ),
                0.62 * H / all_lines,
            )
            words = s["date"] or s["note"]
            left, y = (
                24 + (W - 48 - box) * s["x"],
                s["top"] * H + (28 if words else 0) + 32 + 12,
            )
            self.box = (left, y, box, size * all_lines)
            c.new_path()
            for i, t in enumerate(lines):
                l, tw, base = digits(t, size)
                c.save()
                c.translate(left + (box - tw) / 2, y + i * (line + 0.12) * size)
                c.scale(1, stretch)
                c.move_to(0, rise * size - base)
                PangoCairo.layout_path(c, l)
                c.restore()
            path = c.copy_path()
            c.new_path()
            a, b = tint(s["color"]), tint(s["color2"])
            if s["glow"]:
                for w in (16, 11, 7):
                    c.append_path(path)
                    c.set_source_rgba(a.red, a.green, a.blue, 0.16 * s["glow"])
                    c.set_line_width(w)
                    c.stroke()
            c.append_path(path)
            if s["material"] in ("glass", "frost"):
                c.save()
                c.clip()
                wall(1.12)
                c.paint()
                c.set_source_rgba(
                    a.red, a.green, a.blue, 0.3 if s["material"] == "glass" else 0.5
                )
                c.paint()
                c.append_path(path)
                light = cairo.LinearGradient(0, y - 10, 60, y + size * all_lines)
                light.add_color_stop_rgba(0, 1, 1, 1, 0.95)
                light.add_color_stop_rgba(1, 1, 1, 1, 0.45)
                c.set_source(light)
                c.set_line_width(5)
                c.stroke()
                c.restore()
            elif s["material"] == "outline":
                c.set_source_rgb(a.red, a.green, a.blue)
                c.set_line_width(2.5)
                c.stroke()
            elif s["material"] == "gradient":
                light = cairo.LinearGradient(
                    left, y, left + 0.3 * box, y + size * all_lines
                )
                light.add_color_stop_rgb(0, a.red, a.green, a.blue)
                light.add_color_stop_rgb(1, b.red, b.green, b.blue)
                c.set_source(light)
                c.fill()
            else:
                c.set_source_rgb(a.red, a.green, a.blue)
                c.fill()
        else:
            l, tw, base = text(time.strftime("%H\n%M", now), "Sans Bold", 110, 0)
            c.set_source_rgb(1, 1, 1)
            c.move_to(W / 2 - tw / 2, 150)
            PangoCairo.show_layout(c, l)
        if s["depth"] and self.cut:
            c.push_group()
            wall()
            c.paint()
            dim()
            c.pop_group_to_source()
            figure = c.get_source()
            c.push_group()
            Gdk.cairo_set_source_pixbuf(
                c,
                self.cut,
                W / 2 - self.cut.get_width() / 2,
                H / 2 - self.cut.get_height() / 2,
            )
            c.paint()
            shape = c.pop_group()
            c.set_source(figure)
            c.mask(shape)
        words = " · ".join(
            filter(
                None,
                (
                    time.strftime("%A, %-d %B", now)
                    if s["date"] or not s["big"]
                    else "",
                    s["note"] if s["big"] else "",
                ),
            )
        )
        l, tw, _ = text(words, "Sans Semi-Bold", 18, 0)
        c.set_source_rgb(1, 1, 1)
        c.move_to(
            24 + (W - 48 - tw) * (0.5 if s["width"] > 0.95 or not s["big"] else s["x"]),
            s["top"] * H + 2,
        )
        PangoCairo.show_layout(c, l)

    def show(self):
        """The controls follow the chosen animation."""
        self.busy = True
        for key, r in self.rows.items():
            v = self.s[key]
            if isinstance(r, Adw.ComboRow):
                r.set_selected(r.keys.index(v) if v in r.keys else 0)
            elif isinstance(r, Adw.SwitchRow):
                r.set_active(v)
            else:
                r.set_value(v)
        self.busy = False
        self.list()

    def list(self):
        now = next(
            (n for n, s in (*self.saved.items(), *PRESETS.items()) if s == self.s), None
        )
        names = [*self.saved, *PRESETS]
        if getattr(self, "shown", None) != names:
            self.shown = names
            self.buttons = []
            while c := self.names.get_first_child():
                self.names.remove(c)
            for n, s in (*self.saved.items(), *PRESETS.items()):
                b = Gtk.Button(label=n, css_classes=["pill"])
                b.connect("clicked", lambda b, s=s: self.choose(s))
                self.names.append(b)
                self.buttons.append((n, b))
        for n, b in self.buttons:
            (b.add_css_class if n == now else b.remove_css_class)("suggested-action")
        self.trash.set_sensitive(now in self.saved)

    def choose(self, s):
        self.s = dict(s)
        self.t0 = time.monotonic()
        self.write()
        self.show()

    def change(self, key, v):
        if self.busy or self.s[key] == v:
            return
        self.s[key] = v
        self.t0 = time.monotonic()
        self.write()
        self.list()

    def aim(self, x, y):
        k = self.area.get_width() / W
        self.s |= dict(
            start="point",
            x=round(min(1, max(0, x / k / W)), 3),
            y=round(min(1, max(0, y / k / H)), 3),
        )
        self.t0 = time.monotonic()
        self.write()
        self.show()

    def save_as(self, _):
        entry = Gtk.Entry(
            placeholder_text="Name", activates_default=True, max_length=30
        )
        d = Adw.AlertDialog(heading="Save this animation", extra_child=entry)
        d.add_response("no", "Cancel")
        d.add_response("ok", "Save")
        d.set_default_response("ok")
        d.set_close_response("no")
        d.set_response_appearance("ok", Adw.ResponseAppearance.SUGGESTED)

        def done(d, r):
            n = entry.get_text().strip()
            if r != "ok" or not n:
                return
            if n in PRESETS:
                return self.toast.add_toast(
                    Adw.Toast(title="A preset already has that name")
                )
            self.saved[n] = dict(self.s)
            self.shown = None
            self.write()
            self.list()

        d.connect("response", done)
        d.present(self.get_active_window())
        entry.grab_focus()

    def delete(self, _):
        n = next((n for n, s in self.saved.items() if s == self.s), None)
        if n is None:
            return
        gone = self.saved.pop(n)
        self.write()
        self.list()
        t = Adw.Toast(title=f"“{n}” deleted", button_label="Undo")
        t.connect(
            "button-clicked",
            lambda t: (self.saved.__setitem__(n, gone), self.write(), self.list()),
        )
        self.toast.add_toast(t)

    def draw(self, area, c, w, h):
        paint(
            c,
            w,
            self.s,
            ((time.monotonic() - self.t0) * 1000) % (self.s["ms"] + 1500) - 350,
        )


if __name__ == "__main__":
    sys.exit(App().run())
