## 4 - 2026-12-09
### Added
- **Diagnostic scans**: at the end of every sixth drive the car delivers a made-up scan through the normal interface (`POST /scan`) - the control units that answer, a fault code that appears, stays and goes away again - so the Security page has something to show and the message for a new fault code can be tried. An electric car has a drive instead of an engine. An app older than 0.7.25 plays the drive as before and leaves the scan out.

## 3 - 2026-12-09
### Added
- **Polish**: the name and the description speak Polish when the app does.

## 2 - 2026-11-16
### Added
- An icon, a German translation, a description of what it does and the list of interfaces it uses: it sends *Vehicle data* and reads *Control* (the debug switch).

## 1 - 2026-11-15
- The first version: plays a made-up drive for a demo car - it parks, gets in, drives (the position moves, the level changes), stops and gets out, sometimes with a fault - one report every 5 seconds through the normal interface, like a real connected car. *Start / Stop* on its tile.
