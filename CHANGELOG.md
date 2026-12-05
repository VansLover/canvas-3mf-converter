# Changelog

All notable changes. The version is set in `tools/build.py`; a new version here creates a GitHub release automatically.

## [1.2.0] – 2026-12-05

- New: the page shows “New version available – reload” when an update was published while it is open.
- New: link previews with title, description and image when the page is shared (Discord, WhatsApp, Reddit …).
- New: release notes and a single-file download (`canvas-3mf-converter.html`) for every version on GitHub.
- New: weekly automatic check against the newest ElegooSlicer and OrcaSlicer releases.

## [1.1.0] – 2026-12-05

- New: all plates as one ZIP, each plate as its own file.
- New: plate preview images, click to choose a plate.
- New: installable as an app and usable offline.
- New: footer with version, source code, bug report link and licence.
- New: automated tests on GitHub; issue forms for bug reports and ideas.
- Fixed: importing an Orca printer profile before opening a file showed an error.
- Fixed: references to missing plate images are removed from the converted file.
- Fixed: if the browser no longer allows an automatic download after a long conversion, the result offers a Download button.

## [1.0.0] – 2026-12-05

First public version.

- Converts multicolour Bambu Lab projects (MakerWorld / Bambu Studio) for the Elegoo Centauri Carbon with Canvas.
- Targets Elegoo Slicer (stock firmware) and OrcaSlicer with COSMOS firmware.
- Opens without Bambu, version or substitution dialogs; Elegoo printer, process and filament profiles preselected.
- Plate-by-plate conversion for projects with more than four colours; models centred on the bed.
- English and German interface.
