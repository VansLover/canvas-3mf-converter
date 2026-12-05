# Changelog

All notable changes. The version is set in `tools/build.py`; a new version here creates a GitHub release automatically.

## [1.5.0] – 2026-12-05

- New: “My spools” – enter what is loaded in the Canvas right now (colour and material per slot). The spool plan starts from it; project colours that closely match a loaded spool of the same material go into its slot, and the file uses your spool's real colour. For single-plate projects the page shows which spools to swap before printing.
- New: print order suggestion – for projects with up to 7 plates the converter tries every order and suggests the one with the fewest spool swaps; one click applies it (plan, “Continue with plate” and the ZIP follow the new order).
- New: own filament profiles – load user filament presets (.json) from Elegoo Slicer or OrcaSlicer that inherit from an Elegoo filament. They appear in the material lists and are embedded so the slicer selects them; own start/end G-code is left out because it would trigger a prompt when opening.
- New: designer, licence, print notes and model description from the file are shown after opening it.
- Tests: own filament profile, my spools and print order are part of the automatic tests.

## [1.4.0] – 2026-12-05

- New: guide “Let the file open directly in the slicer”, matching the chosen slicer, your browser and operating system. After a one-time setup, “Convert and download” opens the file straight in Elegoo Slicer or OrcaSlicer.
- Improved: converted files are downloaded as 3MF (`model/3mf`) instead of an unknown file type, so browsers offer “Always open files of this type”.

## [1.3.0] – 2026-12-05

- New: spool plan across all plates. A spool stays in the same Canvas slot from plate to plate; when a slot has to be swapped, the spool needed latest goes out. Filaments with the same colour and material count as one spool. The plan is shown under the plate previews and included in the ZIP as a text file.
- New: slots that a plate does not use keep the spool that is still loaded, instead of a grey placeholder.
- Improved: colours are compared the way the eye sees them (CIEDE2000) when merging more than four colours and for colour names.
- Security: a Content Security Policy makes it technically impossible for the page to send data to other servers.
- Improved: app icons are about 30 times smaller; better contrast for small labels; spool plan fits on phones.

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
