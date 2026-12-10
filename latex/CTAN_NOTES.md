<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# CTAN submission notes (owner; after the public release)

Requirements from https://ctan.org/help/upload-pkg (fetched 2026-11-24):

- Upload a `.zip` (or `.tar.gz`) whose single top-level directory is the package name:
  `sixitem/README.md, sixitem.sty, sixitem.lua, sixitem-doc.tex, sixitem-doc.pdf`.
- README (UTF-8) with a description and a license statement: present (`README.md`).
- Documentation beyond the README, as PDF with its source: `sixitem-doc.pdf` + `sixitem-doc.tex`.
- No files that can be generated from other files in the package (no `.aux`, `.log`; the `.sty`
  is hand-written, not generated from a `.dtx`, so it is included).
- Upload all files on every revision.

Before uploading:

1. Fill placeholders (the doc title page shows the author placeholder), then
   `lualatex sixitem-doc.tex` twice.
2. Build the zip:
   ```powershell
   New-Item -ItemType Directory -Force ctan\sixitem
   Copy-Item README.md, sixitem.sty, sixitem.lua, sixitem-doc.tex, sixitem-doc.pdf ctan\sixitem\
   Compress-Archive -Path ctan\sixitem -DestinationPath sixitem.zip
   ```
3. Verify: unzip into an empty folder and compile `sixitem-doc.tex` there with lualatex.
4. Upload through the form at ctan.org/upload; license field: MIT (code) and CC BY 4.0 (docs).

Package name check: confirm on ctan.org that `sixitem` is free before uploading (not checked).
