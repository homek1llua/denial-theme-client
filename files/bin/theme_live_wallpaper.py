#!/usr/bin/env python3
from theme_common import cache_dir
"""Live wallpapers for Denial, with a subject that stands in front of the lock screen's clock.
theme_live_wallpaper.py import FILE [FOCUS]     make a wallpaper of a video or GIF; FOCUS 0 to 1: which part of a wide one, left to right
theme_live_wallpaper.py use NAME | off          show it, or none
theme_live_wallpaper.py list | remove NAME
theme_live_wallpaper.py mask NAME               track the subject through the video: from keys/, or found by itself
theme_live_wallpaper.py frame NAME N FILE       save one frame, and the subject in it as FILE.mask.png
theme_live_wallpaper.py smart PICTURE STROKE OUT   what the stroke was drawn over, cut out along its edges
theme_live_wallpaper.py run                     for the session: keeps the player running"""

import fcntl, glob, json, os, re, shutil, signal, subprocess, sys, tempfile, time, zlib

FIGURE = os.path.join(
    os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"),
    "theme-engine",
    "figure",
)
if not os.path.exists(FIGURE + "/isnet-anime.onnx"):
    FIGURE = "/opt/wallpaper-depth"
sys.path.insert(0, FIGURE + "/lib")
HERE = os.path.dirname(os.path.realpath(__file__))
PLAYER, MODEL = (
    HERE + "/theme_live_player",
    os.environ.get("WALLPAPER_DEPTH_MODEL", FIGURE + "/isnet-anime.onnx"),
)
HOME = os.path.expanduser("~")
BASE = os.path.join(
    os.environ.get("XDG_DATA_HOME") or HOME + "/.local/share", "denial", "live"
)
CONFIG = os.path.join(os.environ.get("XDG_CONFIG_HOME") or HOME + "/.config", "denial")
FILE = CONFIG + "/live-wallpaper.json"
STATE = os.path.join(
    os.environ.get("XDG_STATE_HOME") or HOME + "/.local/state", "denial", "wallpaper"
)
DEPTH = os.path.join(
    cache_dir(), "denial", "wallpaper_depth.py"
)


def screen():
    """the built-in screen's size, or the first one's, at most 2400 long; a usual phone's where the system does not tell"""
    found = []
    for d in sorted(
        glob.glob("/sys/class/drm/card*-*"),
        key=lambda d: not re.search("DSI|eDP|LVDS", d),
    ):
        try:
            if open(d + "/status").read().strip() == "connected":
                found += re.findall(r"^(\d+)x(\d+)", open(d + "/modes").read())[:1]
        except OSError:
            pass
    w, h = map(int, found[0]) if found else (1080, 2400)
    k = min(1, 2400 / max(w, h))
    return round(w * k / 4) * 4, round(h * k / 4) * 4


W, H = screen()
MW, MH, FW, FH = (
    W // 2,
    H // 2,
    W // 4,
    H // 4,
)  # the screen, the mask, and where movement is measured
SECONDS, FPS = 60, 30


def load(path):
    try:
        d = json.load(open(path))
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def save(path, d):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".new", "w") as f:
        json.dump(d, f, indent=1)
    os.replace(path + ".new", path)


def alive(pid):
    try:
        return (
            b"theme_live_wallpaper.py" in open(f"/proc/{int(pid)}/cmdline", "rb").read()
        )
    except (OSError, TypeError, ValueError):
        return False


def folder(name):
    if not re.fullmatch(r"[\w. -]+", name) or name.startswith("."):
        sys.exit("no such wallpaper")
    d = os.path.join(BASE, name)
    if not os.path.isdir(d):
        sys.exit("no such wallpaper")
    return d


def stills(home=None, lock=None):
    """Denial's own pictures. They stay beneath the video: glass, the always-on screen and the clock's preview use them."""
    state, settings = load(STATE), load(CONFIG + "/settings.json")
    old = state.get("all"), settings.get("lockScreen", {}).get("wallpaper")
    if home is None:
        return old
    if home != old[0]:
        save(
            STATE, state | {"all": home or "", "outputs": None}
        )  # empty is Denial's own one
    if lock != old[1]:
        screen = settings.setdefault("lockScreen", {})
        screen.pop("wallpaper", None)
        if lock:
            screen["wallpaper"] = lock
        save(CONFIG + "/settings.json", settings)
    return old


