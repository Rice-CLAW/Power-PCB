#!/usr/bin/env python3
"""Rebuild the shared land pattern from TI 4224047/A (01/2018), in mm.

Sources: TPS56637 SLVSEG1A pp.28–30; TPS56837H SLVSHH7A pp.30–32.
Coordinates are PCB top view, x right, y down. No generic exposed pad 11.
"""
from pathlib import Path

NAME = 'TI_RPA0010A_VQFN-HR-10_3x3mm'
out = [f'(footprint "{NAME}" (version 20240108) (generator "pcbnew")',
       '  (layer "F.Cu")',
       '  (descr "TI RPA0010A, drawing 4224047/A 01/2018; split paste on numbered pads 6 and 9")',
       '  (tags "VQFN-HR HotRod RPA0010A") (attr smd)',
       '  (solder_mask_margin 0.07)',
       f'  (fp_text reference "REF**" (at 0 -2.7) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))',
       f'  (fp_text value "{NAME}" (at 0 2.4) (layer "F.Fab") (effects (font (size 0.7 0.7) (thickness 0.1))))']


def pad(number, x, y, w, h, layers):
    # TI R0.05 typical; KiCad ratio is relative to the smaller pad dimension.
    out.append(f'  (pad "{number}" smd roundrect (at {x:g} {y:g}) (size {w:g} {h:g}) '
               f'(layers {layers}) (roundrect_rratio {0.05 / min(w, h):g}))')


for n, y in enumerate([-0.75, -0.25, 0.25, 0.75], 1):
    pad(n, -1.4, y, 0.6, 0.25, '"F.Cu" "F.Paste" "F.Mask"')
for n, x, y in [(5, -0.93, 1.4), (7, 0.87, 1.4), (10, -0.93, -1.4)]:
    pad(n, x, y, 0.25, 0.6, '"F.Cu" "F.Paste" "F.Mask"')
# Numbered underside lands are SW=6 and PGND=9, not an extra EP number.
pad(6, 0.37, 0.85, 0.25, 1.7, '"F.Cu" "F.Mask"')
pad(9, -0.21, -0.65, 0.4, 2.1, '"F.Cu" "F.Mask"')
for y in (0.375, 1.325):
    pad('', 0.37, y, 0.25, 0.75, '"F.Paste"')
for y in (-1.225, -0.075):
    pad('', -0.21, y, 0.4, 0.95, '"F.Paste"')
# VIN=8: continuous spine plus three fingers. Union at overlap, same pad number.
# 0.56 finger extension from spine edge x=1.15 to x=1.71.
pad(8, 0.95, -0.65, 0.4, 2.1, '"F.Cu" "F.Mask" "F.Paste"')
for y in (-0.75, -0.25, 0.25):
    pad(8, 1.23, y, 0.96, 0.25, '"F.Cu" "F.Mask" "F.Paste"')


def line(x1, y1, x2, y2, layer, width):
    out.append(f'  (fp_line (start {x1} {y1}) (end {x2} {y2}) (stroke (width {width}) (type default)) (layer "{layer}"))')


# Fab pin-1 chamfer; maximum body 3.1 mm, pad extent 1.71 mm + 0.25 courtyard.
for a, b in [((-1.5,-1.0),(-1.0,-1.5)),((-1.0,-1.5),(1.5,-1.5)),
             ((1.5,-1.5),(1.5,1.5)),((1.5,1.5),(-1.5,1.5)),((-1.5,1.5),(-1.5,-1.0))]:
    line(*a, *b, 'F.Fab', 0.1)
for a, b in [((-2,-2),(2,-2)),((2,-2),(2,2)),((2,2),(-2,2)),((-2,2),(-2,-2))]:
    line(*a, *b, 'F.CrtYd', 0.05)
# Corner silk clears pads/mask; dot identifies pin 1.
for a,b in [((-1.75,-1.1),(-1.75,-1.75)),((-1.75,-1.75),(-1.2,-1.75)),
            ((1.4,1.75),(1.75,1.75)),((1.75,1.75),(1.75,0.8))]:
    line(*a, *b, 'F.SilkS', 0.12)
out.append('  (fp_circle (center -1.95 -0.75) (end -1.85 -0.75) (stroke (width 0.1) (type default)) (fill solid) (layer "F.SilkS"))')
out.append(')\n')
path = Path(__file__).resolve().parents[1] / 'footprints/bionichand.pretty' / (NAME + '.kicad_mod')
path.write_text('\n'.join(out))
print(path)
