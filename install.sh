#!/bin/sh
# curl -fsSL https://raw.githubusercontent.com/homek1llua/denial-theme-client/main/install.sh | sh
# In a function, so that a download that breaks off runs nothing.
main() {
    set -eu
    for tool in curl tar python3 patch denial-plugins; do
        command -v "$tool" >/dev/null || { echo "Missing: $tool. Please install it first; nothing was changed." >&2; exit 1; }
    done
    work=$(mktemp -d)
    trap 'rm -rf "$work"' EXIT
    echo "Downloading Theme Engine"
    curl -fsSL "${THEME_ENGINE_URL:-https://github.com/homek1llua/denial-theme-client/archive/refs/heads/main.tar.gz}" -o "$work/package.tar.gz"
    tar xzf "$work/package.tar.gz" -C "$work" --strip-components=1
    rm "$work/package.tar.gz"
    "$work/theme-engine" install </dev/null
    echo "To remove it again: open Theme Engine, or run ${XDG_DATA_HOME:-$HOME/.local/share}/theme-engine/package/theme-engine remove"
}
main
