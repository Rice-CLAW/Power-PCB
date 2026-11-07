# Importing LCSC parts

Run commands from the directory containing `bionic-hand-pcb.kicad_pro`.
Python is isolated in `.venv`; no KiCad or system Python packages are changed.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-import.txt
```

## Next part

Replace the ID, exact orderable MPN and manufacturer datasheet URL:

```sh
.venv/bin/python scripts/import_lcsc.py stage C123456 --mpn EXACT_MPN --datasheet https://manufacturer.example/datasheet.pdf
```

The script prints a newly created temporary directory. It keeps untouched
converter output under `raw/`, a normalized `part.kicad_sym`, a footprint and
`manifest.json`. It does not alter project libraries during staging. No 3D
model is requested; dangling converter model references are removed.

Before merging, inspect/edit the staged symbol and footprint in KiCad:

1. Compare **that exact part's** pin table, including NC pins, numbered underside
   lands and electrical types. Converter pins start as `unspecified`; assign
   appropriate KiCad types. Check the imported MPN against the manufacturer.
2. Compare the package outline, top/bottom orientation, land pattern, pad
   numbers, copper connectivity, paste apertures, solder mask and courtyard.
   An LCSC package name alone is insufficient to approve a footprint.
3. Keep `MPN` and `LCSC Part #` exact. The latter matches the schematic's BOM
   field. Preserve the staged manifest's footprint name and the symbol's
   `bionichand:<footprint-name>` link. To use a reviewed replacement footprint,
   pass `--footprint-source path/to/NAME.kicad_mod` when staging.
4. Export/load the edited files with KiCad, and check footprint clearance on
   a scratch board. Record datasheet revision, page/drawing, corrections and
   any unresolved points alongside this review. Unverified imports stay staged.

After completing review, substitute the printed directory:

```sh
.venv/bin/python scripts/import_lcsc.py merge /path/printed/by/stage --reviewed
```

Merge adds the symbol to `symbols/bionichand.kicad_sym` and the footprint to
`footprints/bionichand.pretty`. Identical files are accepted on repeat runs;
different existing entries cause a refusal before writes. Existing entries
are never overwritten. Do not invoke the converter directly on project libraries.
To revise an existing part, review and edit it deliberately in KiCad rather
than bypassing the collision check.

Both project tables use `${KIPRJMOD}`. All local project symbols, including
`CH224K`, are consolidated in `symbols/bionichand.kicad_sym` under the symbol
nickname `bionichand`; footprint nickname
`bionichand` uses the existing folder/table entry. No global library or path
configuration is necessary. Reopen the project/library chooser if KiCad was
already running. Staging can run from any working directory; the script finds
the project from its own location.

## First imports, reviewed 2026-11-06

| Symbol | MPN field | LCSC Part # | Intended rail |
| --- | --- | --- | --- |
| `bionichand:TPS56637RPAR` | TPS56637RPAR | C841386 | 5.1 V Pi |
| `bionichand:TPS56837HRPAR` | TPS56837HRPAR | C22445513 | 12 V motor |

Both link to
`bionichand:TI_RPA0010A_VQFN-HR-10_3x3mm`.
Existing USB-C and CH224K entries, schematic, PCB and project settings were
preserved. The workspace calls the existing controller CH224K, rather than
CH224A. No rail circuitry was added or changed.

### Manufacturer evidence

