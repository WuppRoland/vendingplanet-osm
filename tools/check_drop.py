#!/usr/bin/env python3
"""
Bricht ab, wenn die Anzahl der Automaten gegenüber dem letzten veröffentlichten Stand
um mehr als den erlaubten Anteil eingebrochen ist (Schutz gegen fehlerhafte Lieferungen).
Der Automatenfinder hat zusätzlich einen eigenen Einbruch-Schutz.

Entwickler: Roland-Saenger.de · Erstellt: 2026-12-10
"""

import argparse
import json
import os
import sys


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("new_manifest")
    parser.add_argument("previous_manifest")
    parser.add_argument("--max-drop", type=float, default=0.2)
    args = parser.parse_args()

    with open(args.new_manifest, encoding="utf-8") as handle:
        new = json.load(handle)
    if not os.path.exists(args.previous_manifest):
        print(f"Erster Lauf: {new['records']} Automaten.")
        return
    with open(args.previous_manifest, encoding="utf-8") as handle:
        old = json.load(handle)

    before, after = int(old.get("records", 0)), int(new["records"])
    print(f"Vorher {before}, jetzt {after}.")
    if before > 0 and after < before * (1 - args.max_drop):
        print(f"Abbruch: Rückgang um mehr als {args.max_drop:.0%}. Bitte die Daten prüfen.", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
