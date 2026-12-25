#!/usr/bin/env python3
from theme_common import cache_dir
"""wallpaper_depth.py mask FILE: cuts the subject out of a wallpaper, so Denial's lock screen can draw its clock behind it.
Writes lock-mask.png (alpha = subject, same shape as the wallpaper), then lock-mask.json naming the wallpaper.
wallpaper_depth.py background: paints the subject of that mask out of its wallpaper as lock-background.jpg, for the picture
behind a subject that moves with the phone, and says so in lock-mask.json. `mask` does it too."""

import json, os, sys

figure = os.path.join(
    os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"),
    "theme-engine",
    "figure",
)
if not os.path.exists(figure + "/isnet-anime.onnx"):
    figure = "/opt/wallpaper-depth"
sys.path.insert(0, figure + "/lib")
out = os.path.join(
    cache_dir(),
    "denial",
    "wallpaper_depth.py",
)


def background():
    import cv2, numpy as np
    from PIL import Image, ImageOps

    side = json.load(open(os.path.join(out, "lock-mask.json")))
    mask = np.asarray(Image.open(os.path.join(out, "lock-mask.png")).convert("RGBA"))[
        ..., 3
    ]
    if not (mask > 25).any():
        return
    h, w = mask.shape
    image = np.asarray(
        ImageOps.exif_transpose(Image.open(side["wallpaper"]))
        .convert("RGB")
        .resize((w, h), Image.LANCZOS)
    )
    # wider than the mask by what its soft edge and the outline of a drawing take
    grow = max(3, h // 160)
    wide = cv2.dilate(
        (mask > 12).astype(np.uint8) * 255,
        cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * grow + 1,) * 2),
    )
    # only a strip along the edge ever shows, so a small picture is enough for what is made up
    k = 480 / max(h, w)
    small = (max(1, round(w * k)), max(1, round(h * k)))
    hole = cv2.dilate(
        (cv2.resize(wide, small, interpolation=cv2.INTER_AREA) > 0).astype(np.uint8),
        np.ones((3, 3), np.uint8),
    )
    made = cv2.inpaint(
        cv2.resize(image, small, interpolation=cv2.INTER_AREA),
        hole,
        4,
        cv2.INPAINT_TELEA,
    )
    made = cv2.resize(
        cv2.GaussianBlur(made, (0, 0), 1), (w, h), interpolation=cv2.INTER_CUBIC
    )
    a = cv2.GaussianBlur(wide, (0, 0), grow / 3)[..., None].astype(np.float32) / 255
    Image.fromarray((image * (1 - a) + made * a).astype(np.uint8)).save(
        os.path.join(out, "lock-background.jpg.new"), "JPEG", quality=93
    )
    os.replace(
        os.path.join(out, "lock-background.jpg.new"),
        os.path.join(out, "lock-background.jpg"),
    )
    with open(os.path.join(out, "lock-mask.json.new"), "w") as f:
        json.dump(side | {"background": True}, f)
    os.replace(f.name, os.path.join(out, "lock-mask.json"))


if sys.argv[1:] == ["background"]:
    sys.exit(background())
if len(sys.argv) != 3 or sys.argv[1] != "mask":
    sys.exit(__doc__)
if not os.path.exists(
    os.environ.get("WALLPAPER_DEPTH_MODEL", figure + "/isnet-anime.onnx")
):
    sys.exit("no model: theme-engine figure gets it")
import numpy as np, onnxruntime as ort
from PIL import Image, ImageOps

wallpaper = os.path.abspath(sys.argv[2])
image = ImageOps.exif_transpose(Image.open(wallpaper)).convert("RGB")
N = 1024
fit = N / max(image.size)
w, h = (max(1, round(s * fit)) for s in image.size)
x = np.zeros((N, N, 3), np.float32)
left, top = (N - w) // 2, (N - h) // 2
x[top : top + h, left : left + w] = (
    np.asarray(image.resize((w, h), Image.LANCZOS), np.float32) / 255
)
o = ort.SessionOptions()
o.intra_op_num_threads = 4
o.enable_cpu_mem_arena = False
s = ort.InferenceSession(
    os.environ.get("WALLPAPER_DEPTH_MODEL", figure + "/isnet-anime.onnx"),
    o,
    providers=["CPUExecutionProvider"],
)
m = s.run(None, {s.get_inputs()[0].name: x.transpose(2, 0, 1)[None]})[0][0, 0][
    top : top + h, left : left + w
]
m = np.clip((m - 0.1) / 0.8, 0, 1)
found = (
    float((m > 0.5).mean()) > 0.01
)  # otherwise there is no subject, and an empty mask hides nothing
scale = min(1, 2400 / max(image.size))
size = tuple(max(1, round(v * scale)) for v in image.size)
a = Image.fromarray((m * 255 * found).astype(np.uint8)).resize(size, Image.BICUBIC)
os.makedirs(out, exist_ok=True)
mask = Image.new("RGBA", size, (255, 255, 255, 0))
mask.putalpha(a)
for name, save in (
    ("lock-mask.png", lambda f: mask.save(f, "PNG", compress_level=1)),
    (
        "lock-mask.json",
        lambda f: f.write(json.dumps({"wallpaper": wallpaper}).encode()),
    ),
):
    with open(os.path.join(out, name + ".new"), "wb") as f:
        save(f)
    os.replace(f.name, os.path.join(out, name))
try:
    background()
except Exception as e:
    print("no background:", e, file=sys.stderr)  # the cut-out works without it
if os.environ.get("WALLPAPER_DEPTH_MAP"):
    try:
        import numpy as np, onnxruntime as ort
        from PIL import Image, ImageOps

        da3 = os.environ.get("DA3_MODEL", figure + "/depth-anything-3-small.onnx")
        if os.path.exists(da3):
            image = ImageOps.exif_transpose(Image.open(wallpaper)).convert("RGB")
            N = 518
            fit = N / max(image.size)
            w, h = (max(1, round(s * fit)) for s in image.size)
            x = np.zeros((N, N, 3), np.float32)
            left, top = (N - w) // 2, (N - h) // 2
            x[top : top + h, left : left + w] = (
                np.asarray(image.resize((w, h), Image.LANCZOS), np.float32) / 255
            )
            o = ort.SessionOptions()
            o.intra_op_num_threads = 4
            o.enable_cpu_mem_arena = False
            s = ort.InferenceSession(da3, o, providers=["CPUExecutionProvider"])
            d = s.run(None, {s.get_inputs()[0].name: x.transpose(2, 0, 1)[None, None]})[
                0
            ][0, 0][top : top + h, left : left + w]
            d = (d - d.min()) / max(1e-6, d.max() - d.min())
            Image.fromarray((d * 65535).astype(np.uint16)).resize(
                size, Image.BICUBIC
            ).save(os.path.join(out, "depth-map.png.new"), "PNG", compress_level=1)
            os.replace(
                os.path.join(out, "depth-map.png.new"),
                os.path.join(out, "depth-map.png"),
            )
            with open(os.path.join(out, "lock-mask.json.new"), "w") as f:
                json.dump(
                    json.load(open(os.path.join(out, "lock-mask.json")))
                    | {"depth": True, "depth-scale": 1.0},
                    f,
                )
            os.replace(f.name, os.path.join(out, "lock-mask.json"))
    except Exception as e:
        print("no depth map:", e, file=sys.stderr)
