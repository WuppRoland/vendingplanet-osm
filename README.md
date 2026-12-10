# OSM-Automaten Deutschland

Wöchentlicher Auszug aller Warenautomaten in Deutschland aus OpenStreetMap für den
**VendingPlanet Automatenfinder**.

Entwickler: Roland-Saenger.de · Erstellt: 10.12.2026

## Was passiert hier?

Ein automatischer Ablauf (GitHub Actions) läuft jeden Montag früh:

1. lädt die Deutschland-Datei von [Geofabrik](https://download.geofabrik.de/) und prüft ihre Prüfsumme
2. filtert alle Objekte mit `amenity=vending_machine` (Programm `osmium`)
3. erzeugt daraus eine kleine Datei `vending-de.ndjson.gz` (eine Zeile je Automat, nur sachliche Merkmale) und die Kurzbeschreibung `manifest.json`
4. bricht ab, wenn die Anzahl gegenüber der Vorwoche um mehr als 20 % einbricht
5. veröffentlicht beide Dateien unter **Releases → „daten“**

Der Automatenfinder liest anschließend:

```
https://github.com/<KONTO>/<REPOSITORY>/releases/download/daten/manifest.json
```

## Manuell starten

Actions → „OSM-Automaten Deutschland“ → „Run workflow“. Die Option „Einbruch-Schutz übergehen“ nur verwenden, wenn der Rückgang geprüft und erklärbar ist.

## Daten und Lizenz

- **Daten:** © OpenStreetMap-Mitwirkende, verfügbar unter der [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Die veröffentlichten Dateien sind ein Auszug aus OpenStreetMap und stehen unter derselben Lizenz.
- **Nicht enthalten:** Benutzernamen und -kennungen (die Geofabrik-Dateien enthalten sie nicht), Freitexte wie `description` oder `note`, nicht öffentliche Automaten (`access=private|no|customers`).
- **Skripte** (`tools/`, `.github/`): Roland-Saenger.de.

## Lokaler Test

```
sudo apt-get install osmium-tool
tests/run_tests.sh
```
