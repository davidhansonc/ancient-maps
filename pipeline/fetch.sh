#!/usr/bin/env bash
# Clone or update the open sources into corpora/ (git-ignored). Run from the repository root.
set -euo pipefail
mkdir -p corpora && cd corpora
get() {  # url dir [sparse paths...]
  local url=$1 dir=$2; shift 2
  if [ -d "$dir/.git" ]; then git -C "$dir" pull -q --depth 1 || true; return; fi
  if [ $# -gt 0 ]; then
    git clone -q --depth 1 --filter=blob:none --sparse "$url" "$dir"
    git -C "$dir" sparse-checkout set --no-cone "$@"
  else
    git clone -q --depth 1 "$url" "$dir"
  fi
}
get https://github.com/isawnyu/pleiades.datasets pleiades.datasets /data/gis/ /data/json/ /data/indexes/
get https://github.com/AWMC/geodata geodata /Cultural-Data/
get https://github.com/openbibleinfo/Bible-Geocoding-Data Bible-Geocoding-Data /data/ancient.jsonl
get https://github.com/nvkelso/natural-earth-vector natural-earth-vector /geojson/ne_50m_land.geojson /geojson/ne_50m_lakes.geojson /geojson/ne_50m_rivers_lake_centerlines.geojson
get https://github.com/BibleAquifer/AquiferOpenBibleDictionary AquiferOpenBibleDictionary /eng/json/
get https://github.com/BibleAquifer/ACAI ACAI /places/json/
get https://github.com/PerseusDL/canonical-pdlrefwk canonical-pdlrefwk /data/viaf88890045/002/
