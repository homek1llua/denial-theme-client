#!/bin/sh
# build.sh OUT: compiles the player of the live wallpapers
set -e
from=$(dirname "$(realpath "$0")"); work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
xml="$(pkg-config --variable=pkgdatadir wayland-protocols)/stable"
make() { wayland-scanner client-header "$1" "$work/$2.h"; wayland-scanner private-code "$1" "$work/$2.c"; }
make "$from/wlr-layer-shell-unstable-v1.xml" layer-shell
make "$xml/xdg-shell/xdg-shell.xml" xdg-shell
make "$xml/viewporter/viewporter.xml" viewporter
cc -O2 -I"$work" -o "$1.new" "$from/theme_live_player.c" "$work"/*.c $(pkg-config --cflags --libs wayland-client wayland-egl egl glesv2 libavcodec libavformat libavutil)
mv "$1.new" "$1"
