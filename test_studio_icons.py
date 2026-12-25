#!/usr/bin/env python3
"""Unit tests for the pure parts of Theme Studio and Theme Icons: pose() math, presets.json integrity, icons CLI."""

import json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "files/bin"))


def test_pose_invariants():
    """pose() mirrors unlock_flight.dart: never NaN, opacity in [0,1], scale positive, None before the tile appears."""
    try:
        from theme_studio import pose
    except ImportError as e:
        print(f"skip pose: {e}")
        return
    import math

    data = json.loads((HERE / "files/data/presets.json").read_text())
    preset = next(v for v in data["PRESETS"].values() if v)
    s = (
        dict(
            start="place",
            x=0.5,
            y=0.5,
            order="near",
            stagger=0.0,
            fade=True,
            bounce=0.0,
            path="arc",
            arc=0.0,
            size=1.0,
            flip=False,
            spin=0.0,
            widgetsDrop=False,
        )
        | preset
    )
    for p in (0.0, 0.3, 0.6, 1.0):
        for drop in (0.0, 0.5, 1.0):
            out = pose(s, p, drop, 216.0, 480.0, 120.0, 120.0)
            if out is None:
                continue
            dx, dy, scale, angle, opacity, width = out
            assert all(
                math.isfinite(v) for v in (dx, dy, scale, angle, opacity, width)
            ), (s, p, drop, out)
            assert 0.0 <= opacity <= 1.0, (s, p, drop, opacity)
            assert scale > 0 and width > 0, (s, p, drop, scale, width)


def test_presets_integrity():
    """presets.json must be well-formed: every preset has timing and order; themes reference known faces."""
    data = json.loads((HERE / "files/data/presets.json").read_text())
    themes, faces, presets = data["THEMES"], data["FACES"], data["PRESETS"]
    for name, preset in presets.items():
        if not preset:
            continue  # special presets like Fingerprint burst carry no animation fields
        assert isinstance(preset.get("ms"), (int, float)) and preset["ms"] > 0, (
            f"{name}: bad ms"
        )
        assert preset.get("order") in (
            "near",
            "far",
            "middle",
            "top",
            "bottom",
            "random",
        ), f"{name}: bad order"
    for name, theme in themes.items():
        if not theme:
            continue
        if "face" in theme:
            assert theme["face"] in faces, f"{name}: unknown face {theme['face']}"


def test_icons_cli():
    """theme-icons --check must exit 0 on a clean machine."""
    done = subprocess.run(
        [str(HERE / "files/bin/theme-icons"), "--check"], capture_output=True, text=True
    )
    assert done.returncode == 0, done.stdout + done.stderr


if __name__ == "__main__":
    test_pose_invariants()
    test_presets_integrity()
    test_icons_cli()
    print("ok")