def poster(name):
    return "file:" + os.path.join(BASE, name, "poster.jpg")


def use(name):
    folder(name)
    now = load(FILE)
    os.makedirs(CONFIG, exist_ok=True)
    if not now.get("name"):
        now["before"] = stills()
        os.makedirs(BASE + "/.before", exist_ok=True)
        for f in ("lock-mask.png", "lock-mask.json"):
            os.path.exists(f"{DEPTH}/{f}") and shutil.copy(
                f"{DEPTH}/{f}", BASE + "/.before"
            )
    stills(poster(name), poster(name))
    save(FILE, now | {"name": name})
    still_mask(name)
    if subprocess.run(
        ["pgrep", "-f", "theme_live_wallpaper.py run$"], capture_output=True
    ).returncode:
        subprocess.Popen(
            [sys.executable, os.path.realpath(__file__), "run"],
            start_new_session=True,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )


def off():
    now = load(FILE)
    home, lock = now.get("before") or (None, None)
    save(FILE, {"name": ""})
    if now.get("name") and "before" in now:
        stills(home or "", lock)
        if os.path.exists(BASE + "/.before/lock-mask.json"):
            for f in ("lock-mask.png", "lock-mask.json"):
                shutil.copy(f"{BASE}/.before/{f}", f"{DEPTH}/{f}.new")
                os.replace(f"{DEPTH}/{f}.new", f"{DEPTH}/{f}")


def still_mask(name):
    """the first frame's subject, for the picture beneath the video"""
    d = folder(name)
    if load(FILE).get("name") != name or not os.path.exists(d + "/mask.mp4"):
        return
    os.makedirs(DEPTH, exist_ok=True)
    ffmpeg(
        "-i",
        d + "/mask.mp4",
        "-f",
        "lavfi",
        "-i",
        f"color=white:s={MW}x{MH}",
        "-filter_complex",
        "[0]format=gray[a];[1]format=rgb24[b];[b][a]alphamerge",
        "-frames:v",
        "1",
        "-f",
        "image2",
        "-c:v",
        "png",
        "-update",
        "1",
        DEPTH + "/lock-mask.png.new",
    )
    os.replace(DEPTH + "/lock-mask.png.new", DEPTH + "/lock-mask.png")
    save(DEPTH + "/lock-mask.json", {"wallpaper": poster(name)[5:]})


def ffmpeg(*a):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-nostdin", "-y", *a], check=True)


def coder(crf):
    """some distributions leave x264 out of ffmpeg; mpeg4 is in all of them"""
    if (
        " libx264 "
        in subprocess.run(
            ["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True
        ).stdout
    ):
        return [
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-tune",
            "fastdecode",
            "-crf",
            str(crf),
            "-bf",
            "0",
            "-g",
            "30",
        ]
    return ["-c:v", "mpeg4", "-q:v", "3", "-bf", "0", "-g", "30"]


def progress(d, share, text):
    save(
        d + "/progress.json",
        {"share": round(share, 3), "text": text, "pid": os.getpid()},
    )


def bring(path, focus=0.5):
    if not os.path.exists(PLAYER):
        sys.exit(
            "Live wallpapers need more packages: run the Theme Engine install command again, it names them"
        )
    os.makedirs(BASE, exist_ok=True)
    stem = (
        re.sub(
            r"[^\w-]+", "-", os.path.splitext(os.path.basename(path))[0], flags=re.ASCII
        ).strip("-")[:40]
        or "video"
    )
    name, n = stem, 2
    while os.path.exists(os.path.join(BASE, name)):
        name = f"{stem}-{n}"
        n += 1
    d = os.path.join(BASE, "." + name)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d + "/keys")
    try:
        ffmpeg(
            "-t",
            str(SECONDS),
            "-i",
            path,
            "-an",
            "-vf",
            f"fps='min({FPS},source_fps)',scale={W}:{H}:force_original_aspect_ratio=increase:out_color_matrix=bt709:out_range=tv,crop={W}:{H}:(iw-ow)*{min(1, max(0, float(focus)))}:(ih-oh)/2,format=yuv420p",
            *coder(19),
            "-colorspace",
            "bt709",
            "-movflags",
            "+faststart",
            d + "/video.mp4",
        )
        ffmpeg("-i", d + "/video.mp4", "-frames:v", "1", "-q:v", "2", d + "/poster.jpg")
        s = json.loads(
            subprocess.run(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-count_packets",
                    "-select_streams",
                    "v",
                    "-show_entries",
                    "stream=nb_read_packets,avg_frame_rate",
                    "-of",
                    "json",
                    d + "/video.mp4",
                ],
                capture_output=True,
                text=True,
                check=True,
            ).stdout
        )["streams"][0]
        a, b = s["avg_frame_rate"].split("/")
        save(
            d + "/info.json",
            {
                "frames": int(s["nb_read_packets"]),
                "fps": round(int(a) / int(b), 3),
                "auto": True,
            },
        )
        os.rename(d, os.path.join(BASE, name))
    except BaseException:
        shutil.rmtree(d, ignore_errors=True)
        raise
    return name


