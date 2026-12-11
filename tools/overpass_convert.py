#!/usr/bin/env python3
"""
Wandelt eine Antwort der Overpass-API (JSON, „out meta center“) in dieselbe
GeoJSON-Sequenz um, die `osmium export` liefert. Danach verarbeitet
tools/extract.py die Daten unverändert weiter.

Entwickler: Roland-Saenger.de · Erstellt: 2026-12-10

Ersatzquelle, wenn download.geofabrik.de nicht erreichbar ist.
Benutzerangaben aus „meta“ (user, uid, changeset, timestamp) werden verworfen;
übernommen werden nur Objektart, Nummer, Version, Lage und Merkmale.
Wege und Relationen erhalten den von Overpass berechneten Mittelpunkt.

Nur Python-Standardbibliothek, keine Fremdpakete.
Ausgabe auf stdout: Datenstand (timestamp_osm_base) für die Kurzbeschreibung.
"""

import argparse
import json
import sys

TYPE_PREFIX = {"node": "n", "way": "w", "relation": "r"}


def fail(message):
    print("Fehler: " + message, file=sys.stderr)
    sys.exit(1)


def convert(source_path, out_path):
    try:
        with open(source_path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError) as exc:
        fail("Overpass-Antwort ist kein gültiges JSON (%s)" % exc)

    if not isinstance(data, dict) or not isinstance(data.get("elements"), list):
        fail("Overpass-Antwort enthält keine Elementliste")

    # Overpass meldet Zeitüberschreitung/Speichermangel mit HTTP 200 und „remark“
    remark = str(data.get("remark") or "")
    if "error" in remark.lower():
        fail("Overpass meldet einen Fehler: " + remark[:300])

    written = 0
    with open(out_path, "w", encoding="utf-8") as out:
        for element in data["elements"]:
            prefix = TYPE_PREFIX.get(element.get("type"))
            if prefix is None:
                continue
            if prefix == "n":
                lat, lon = element.get("lat"), element.get("lon")
            else:
                center = element.get("center") or {}
                lat, lon = center.get("lat"), center.get("lon")
            if not isinstance(lat, (int, float)) or not isinstance(lon, (int, float)):
                continue
            tags = element.get("tags") or {}
            if not isinstance(tags, dict):
                continue
            properties = {str(k): str(v) for k, v in tags.items()}
            properties["@version"] = int(element.get("version") or 0)
            feature = {
                "type": "Feature",
                "id": "%s%d" % (prefix, int(element.get("id"))),
                "geometry": {"type": "Point", "coordinates": [lon, lat]},
                "properties": properties,
            }
            out.write(json.dumps(feature, ensure_ascii=False, separators=(",", ":")) + "\n")
            written += 1

    if written == 0:
        fail("Overpass-Antwort enthält keine Automaten")

    osm3s = data.get("osm3s") or {}
    print(str(osm3s.get("timestamp_osm_base") or ""))
    print("Overpass: %d Objekte umgewandelt" % written, file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("overpass_json", help="Antwort der Overpass-API")
    parser.add_argument("geojsonseq", help="Zieldatei (GeoJSON-Sequenz)")
    args = parser.parse_args()
    convert(args.overpass_json, args.geojsonseq)


if __name__ == "__main__":
    main()
