#!/bin/sh
# Download the two public lists into data/. Two requests, plus one to find the latest GLEIF file.
set -eu
cd "$(dirname "$0")/.."
mkdir -p data
agent="samefirm-fetch/0.1"
curl -sSL --fail -A "$agent" -o data/sdn.xml https://sanctionslistservice.ofac.treas.gov/api/PublicationPreview/exports/SDN.XML
url=$(curl -sS --fail -A "$agent" https://goldencopy.gleif.org/api/v2/golden-copies/publishes/latest |
  python3 -c 'import json, sys; print(json.load(sys.stdin)["data"]["lei2"]["full_file"]["csv"]["url"])')
curl -sS --fail -A "$agent" -o data/gleif.csv.zip "$url"
ls -l data/sdn.xml data/gleif.csv.zip
