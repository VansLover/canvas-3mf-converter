# Canvas 3MF-Konverter

Mehrfarbige Bambu-Lab-Projekte (MakerWorld / Bambu Studio, `.3mf`) für den **Elegoo Centauri Carbon mit Canvas** umwandeln – direkt im Browser, ohne Installation und ohne Upload.

**➜ Direkt benutzen:** https://vanslover.github.io/canvas-3mf-converter/

![Bildschirmfoto des Konverters](docs/screenshot.png)

## Was der Konverter macht

- **Farben auf 4 Canvas-Slots verteilen:** Bemalung, Farbwechsel nach Höhe und Teilefarben bleiben erhalten. Hat ein Projekt mehr als 4 Farben, werden ähnliche Farben zusammengelegt. Die Zuordnung lässt sich von Hand ändern.
- **Platte für Platte:** Mehrplatten-Projekte mit zusammen mehr als 4 Farben werden einzeln umgewandelt, jede Platte mit eigener Slot-Zuordnung.
- **Fertig eingestellt für den Slicer:** Drucker, Druckprofil und Elegoo-Filamentprofile sind in der Datei schon gewählt. Schichthöhe und die Werte, die der Designer selbst geändert hat (Wände, Füllung, Stützen, Brim …), werden übernommen.
- **Keine Bambu-Dialoge:** Die Datei öffnet sich als normales Projekt, ohne „Load Whole File / Load Model Only“, Versionswarnungen oder Werte-Ersetzungen.
- **Zwei Ziele:**
  - **Elegoo Slicer** (Original-Firmware)
  - **OrcaSlicer mit [COSMOS](https://github.com/OpenCentauri/cosmos)-Firmware**, mit dem COSMOS-Druckerprofil (AFC, `PRINT_START`/`PRINT_END`). Eigene Orca-Druckerprofile lassen sich laden.
- **Mittig auf dem Bett:** Modelle werden auf dem 256 × 256 mm großen Bett zentriert. Ob alles passt, wird geprüft.
- **Prüfprotokoll:** Jede Umwandlung wird nach dem Schreiben erneut gelesen und kontrolliert.

## Benutzung

1. `.3mf` von MakerWorld herunterladen oder in Bambu Studio mit „Projekt speichern“ sichern.
2. Datei in den Konverter ziehen, Farben und Elegoo-Material den Slots zuordnen.
3. Slicer wählen und **Umwandeln und herunterladen**.
4. Im Slicer **Projekt öffnen**, Filament 1–4 mit den Canvas-Slots 1–4 abgleichen, slicen.

Die Seite läuft komplett lokal im Browser. Die Datei verlässt deinen Rechner nicht. `index.html` kann auch einfach heruntergeladen und per Doppelklick geöffnet werden.

## Unterstützt

- Projekte aller Bambu-Lab-Drucker (A1 mini, A1, P1S, P2S, X1C, H2D …)
- Elegoo Slicer 1.5, OrcaSlicer 2.4 / 2.5
- Düsen 0,2 / 0,4 / 0,6 / 0,8 mm (Elegoo Slicer); COSMOS-Profil 0,4 mm
- Aktuelle Versionen von Chrome, Edge, Firefox, Safari

## Hinweise

- Das Ergebnis ersetzt kein Probeslicing: Bitte in der Vorschau prüfen, ob alle Farben stimmen.
- Bei COSMOS ist Filament 1–4 fest T0–T3. Umsortieren geht über die COSMOS-Weboberfläche.
- HueForge-Reliefs lösen im Slicer manchmal eine Warnung „schwebende Regionen“ aus. Die ist bei solchen Modellen meist eine Fehlmeldung – keine Stützen aktivieren.

## Lizenz und Danksagung

Dieses Projekt steht unter der **GNU Affero General Public License v3.0** (siehe [LICENSE](LICENSE)).

Es enthält:
- Profildaten (Drucker, Prozess, Filament) und Optionslisten aus [ElegooSlicer](https://github.com/ELEGOO-3D/ElegooSlicer) und [OrcaSlicer](https://github.com/OrcaSlicer/OrcaSlicer) – beide AGPL-3.0
- [JSZip](https://github.com/Stuk/jszip) (MIT) mit [pako](https://github.com/nodeca/pako) (MIT)
- Start-, End- und Werkzeugwechsel-G-Code aus dem COSMOS-Profil von [OpenCentauri](https://github.com/OpenCentauri)

Kein offizielles Produkt von Elegoo oder Bambu Lab. Elegoo, Centauri Carbon und Canvas sind Marken von Elegoo; Bambu Lab, Bambu Studio und MakerWorld sind Marken von Bambu Lab. Die Namen werden nur verwendet, um die Kompatibilität zu beschreiben.
