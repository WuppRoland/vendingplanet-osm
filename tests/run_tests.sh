#!/bin/bash
# Lokaler Test des Ablaufs mit künstlichen Daten (ohne Download und Veröffentlichung).
# Entwickler: Roland-Saenger.de · Erstellt: 2026-12-10
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
osmium sort tests/sample.osm -o "$tmp/sample.osm.pbf"
osmium tags-filter "$tmp/sample.osm.pbf" nwr/amenity=vending_machine --remove-tags -o "$tmp/v.osm.pbf"
osmium export "$tmp/v.osm.pbf" -f geojsonseq -x print_record_separator=false \
  --add-unique-id=type_id -a version --geometry-types=point,linestring,polygon -o "$tmp/v.geojsonseq"
python3 tools/extract.py "$tmp/v.geojsonseq" --out "$tmp/dist" --osm-timestamp 2026-12-09T20:21:00Z --source-file sample >/dev/null
records=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['records'])" "$tmp/dist/manifest.json")
[ "$records" = "8" ] || { echo "Erwartet 8 Datensätze, erhalten $records"; exit 1; }
zcat "$tmp/dist/vending-de.ndjson.gz" | grep -q '"description"' && { echo "Freitext darf nicht enthalten sein"; exit 1; }
zcat "$tmp/dist/vending-de.ndjson.gz" | grep -q '"id":4,' && { echo "Privater Automat darf nicht enthalten sein"; exit 1; }
echo "Test bestanden: $records Datensätze"
rm -rf "$tmp"