def frames(video, w, h, fmt, channels):
    """every picture of a video, as arrays"""
    import numpy as np

    p = subprocess.Popen(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-nostdin",
            "-i",
            video,
            "-vf",
            f"scale={w}:{h}",
            "-f",
            "rawvideo",
            "-pix_fmt",
            fmt,
            "-",
        ],
        stdout=subprocess.PIPE,
    )
    size = w * h * channels
    while len(b := p.stdout.read(size)) == size:
        yield np.frombuffer(b, np.uint8).reshape(
            (h, w, channels) if channels > 1 else (h, w)
        )
    p.wait()


class Finder:
    """the subject of one picture, from the model the still wallpapers use"""

    def __init__(self):
        import onnxruntime as ort

        o = ort.SessionOptions()
        o.intra_op_num_threads = 4
        o.enable_cpu_mem_arena = False
        self.s = ort.InferenceSession(MODEL, o, providers=["CPUExecutionProvider"])

    def __call__(self, rgb):
        import cv2, numpy as np

        n = 1024
        h, w = rgb.shape[:2]
        k = n / max(w, h)
        tw, th = round(w * k), round(h * k)
        left, top = (n - tw) // 2, (n - th) // 2
        x = np.zeros((n, n, 3), np.float32)
        x[top : top + th, left : left + tw] = (
            cv2.resize(rgb, (tw, th), interpolation=cv2.INTER_AREA) / 255
        )
        m = self.s.run(None, {self.s.get_inputs()[0].name: x.transpose(2, 0, 1)[None]})[
            0
        ][0, 0][top : top + th, left : left + tw]
        return cv2.resize(np.clip((m - 0.1) / 0.8, 0, 1), (MW, MH))


class SystemFinder:
    """the same from the wallpaper_depth.py that Denial's phone system brings, which runs on the graphics chip"""

    def __init__(self, program):
        self.program = program

    def __call__(self, rgb):
        import cv2, numpy as np

        with tempfile.TemporaryDirectory() as d:
            cv2.imwrite(d + "/frame.png", rgb[..., ::-1])
            subprocess.run(
                [self.program, "mask", d + "/frame.png"],
                env=os.environ | {"XDG_CACHE_HOME": d},
                check=True,
                capture_output=True,
            )
            return cv2.resize(
                cv2.imread(
                    d + "/denial/wallpaper_depth.py/lock-mask.png", cv2.IMREAD_UNCHANGED
                )[..., 3].astype(np.float32)
                / 255,
                (MW, MH),
            )


def finder():
    """who can find a figure here: ours, the system's, or nobody"""
    if os.path.exists(MODEL):
        return Finder
    theirs = shutil.which("wallpaper_depth.py")
    return (
        (lambda: SystemFinder(theirs))
        if theirs and os.path.dirname(os.path.realpath(theirs)) != HERE
        else None
    )


