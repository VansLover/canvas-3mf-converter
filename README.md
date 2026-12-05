# Canvas 3MF Converter

Convert multicolour Bambu Lab projects (MakerWorld / Bambu Studio, `.3mf`) for the **Elegoo Centauri Carbon with Canvas**. Everything runs in your browser, with nothing to install and nothing uploaded.

**➜ Use it now:** https://vanslover.github.io/canvas-3mf-converter/ · [What's new](CHANGELOG.md) · [Releases](https://github.com/VansLover/canvas-3mf-converter/releases)

Available in English and German (switch at the top right).

![Screenshot of the converter](docs/screenshot.png)

## What it does

- **Maps colours to the 4 Canvas slots:** Painting, colour changes by height and part colours are preserved. If a project has more than 4 colours, similar colours are merged. You can change the assignment by hand.
- **Plate by plate:** Multi-plate projects with more than 4 colours in total are converted one plate at a time, each with its own slot assignment. Plates are shown with their preview images.
- **All plates as ZIP:** One click converts every plate into its own file and downloads them together.
- **My spools and print order:** Enter what is loaded in the Canvas right now and the plan starts from it. For multi-plate projects the converter suggests the print order with the fewest spool swaps.
- **Own filament profiles:** Load your own filament presets from Elegoo Slicer or OrcaSlicer and pick them per slot.
- **Designer info:** Title, designer, licence and print notes from the file are shown, so nothing gets lost.
- **Spool plan:** Across plates, each spool stays in the same slot wherever possible, so you swap as few spools as possible. The plan shows which spool to load or swap before each plate, and comes as a text file in the ZIP.
- **Ready for the slicer:** Printer, process profile and Elegoo filament profiles are already selected in the file. The layer height and the settings the designer changed (walls, infill, supports, brim …) are carried over.
- **No Bambu dialogs:** The file opens as a regular project, without “Load Whole File / Load Model Only”, version warnings or value substitutions.
- **Two targets:**
  - **Elegoo Slicer** (stock firmware)
  - **OrcaSlicer with [COSMOS](https://github.com/OpenCentauri/cosmos) firmware**, using the COSMOS printer profile (AFC, `PRINT_START`/`PRINT_END`). You can load your own Orca printer profiles.
- **Centred on the bed:** Models are centred on the 256 × 256 mm bed, and the tool checks that everything fits.
- **Check log:** Every conversion is read back after writing and verified.

## How to use

1. Download the `.3mf` from MakerWorld, or save it in Bambu Studio with “Save Project”.
2. Drop the file into the converter and assign colours and Elegoo materials to the slots.
3. Choose your slicer and click **Convert and download**. Tip: the page shows how to let the file open straight in your slicer after a one-time setup.
4. In the slicer use **Open Project**, check that filaments 1–4 match Canvas slots 1–4, then slice.

The page runs entirely in your browser; your file never leaves your computer. A Content Security Policy makes sure the page cannot send data anywhere, even by mistake.

**Install as an app:** In Chrome or Edge, click the install icon in the address bar (or menu → “Install app”). The converter then opens in its own window and also works offline. Alternatively, download `canvas-3mf-converter.html` from the [latest release](https://github.com/VansLover/canvas-3mf-converter/releases/latest) and open it with a double-click.

## Supported

- Projects from all Bambu Lab printers (A1 mini, A1, P1S, P2S, X1C, H2D …)
- Elegoo Slicer 1.5, OrcaSlicer 2.4 / 2.5
- Nozzles 0.2 / 0.4 / 0.6 / 0.8 mm (Elegoo Slicer); COSMOS profile 0.4 mm
- Current versions of Chrome, Edge, Firefox and Safari

## Notes

- The result is no substitute for a test slice: check in the preview that all colours are right.
- With COSMOS, filaments 1–4 are always T0–T3. To reorder them, use the COSMOS web interface.
- HueForge reliefs sometimes trigger a “floating regions” warning in the slicer. For these models it is usually a false alarm, so don't enable supports.

## Reporting problems

Please use [Issues](https://github.com/VansLover/canvas-3mf-converter/issues/new/choose). The form asks for the details needed to reproduce the problem. English or German is fine.

## Tests

Every change is checked automatically ([Tests workflow](.github/workflows/tests.yml)): a headless browser converts all files in [`tests/fixtures`](tests/fixtures) for both slicers, plate by plate, all plates together and as ZIP, and [`tests/verify.py`](tests/verify.py) checks each result against the loading logic of ElegooSlicer and OrcaSlicer (option definitions and Elegoo profiles taken from their source code). The test files are Bambu Studio calibration projects and a synthetic multi-plate project made by [`tests/make_fixtures.py`](tests/make_fixtures.py).

Once a week the same tests run against the newest ElegooSlicer and OrcaSlicer releases ([Slicer update check](.github/workflows/slicer-watch.yml)). If a new release breaks a converted file, changes the code that decides whether a project opens without dialogs, or ships changed Elegoo profiles, an issue is opened automatically.

Run locally:

```
pip install playwright && python -m playwright install chromium
python tests/run_tests.py --elegoo-src PATH/TO/ElegooSlicer --orca-src PATH/TO/OrcaSlicer
```

## Development

`index.html` is generated, so edit the files in [`src/`](src) and rebuild:

| Path | Content |
|---|---|
| `src/head.html`, `style.html`, `body.html`, `script.html` | page markup, styles and converter logic |
| `src/sw.js` | service worker (offline use) |
| `src/vendor/jszip.min.js` | JSZip 3.10.2 |
| `src/profiles_*.b64` | Centauri Carbon profiles and option lists of both slicers (generated) |
| `tools/build.py` | builds `index.html`, `manifest.webmanifest` and `sw.js`; the version number lives here |
| `tools/build_profiles.py` | regenerates `src/profiles_*.b64` from ElegooSlicer and OrcaSlicer source checkouts |
| `tools/make_icons.py`, `tools/make_screenshots.py` | render the app icons, the README screenshot and the link preview image |

```
python tools/build.py
python tools/build_profiles.py --elegoo-src PATH/ElegooSlicer --orca-src PATH/OrcaSlicer-2.5.3 --orca-old-src PATH/OrcaSlicer-2.4.2
```

The tests fail if `index.html` is not rebuilt after a change in `src/`. To publish a new version, raise `VERSION` in `tools/build.py` and add a section to [CHANGELOG.md](CHANGELOG.md): the release with the single-file download is then created automatically.

## Licence and credits

This project is licensed under the **GNU Affero General Public License v3.0** (see [LICENSE](LICENSE)).

It contains:
- Profile data (printer, process, filament) and option lists from [ElegooSlicer](https://github.com/ELEGOO-3D/ElegooSlicer) and [OrcaSlicer](https://github.com/OrcaSlicer/OrcaSlicer), both AGPL-3.0
- [JSZip](https://github.com/Stuk/jszip) (MIT) with [pako](https://github.com/nodeca/pako) (MIT)
- Start, end and tool-change G-code from the COSMOS profile by [OpenCentauri](https://github.com/OpenCentauri)
- Test files: calibration projects from [Bambu Studio](https://github.com/bambulab/BambuStudio) (AGPL-3.0)

This is not an official product of Elegoo or Bambu Lab. Elegoo, Centauri Carbon and Canvas are trademarks of Elegoo; Bambu Lab, Bambu Studio and MakerWorld are trademarks of Bambu Lab. The names are used only to describe compatibility.