- [TPS56637 datasheet](https://www.ti.com/lit/ds/symlink/tps56637.pdf):
  SLVSEG1A, revised September 2019. Pin functions p. 3; package PDF pages 28–30.
- [TPS56837H/TPS56837HA datasheet](https://www.ti.com/lit/ds/symlink/tps56837h.pdf):
  SLVSHH7A, revised June 2024. Pin functions p. 3; package PDF pages 30–32.
- Both contain **RPA0010A, 4224047/A, 01/2018**, including the same package
  outline, example board layout and example stencil. Those three pages were
  visually inspected; normalized extracted text also matched between PDFs.
  This is the basis for sharing a footprint. The symbols remain separate.
- [Converter documentation](https://github.com/uPesy/easyeda2kicad.py):
  pinned version `easyeda2kicad==1.0.1`. Original outputs are in `raw/` for audit,
  not registered as project libraries. Their temporary model path is original
  converter output, not a project dependency. PDF hashes are in `review.json`.

### Pin verification (each part's own table)

| Pin | TPS56637RPAR | TPS56837HRPAR | KiCad electrical type |
| --- | --- | --- | --- |
| 1 | EN | EN | input |
| 2 | FB | FB | input |
| 3 | AGND | AGND | power_in |
| 4 | PG | PG | open_collector |
| 5 | NC | SS | no_connect / output |
| 6 | SW | SW | power_out |
| 7 | BOOT | BOOT | input |
| 8 | VIN | VIN | power_in |
| 9 | PGND | PGND | power_in |
| 10 | MODE | MODE | input |

All ten names/numbers matched the imports, separately checked against both
tables. Electrical types were changed from the converter's `unspecified`.
TPS56637 pin 5 must float. TPS56837H pin 5 must have at least 22 nF to AGND;
it must not float. MODE behavior also differs; use the respective datasheet
when designing each rail.

### Footprint correction and comparison

Neither unmodified converter footprint was accepted. C841386 had shifted pad
centers and unsplit paste. C22445513 had shifted centers, a 1.8 mm SW land
instead of 1.7 mm, unsplit paste, and `through_hole` attributes despite SMD
pads. Its custom VIN shape was not reused.

The corrected footprint is reproducible with:

```sh
.venv/bin/python scripts/generate_rpa0010a.py
```

These are PCB **top-view** coordinates (mm, x right, y down). The package
outline's underside view is flipped vertically to agree with the TI example
board layout; do not mirror that board layout again.

| Land | Center x,y | Copper width × height | Check against drawing |
| --- | --- | --- | --- |
| 1–4 | −1.4, −0.75/−0.25/0.25/0.75 | 0.6 × 0.25 | 0.5 pitch, pin 1 upper left |
| 5 | −0.93, 1.4 | 0.25 × 0.6 | lower left |
| 6 (SW) | 0.37, 0.85 | 0.25 × 1.7 | numbered long underside land |
| 7 | 0.87, 1.4 | 0.25 × 0.6 | lower right |
| 8 (VIN spine) | 0.95, −0.65 | 0.4 × 2.1 | connected to three right fingers |
| 8 (fingers) | 1.23, −0.75/−0.25/0.25 | 0.96 × 0.25 | overlapping spine; outer x=1.71, extension 0.56 |
| 9 (PGND) | −0.21, −0.65 | 0.4 × 2.1 | separate numbered underside land |
| 10 | −0.93, −1.4 | 0.25 × 0.6 | upper left |

VIN is modeled as overlapping same-number rounded rectangles; it forms one
connected copper/mask/paste union. There is no generic EP/pad 11. Other copper
lands have a 0.05 mm corner radius; radii at the VIN primitive intersections
follow the union geometry. Package body is nominally 3 × 3 mm, max 3.1 × 3.1.
The courtyard extends to ±2 mm, beyond maximum body and copper by ≥0.25 mm.
Mask expansion is 0.07 mm, as in TI's NSMD recommendation.

Pads 6 and 9 have **no automatic full-area paste**. Four unnumbered,
paste-only pads reproduce TI's split aperture dimensions:

| Underlying pad | Paste center(s) x,y | Each opening |
| --- | --- | --- |
| 6 | 0.37, 0.375 and 1.325 | 0.25 × 0.75 mm |
| 9 | −0.21, −1.225 and −0.075 | 0.4 × 0.95 mm |

Both splits leave a 0.2 mm central web, with 0.05 mm aperture corner radii.
The source stencil drawing specifies a 0.1 mm stencil and labels nominal
coverage on pads 6/9 as 89%; the footprint follows its aperture dimensions
rather than applying a blanket paste-reduction percentage. Stencil production
still needs the assembler's process review.

### Validation and status

- KiCad 9.0.7 loaded/exported both symbols and the corrected footprint to SVG.
- A temporary board with one footprint, closed Edge.Cuts and distinct nets
  per pin passed KiCad DRC: **0 violations, 0 unconnected pads, 0 footprint
  errors**. This checks the library geometry; it is not a rail design check.
- Both symbols have exactly pins 1–10, with fields and footprint links checked.
- Repeating merge was checked for idempotence; conflicting symbol and
  footprint replacements were checked for refusal without modifying libraries.
- Original schematic, PCB, project file, CH224K symbol/footprint and
  `fp-lib-table` hashes matched their pre-import values.

Library pinout and land-pattern review is complete for both parts; no known
unverified pin/package items remain. They are ready to use in subsequent
schematic/layout work. Rail circuit design, placement, routing and complete
board ERC/DRC were outside this pass. No 3D models were imported.
