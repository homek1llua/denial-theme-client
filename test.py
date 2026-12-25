#!/usr/bin/env python3
"""python3 test.py DENIAL_SOURCES: install, off, on, failures and remove, against a stand-in plugin manager in a temporary home."""

import json, os, subprocess, sys, tempfile
from pathlib import Path

here, sources = Path(__file__).resolve().parent, Path(sys.argv[1]).resolve()
base = Path(tempfile.mkdtemp())
runtime, fake = base / "runtime", base / "bin"
runtime.mkdir(), fake.mkdir()
for part in ("plugins", "packages", "LICENSE"):
    subprocess.run(["cp", "-a", sources / part, runtime], check=True)
(fake / "denial-plugins").write_text(f"""#!{sys.executable}
import json, sys
from pathlib import Path
f = Path({str(base)!r}) / 'selection.json'; stock = {str(runtime)!r} + '/plugins/'
S = json.loads(f.read_text()); a = sys.argv[1:]; at = '.'
while a[0] in ('--path', '--ref'): at = a[1] if a[0] == '--path' else at; a = a[2:]
c = a[0]
if c == 'list': print(json.dumps({{'plugins': [{{'name': n, 'source': s, 'selected': True}} for n, s in S.items()]}}))
elif c == 'prepare': print(json.dumps({{'runtime': {str(runtime)!r}}}))
elif c == 'add':
    git = a[1].startswith('http'); assert git or Path(a[1], 'pubspec.yaml').exists(), a
    S[Path(at if git else a[1]).name] = {{'kind': 'git' if git else 'local', 'location': a[1], 'path': at}}
elif c == 'remove':
    if a[1] not in S: sys.exit('not selected')
    del S[a[1]]
elif c == 'defaults': S = {{n: {{'kind': 'local', 'location': stock + n, 'path': '.'}} for n in ('denial_desktop', 'denial_top_bar', 'denial_launcher', 'denial_clock', 'denial_pets')}}
elif c == 'apply' and (f.parent / 'break').exists(): sys.exit('compile error')
elif c == 'status': print('Your plugins are running')
f.write_text(json.dumps(S))
""")
(fake / "denial-plugins").chmod(0o755)
env = os.environ | {
    "XDG_CONFIG_HOME": str(base / "config"),
    "PATH": f"{fake}:{os.environ['PATH']}",
    "XDG_DATA_HOME": str(base / "data"),
    "XDG_RUNTIME_DIR": str(base),
}
kind = lambda n: {"kind": "local", "location": f"{runtime}/plugins/{n}", "path": "."}
# a user without the clock, and with a plugin of somebody else
start = {
    n: kind(n)
    for n in ("denial_desktop", "denial_top_bar", "denial_launcher", "denial_pets")
} | {
    "denial_taskbar": {
        "kind": "git",
        "location": "https://example.org/p.git",
        "path": "plugins/denial_taskbar",
    }
}
(base / "selection.json").write_text(json.dumps(start))
now = lambda: json.loads((base / "selection.json").read_text())


def run(*args, ok=True, program=here / "theme-engine"):
    done = subprocess.run([program, *args], env=env, capture_output=True, text=True)
    assert (done.returncode == 0) == ok, done.stdout + done.stderr
    return done.stdout + done.stderr


home = base / "data/theme-engine"
(base / "break").touch()
assert (
    "compile error" in run("install", ok=False)
    and now() == start
    and not (home / "shell").exists()
    and "Not installed" in run("status")
)
(base / "break").unlink()
run("install")
assert (home / "package/files/bin/theme_live_player").exists() == (
    base / "config/autostart/org.themeengine.LiveWallpaper.desktop"
).exists()
assert (
    "denial_clock" not in now()
    and now()["denial_taskbar"] == start["denial_taskbar"]
    and str(home) in now()["denial_lock_studio"]["location"]
)
assert (
    home / "shell/plugins/denial_desktop/lib/src/widgets/island.dart"
).exists() and "Turned on" in run("status")
assert not (
    runtime / "plugins/denial_desktop/lib/src/widgets/island.dart"
).exists()  # Denial's own files stay as they were
own = home / "package/theme-engine"
(
    run("off", program=own),
    run("on", program=own),
    run("install", program=own),
)  # as after an update
(base / "break").touch()
before = now()
run("install", ok=False, program=own), run("remove", ok=False, program=own)
assert now() == before and (home / "shell").exists()
(base / "break").unlink()
# an update that our changes do not fit
file = runtime / "plugins/denial_desktop/lib/denial_desktop.dart"
text = file.read_text()
file.write_text("// all new\n")
assert (
    "Nothing was changed" in run("install", ok=False, program=own)
    and now() == before
    and (home / "shell").exists()
)
file.write_text(text)
run("remove", program=own)
assert (
    now() == start
    and not home.exists()
    and not list((base / "data/applications").iterdir())
    and not list((base / "config").glob("autostart/*"))
)

# a failure to open is shown, with the reason and the command to fix it
(fake / "zenity").write_text(f'#!/bin/sh\nprintf "%s\\n" "$@" > {base}/shown\n')
(fake / "zenity").chmod(0o755)
(base / "none").mkdir()
(base / "none/gi.py").write_text(
    "raise ModuleNotFoundError(\"No module named 'gi'\")\n"
)
env |= {"PYTHONPATH": str(base / "none"), "XDG_CACHE_HOME": str(base / "cache")}
for name in ("studio", "window"):
    run("launch", name, ok=False)
    assert (
        "No module named 'gi'" in (base / "shown").read_text()
        and "install" in (base / "shown").read_text()
    )
    (base / "shown").unlink()
print("ok")
