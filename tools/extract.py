#!/usr/bin/env python3
"""
Wandelt das osmium-Exportergebnis (GeoJSON-Sequenz) in das Importformat des
VendingPlanet Automatenfinders um und schreibt die Kurzbeschreibung (manifest.json).

Entwickler: Roland-Saenger.de · Erstellt: 2026-12-10

Eingabe : GeoJSON-Sequenz aus `osmium export` (eine Zeile je Objekt, mit @version)
Ausgabe : vending-de.ndjson.gz  – eine JSON-Zeile je Automat
          manifest.json         – Format, Datum, Anzahl, Größe, SHA-256, Lizenz

Nur Python-Standardbibliothek, keine Fremdpakete.
Übernommen werden ausschließlich sachliche Merkmale (Liste KEEP_TAGS); Freitexte
wie `description` oder `note` werden nicht übernommen.
"""

import argparse
import datetime
import gzip
import hashlib
import json
import os
import sys

FORMAT_VERSION = 1

# Merkmale, die in das Importformat übernommen werden (sachliche Angaben).
KEEP_TAGS = {
    "vending", "operator", "brand", "name", "opening_hours", "indoor", "wheelchair",
    "check_date", "survey:date", "website", "contact:website",
    "addr:street", "addr:housenumber", "addr:postcode", "addr:city",
}
KEEP_PREFIXES = ("payment:",)

# Nicht öffentlich zugängliche Automaten werden nicht übernommen.
PRIVATE_ACCESS = {"private", "no", "customers"}

# Grobe Grenzen Deutschlands mit Rand (das Geofabrik-Gebiet reicht etwas über die Grenze).
# Die genaue Zuordnung (PLZ-Gebiet) erfolgt beim Import im Automatenfinder.
LAT_MIN, LAT_MAX = 47.0, 55.2
LON_MIN, LON_MAX = 5.5, 15.5


def representative_point(geometry):
    """Punkt eines Objekts: Punkt selbst oder Mittelwert der Stützpunkte."""
    gtype = geometry.get("type")
    coords = geometry.get("coordinates")
    if gtype == "Point":
        return coords[0], coords[1]
    if gtype == "LineString":
        points = coords
    elif gtype == "Polygon":
        points = coords[0]
    elif gtype == "MultiPolygon":
        points = coords[0][0]
    else:
        return None
    if not points:
        return None
    # Geschlossener Ring: letzten (doppelten) Punkt nicht doppelt zählen
    if len(points) > 1 and points[0] == points[-1]:
        points = points[:-1]
    lon = sum(p[0] for p in points) / len(points)
    lat = sum(p[1] for p in points) / len(points)
    return lon, lat


def convert(source_path, out_dir):
    stats = {"read": 0, "written": 0, "skippedNoTag": 0, "skippedPrivate": 0,
             "skippedGeometry": 0, "skippedOutside": 0}
    out_file = os.path.join(out_dir, "vending-de.ndjson.gz")
    seen = set()

    with open(source_path, "r", encoding="utf-8") as src, \
            gzip.open(out_file, "wt", encoding="utf-8", compresslevel=9) as dst:
        for line in src:
            line = line.strip().lstrip("\x1e")
            if not line:
                continue
            stats["read"] += 1
            feature = json.loads(line)
            props = feature.get("properties") or {}

            # Durch Wege mitgelieferte Stützpunkte haben keine Merkmale mehr (--remove-tags).
            if props.get("amenity") != "vending_machine":
                stats["skippedNoTag"] += 1
                continue
            if props.get("access") in PRIVATE_ACCESS:
                stats["skippedPrivate"] += 1
                continue

            point = representative_point(feature.get("geometry") or {})
            if point is None:
                stats["skippedGeometry"] += 1
                continue
            lon, lat = point
            if not (LAT_MIN <= lat <= LAT_MAX and LON_MIN <= lon <= LON_MAX):
                stats["skippedOutside"] += 1
                continue

            fid = str(feature.get("id", ""))
            if len(fid) < 2 or fid[0] not in "nwr" or not fid[1:].isdigit() or fid in seen:
                stats["skippedGeometry"] += 1
                continue
            seen.add(fid)

            tags = {k: str(v)[:255] for k, v in props.items()
                    if k in KEEP_TAGS or k.startswith(KEEP_PREFIXES)}
            record = {
                "t": fid[0],
                "id": int(fid[1:]),
                "v": int(props.get("@version") or 0),
                "lat": round(lat, 7),
                "lon": round(lon, 7),
                "tags": tags,
            }
            dst.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")
            stats["written"] += 1

    return out_file, stats


def sha256_of(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("geojsonseq", help="Ausgabe von osmium export")
    parser.add_argument("--out", default="dist", help="Zielordner")
    parser.add_argument("--osm-timestamp", default="", help="Datenstand der OSM-Datei (ISO 8601)")
    parser.add_argument("--source-file", default="", help="Name der verarbeiteten Geofabrik-Datei")
    args = parser.parse_args()

    os.makedirs(args.out, exist_ok=True)
    out_file, stats = convert(args.geojsonseq, args.out)

    manifest = {
        "format": FORMAT_VERSION,
        "generator": "vendingplanet-osm-automaten",
        "created": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "osmTimestamp": args.osm_timestamp,
        "sourceFile": args.source_file,
        "records": stats["written"],
        "file": os.path.basename(out_file),
        "size": os.path.getsize(out_file),
        "sha256": sha256_of(out_file),
        "license": "ODbL-1.0",
        "attribution": "© OpenStreetMap-Mitwirkende",
        "stats": stats,
    }
    with open(os.path.join(args.out, "manifest.json"), "w", encoding="utf-8") as handle:
        json.dump(manifest, handle, ensure_ascii=False, indent=2)
        handle.write("\n")

    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    if stats["written"] == 0:
        print("Fehler: keine Automaten gefunden – Datei wird nicht veröffentlicht.", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
