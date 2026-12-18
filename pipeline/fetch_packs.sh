#!/usr/bin/env bash
# Download the Ancient Texts app's library packs into corpora/packs/ (git-ignored) for pipeline/texts.py:
# each pack's manifest.json names its database (gzipped) on a GitHub release. About 525 MB to download, 1.8 GB unpacked.
set -euo pipefail
mkdir -p corpora/packs && cd corpora/packs
GH=https://github.com/davidhansonc
for m in "$GH/ane-reader/releases/download/library/manifest.json ane.db" \
         "$GH/ancient-texts/releases/download/pack-greek/manifest.json greek-pack.db" \
         "$GH/ancient-texts/releases/download/pack-latin/manifest.json latin-pack.db" \
         "$GH/world-religion-reader/releases/download/library/manifest.json wrr.db"; do
  set -- $m
  url=$(curl -fsSL "$1" | python3 -c 'import json,sys; print(json.load(sys.stdin)["url"])')
  echo "$2 <- $url"
  curl -fsSL "$url" | gunzip > "$2.tmp" && mv "$2.tmp" "$2"
done
