"""Shared helpers for theme-engine tools: config paths, JSON load/save, env-var overrides."""
import json, os


def cache_dir():
    return os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache")


def data_dir():
    return os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")


def lib_paths():
    return os.environ.get("THEME_LIB_PATHS", "/opt/theme-studio/lib:/opt/wallpaper-depth/lib").split(":")


def load(path):
    try:
        d = json.load(open(path))
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def save(path, d):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".new", "w") as o:
        json.dump(d, o, indent=1)
    os.replace(path + ".new", path)