def track(grey, keys):
    """The subject in every frame from the frames where it is known. Between two of them it follows the movement from both sides; the nearer one counts more."""
    import cv2, numpy as np

    n = len(grey)
    at = sorted(keys)
    pack = lambda m: zlib.compress((m * 255).astype(np.uint8).tobytes(), 1)
    unpack = lambda b: (
        np.frombuffer(zlib.decompress(b), np.uint8).reshape(MH, MW).astype(np.float32)
        / 255
    )  # a minute of plain masks would not fit in memory
    if not at:
        for _ in range(n):
            yield np.zeros((MH, MW), np.float32)
        return
    flow = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST)
    gy, gx = np.mgrid[0:MH, 0:MW].astype(np.float32)

    def move(mask, to, of):
        """[mask] of frame [of], as it lies in frame [to]"""
        f = cv2.resize(flow.calc(grey[to], grey[of], None), (MW, MH))
        # snapped to the picture's edges at every step, otherwise the outline drifts away within a second
        return tidy(
            cv2.remap(
                mask,
                gx + f[..., 0] * MW / FW,
                gy + f[..., 1] * MH / FH,
                cv2.INTER_LINEAR,
                borderMode=cv2.BORDER_REPLICATE,
            ),
            grey[to],
        )

    for a, b in zip([None, *at], [*at, n]):
        back = {}  # from the known frame after these, towards the one before
        if b < n:
            m = keys[b]
            for t in range(b - 1, -1 if a is None else a, -1):
                m = move(m, t, t + 1)
                back[t] = pack(m)
        if a is not None:
            m = keys[a]
            yield m
        for t in range(0 if a is None else a + 1, b):
            if a is None:
                yield unpack(back[t])
                continue
            m = move(m, t, t - 1)
            k = (t - a) / (b - a)
            yield m * (1 - k) + unpack(back[t]) * k if b < n else m


def tidy(mask, grey):
    """snaps the soft edge of a mask to the edges of the picture (a guided filter)"""
    import cv2, numpy as np

    g = cv2.resize(grey, (MW, MH)).astype(np.float32) / 255
    box = lambda v: cv2.boxFilter(v, -1, (13, 13))
    mg, mm = box(g), box(mask)
    a = (box(g * mask) - mg * mm) / (box(g * g) - mg * mg + 1e-3)
    return np.clip((box(a) * g + box(mm - a * mg) - 0.15) / 0.7, 0, 1)


def key_masks(d):
    import cv2, numpy as np

    return {
        int(os.path.basename(f)[:-4]): cv2.resize(
            cv2.imread(f, cv2.IMREAD_GRAYSCALE), (MW, MH)
        ).astype(np.float32)
        / 255
        for f in glob.glob(d + "/keys/*.png")
    }


