## 10 - 2026-12-20
### Changed
- **The lines under "Offers"** on the package page speak German, Polish and French as well.

## 9 - 2026-12-15
### Added
- **French**: the name, the description and every label and note of the pages speak French when the app does.

## 8 - 2026-12-09
### Added
- **Polish**: the name, the description and every label and note of the pages (control units, sub-units, readings, history) speak Polish when the app does.

## 7 - 2026-12-02
### Added
- An **Import** button for the logs of a diagnostic program: put the log into the window (drop it there or choose it) and Car Assistant sees by itself what it is - a scan of all control units or a log of coding and adaptation changes - and fills the control units, their sub-units, the readings and the history. Nothing is written before you have looked it over. A log it does not know yet comes with a prepared note for the project, so a reader can be built for it.
- More on every control unit: **serial number**, **data set**, **shop code** and **read on** (the day it was last read).
- A page **Sub-units**: the parts of a control unit that have a coding of their own (factory value and current value, like a control unit).
- A page **Readings**: every scan of the car with the day, the tool, the odometer, the battery voltage and the fault codes it found.
### Changed
- The help of the address field names examples that fit every make (09, 09-01, 7D0).
- The form for a new control unit and **Edit data** are tidier: the fields stand in five small windows (Control unit, Part numbers and data, Last read, Coding, Notes and access), never more than two columns wide, one column on a small phone.
- The search boxes on the pages are gone; the list of control units keeps **Only changed**.

## 6 - 2026-11-25
### Changed
- The value that is written once is now called the **factory coding** (it was *original coding*): the field and the button **New = factory**, which puts the factory value into the current coding (saved with *Save*).

## 5 - 2026-11-25
### Added
- An **access code** for every control unit (its log-in or unlock code). It stays hidden until you press *Show*.
- A **history** of changes on a page of its own: the date, the control unit, what was changed, the old and the new value and a note - newest first, with a search.

## 4 - 2026-11-17
### Changed
- Every control unit is a **collapsible row** (address badge, name, changed bytes). The bytes, the new value and the notes are edited right in the row.
- A button puts the first value back into the current coding.

## 3 - 2026-11-16
### Added
- The package says what it does and which interfaces it offers: a plugin that reads the car can **read, add, change and delete** control units through the Plugin API. A field that is written once keeps its first value.

## 2 - 2026-11-15
### Added
- A **search** over the control units.

## 1 - 2026-11-15
- The first version: for every control unit of the car the original value (fixed once it is written) next to the current one, changed bytes marked, and notes.
