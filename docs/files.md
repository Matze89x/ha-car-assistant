# Files

🇬🇧 English · [🇩🇪 Deutsch](files.de.md)

**Files** is the folder of a car: every file that belongs to it, in folders you make yourself - papers, photos, texts, the logs and scans of a diagnostic tool, invoices, anything. It is a tab of the **Documents** entry in *More* (next to the manual), and it works like the file manager of a computer.

## Put something in

- **Upload** (the round button in the page header) takes any kind of file, several at once. On a **phone** the same button offers your photo library, *Take Photo or Video* and the Files app.
- **Take a photo** (the camera button, on phones and tablets) opens the camera at once; the photo is saved as *Photo 2026-12-01 10-15-30.jpg* - a name with the day and the time - in the folder you have open.
- **Drop files** on the page from your computer. A dropped **folder** keeps its shape: its folders are made and the files go where they were. *Upload a folder* (desktop) does the same.
- A name that is already there is not overwritten: the new file becomes *name (2).ext*.
- One file may be up to 500 MB; an upload that would fill the disk is refused (256 MB always stay free).

## Folders and order

*New folder* makes a folder inside the one you have open; the path above the list takes you back (a long path scrolls sideways). Folders come first, then the files, each by name.

- **Rename, move, delete:** on a wide screen every row has its own buttons (download, rename, move, delete); on a phone the three dots open the same choices. Tick rows for the bar above the list - *As a zip*, *Move to*, *Rename* (one row) and *Delete*. A right click on a row opens the choices, too.
- **Move** by dragging a row onto a folder (or onto a part of the path), or with *Move to*, which lists every folder. A folder never goes into itself.
- **Delete** asks first; a folder is deleted with everything in it.
- A name has no `/ \ : * ? " < > |` (they become `_`), and a folder is at most 12 levels deep.

## Open and download

A click on a file opens it **in the app** - you never leave it: pictures (also the HEIC photos of an iPhone, where the browser can show them), PDF, plain text (a log or a CSV; the Windows code page of diagnostic tools is understood), video and sound. The arrows (or the arrow keys, or a swipe) go to the file before and after it. Anything else shows a card with the download. The **Download** button is always in the head of the viewer; *Open in a new tab* is next to it.

On an iPhone a PDF cannot be shown inside a page (only its first page would show), so there the viewer offers *Open in a new tab* and *Download* instead.

A file is **never run** by the app: only pictures, PDF, plain text, video and sound are shown by the browser; a web page, a vector graphic or anything else is always a download, so a file you upload cannot do anything in the app.

## Zip

Tick rows and press *As a zip*, or use the download button of a folder row: the zip is made while it is sent (no copy on the disk), so even a car with gigabytes works. Tick *all* for everything of the car.

## Who sees it

Files belong to the **car**, not to a person: everyone who may open the car sees and changes the same files, like the rest of its data. There are no links to share - a file can only be opened by someone who is signed in (or comes through Home Assistant). Folders of your own per person may come with the user level later.

## Backup

The backup of a car (*Settings → Car → Backup and manage*) takes the files with it - the switch *Include the files* turns that off for a small backup. A car whose files are larger than a backup file may be (500 MB) must be backed up without them: download them as a zip from this page instead. A restore of a backup **without** files never touches the files that are there. The files also live in the data folder of the add-on, so Home Assistant's own backup holds them (see [backups](backup.md)).

## What became of the page Documents

The page *Documents* is gone. At the update every file that was there - insurance, registration, invoices - moved into a folder **Documents** here (a paper with a title of its own keeps that title as its file name). The **invoices** stay a function of their own: *Costs → Invoices* reads them and books them as costs; their files are in the folder **Documents**, too. The dates and notes of the other papers are kept in the database, but nothing shows them any more.