def mask(name):
    import numpy as np

    d = folder(name)
    info = load(d + "/info.json")
    os.nice(5)
    other = load(d + "/progress.json").get("pid")
    if alive(other):
        os.kill(other, signal.SIGTERM)  # it works from an older selection
    try:
        progress(d, 0, "Reading the video")
        grey = list(frames(d + "/video.mp4", FW, FH, "gray", 1))
        n = len(grey)
        keys = {k: v for k, v in key_masks(d).items() if k < n}
        begin = 0.0
        if not keys and not finder():
            return  # nothing painted, and nobody to look for it
        if info.get("auto", True) and finder():
            # the model takes seconds for one picture, so it sees a few of them, away from those drawn by hand
            every = max(6, -(-n // 24))
            ask = [
                t
                for t in range(0, n, every)
                if all(abs(t - k) >= every * 0.6 for k in keys)
            ]
            os.makedirs(d + "/found", exist_ok=True)
            missing = [t for t in ask if not os.path.exists(f"{d}/found/{t:05}.npy")]
            begin = 0.7 if missing else 0.0
            if missing:
                find = finder()()
                left = set(missing)
                done = 0
                for t, rgb in enumerate(frames(d + "/video.mp4", MW, MH, "rgb24", 3)):
                    if t in left:
                        np.save(
                            f"{d}/found/{t:05}.npy", (find(rgb) * 255).astype(np.uint8)
                        )
                        done += 1
                        progress(d, 0.7 * done / len(missing), "Finding the figure")
                del find
            found = {
                t: np.load(f"{d}/found/{t:05}.npy").astype(np.float32) / 255
                for t in ask
            }
            keys |= (
                found
                if max([float((m > 0.5).mean()) for m in found.values()], default=0)
                > 0.01
                else {}
            )
        p = subprocess.Popen(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-y",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "gray",
                "-s",
                f"{MW}x{MH}",
                "-r",
                str(info["fps"]),
                "-i",
                "-",
                *coder(17),
                "-vf",
                "scale=out_range=tv,format=yuv420p",
                d + "/mask.new.mp4",
            ],
            stdin=subprocess.PIPE,
        )
        for t, m in enumerate(track(grey, keys)):
            p.stdin.write((tidy(m, grey[t]) * 255).astype(np.uint8).tobytes())
            progress(d, begin + (1 - begin) * t / n, "Following it through the video")
        p.stdin.close()
        if p.wait():
            sys.exit("the mask could not be written")
        os.replace(d + "/mask.new.mp4", d + "/mask.mp4")
        still_mask(name)
        if load(FILE).get("name") == name:
            poke(signal.SIGHUP)
    finally:
        load(d + "/progress.json").get("pid") == os.getpid() and os.remove(
            d + "/progress.json"
        )


def smart(picture, stroke, out):
    """GrabCut around the stroke; what hangs together with it is the answer"""
    import cv2, numpy as np

    rgb = cv2.imread(picture)
    k = max(MW, MH) / max(rgb.shape[:2])
    w, h = round(rgb.shape[1] * k), round(rgb.shape[0] * k)
    rgb = cv2.resize(rgb, (w, h), interpolation=cv2.INTER_AREA)
    s = cv2.resize(cv2.imread(stroke, cv2.IMREAD_GRAYSCALE), (w, h)) > 60
    answer = np.zeros((h, w), np.uint8)
    if s.any():
        ys, xs = np.where(s)
        grow = max(60, int(0.6 * max(np.ptp(xs), np.ptp(ys))))
        x0, x1, y0, y1 = (
            max(0, xs.min() - grow),
            min(w, xs.max() + grow),
            max(0, ys.min() - grow),
            min(h, ys.max() + grow),
        )
        part, line = rgb[y0:y1, x0:x1], s[y0:y1, x0:x1].astype(np.uint8)
        near = cv2.dilate(line, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31)))
        m = np.full(line.shape, cv2.GC_PR_BGD, np.uint8)
        m[near > 0] = cv2.GC_PR_FGD
        m[line > 0] = cv2.GC_FGD
        e = 3
        for side, edge in (
            ((slice(0, e), slice(None)), y0),
            ((slice(-e, None), slice(None)), h - y1),
            ((slice(None), slice(0, e)), x0),
            ((slice(None), slice(-e, None)), w - x1),
        ):
            if edge > 0:
                m[side] = np.where(m[side] == cv2.GC_FGD, cv2.GC_FGD, cv2.GC_BGD)
        if not (m == cv2.GC_BGD).any():
            m[near == 0] = cv2.GC_BGD
        cv2.grabCut(
            part,
            m,
            None,
            np.zeros((1, 65)),
            np.zeros((1, 65)),
            5,
            cv2.GC_INIT_WITH_MASK,
        )
        front = np.isin(m, (cv2.GC_FGD, cv2.GC_PR_FGD)).astype(np.uint8)
        _, parts = cv2.connectedComponents(front)
        front = np.isin(parts, np.setdiff1d(np.unique(parts[line > 0]), 0)).astype(
            np.uint8
        )
        front = cv2.morphologyEx(front, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        answer[y0:y1, x0:x1] = cv2.GaussianBlur(front * 255, (0, 0), 1.2)
    cv2.imwrite(out, answer)


def frame(name, n, path):
    d = folder(name)
    n = int(n)
    fps = load(d + "/info.json")["fps"]
    for video, to in (("video.mp4", path), ("mask.mp4", path + ".mask.png")):
        if os.path.exists(to):
            os.remove(to)
        if os.path.exists(f"{d}/{video}"):
            ffmpeg(
                "-ss",
                str(max(0, (n - 0.5) / fps)),
                "-i",
                f"{d}/{video}",
                "-frames:v",
                "1",
                "-q:v",
                "2",
                "-update",
                "1",
                to,
            )
    key = f"{d}/keys/{n:05}.png"
    if os.path.exists(key):
        shutil.copy(key, path + ".mask.png")


def poke(what):
    subprocess.run(
        ["pkill", f"-{int(what)}", "-x", "theme_live_playe"]
    )  # the system keeps 15 letters of a name


def desktop():
    """the desktop's settings, the graphics driver's among them; nothing while there is none"""
    pid = subprocess.run(
        ["pgrep", "-o", "-x", "deniald"], capture_output=True, text=True
    ).stdout.strip()
    try:
        return (
            dict(
                v.split("=", 1)
                for v in open(f"/proc/{pid}/environ").read().split("\0")
                if "=" in v
            )
            if pid
            else None
        )
    except OSError:
        return dict(
            os.environ
        )  # it keeps its own to itself; ours came from the same session


def run():
    """The player, for as long as there is a desktop. It starts again when another wallpaper is chosen."""
    one = open(
        (os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}")
        + "/theme_live_wallpaper.py.lock",
        "w",
    )
    try:
        fcntl.flock(one, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return
    child = now = None
    pause = 1
    began = gone = 0

    def stop(*_):
        child and child.terminate()
        sys.exit()

    signal.signal(signal.SIGTERM, stop)
    while gone < 20:
        env = desktop()
        gone = 0 if env else gone + 1
        name = load(FILE).get("name") or ""
        # another picture was chosen in Denial itself
        if name and load(STATE).get("all") not in (None, poster(name)):
            save(FILE, {"name": ""})
            name = ""
        want = (
            (
                name,
                str(
                    load(CONFIG + "/settings.json")
                    .get("lockScreen", {})
                    .get("dimAmount", 0.24)
                ),
            )
            if env and os.path.exists(f"{BASE}/{name}/video.mp4") and name
            else None
        )  # .24 is Denial's own default
        if child and (want != now or child.poll() is not None):
            if child.poll() is None:
                child.terminate()
                child.wait()
            elif want == now:
                time.sleep(pause)
                pause = min(
                    60, pause * 2
                )  # it cannot play; no use in trying every second
            child = None
        if want and not child:
            runtime = env.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}"
            screens = sorted(
                f for f in os.listdir(runtime) if re.fullmatch(r"wayland-\d+", f)
            )
            if screens:
                child = subprocess.Popen(
                    [
                        PLAYER,
                        f"{BASE}/{want[0]}/video.mp4",
                        f"{BASE}/{want[0]}/mask.mp4",
                        want[1],
                    ],
                    env=env
                    | {
                        "XDG_RUNTIME_DIR": runtime,
                        "WAYLAND_DISPLAY": os.environ.get("WAYLAND_DISPLAY")
                        or screens[-1],
                    },
                )
                now = want
                began = time.time()
        if child and time.time() - began > 60:
            pause = 1
        time.sleep(1)
    if child:
        child.terminate()


def main(a):
    if a[:1] == ["import"] and len(a) in (2, 3):
        print(bring(*a[1:]))
    elif a[:1] == ["use"] and len(a) == 2:
        use(a[1])
    elif a == ["off"]:
        off()
    elif a == ["list"]:
        print(
            "\n".join(
                sorted(
                    n
                    for n in (os.listdir(BASE) if os.path.isdir(BASE) else [])
                    if not n.startswith(".")
                )
            )
        )
    elif a[:1] == ["remove"] and len(a) == 2:
        d = folder(a[1])
        if load(FILE).get("name") == a[1]:
            off()
        shutil.rmtree(d)
    elif a[:1] == ["mask"] and len(a) == 2:
        mask(a[1])
    elif a[:1] == ["frame"] and len(a) == 4:
        frame(*a[1:])
    elif a[:1] == ["smart"] and len(a) == 4:
        smart(*a[1:])
    elif a == ["run"]:
        run()
    elif a == ["check"]:
        check()
    else:
        sys.exit(__doc__)


def check():
    """a bright square that moves over noise is still covered by its tracked mask, from one key and from two"""
    import cv2, numpy as np

    r = np.random.default_rng(1)
    back = cv2.GaussianBlur(r.integers(0, 90, (FH, FW)).astype(np.uint8), (0, 0), 2)
    face = cv2.GaussianBlur(r.integers(120, 255, (120, 80)).astype(np.uint8), (0, 0), 2)
    grey, truth = [], []
    for t in range(40):
        g = back.copy()
        x, y = 40 + 3 * t, 200 + int(40 * np.sin(t / 6))
        g[y : y + 120, x : x + 80] = face
        grey.append(g)
        m = np.zeros((FH, FW), np.float32)
        m[y : y + 120, x : x + 80] = 1
        truth.append(cv2.resize(m, (MW, MH)))
    for keys in ([0], [0, 39], [20]):
        out = list(track(grey, {k: truth[k] for k in keys}))
        assert len(out) == 40
        for t in (5, 20, 35):
            a, b = tidy(out[t], grey[t]) > 0.5, truth[t] > 0.5
            iou = (a & b).sum() / (a | b).sum()
            assert iou > 0.85, (keys, t, iou)
    print("ok")


if __name__ == "__main__":
    main(sys.argv[1:])
