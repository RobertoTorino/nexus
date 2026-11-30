#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Nexus Deps' Update for Xtreme Download Manager (system.py's check_xdm):
#
#   xdm_update.sh URL SHA256 FOLDER
#
# It downloads the release's Linux x64 archive from URL, checks it against the SHA-256 GitHub lists for it, unpacks it
# beside FOLDER and puts it in FOLDER's place. XDM keeps its settings, its downloads list and its log in
# ~/.local/share/xdm-app, which stays as it is. It stops when XDM is running: the files of a running program are not
# replaced.
set -euo pipefail

if [ $# -ne 3 ]; then
    echo "usage: $0 URL SHA256 FOLDER" >&2
    exit 2
fi
url=$1
sum=$2
folder=$(realpath -m -- "$3")

# The launcher runs the JVM in its own process. A start through the link in ~/.local/bin keeps the link's name on the
# command line, so the process is found by the file it runs.
for process in /proc/[0-9]*; do
    if [ "$(readlink -- "$process/exe" 2>/dev/null)" = "$folder/bin/xdm-app" ]; then
        echo "XDM is running. Quit it, from its tray icon too, then use Update again." >&2
        exit 1
    fi
done

mkdir -p -- "$(dirname -- "$folder")"
work=$(mktemp -d -- "$(dirname -- "$folder")/.xdm-update.XXXXXX")
trap 'rm -rf -- "$work"' EXIT

echo "Downloading $url"
curl -fL --max-time 900 -o "$work/xdm.tar.gz" -- "$url"
echo "$sum  $work/xdm.tar.gz" | sha256sum --check --quiet -
mkdir -- "$work/unpacked"
tar -xzf "$work/xdm.tar.gz" -C "$work/unpacked"

shopt -s nullglob
unpacked=("$work"/unpacked/*/)
if [ ${#unpacked[@]} -ne 1 ] || [ ! -x "${unpacked[0]}bin/xdm-app" ]; then
    echo "The archive holds no single folder with bin/xdm-app. Nothing was changed." >&2
    exit 1
fi

if [ -e "$folder" ]; then
    mv -- "$folder" "$work/old"
fi
mv -- "${unpacked[0]%/}" "$folder"
echo "XDM $(sed -n 's/^java-options=-Djpackage\.app-version=//p' "$folder/lib/app/xdm-app.cfg") is in $folder."
