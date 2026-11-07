#!/usr/bin/env python3
"""Stage EasyEDA imports, then explicitly merge reviewed files without overwriting."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
FP_DIR = ROOT / 'footprints/bionichand.pretty'
SYM_FILE = ROOT / 'symbols/bionichand.kicad_sym'


def children(text):
    """Return direct child expressions, preserving their original bytes."""
    depth, start, quoted, escape = 0, None, False, False
    out = []
    for i, char in enumerate(text):
        if quoted:
            if escape:
                escape = False
            elif char == '\\':
                escape = True
            elif char == '"':
                quoted = False
        elif char == '"':
            quoted = True
        elif char == '(':
            if depth == 1:
                start = i
            depth += 1
        elif char == ')':
            depth -= 1
            if depth == 1:
                out.append(text[start:i + 1])
            if depth < 0:
                raise ValueError('Unbalanced S-expression')
    if depth or quoted:
        raise ValueError('Unbalanced S-expression')
    return out


def property_value(symbol, name):
    for child in children(symbol):
        match = re.match(r'\(property\s+("(?:\\.|[^"\\])*")\s+("(?:\\.|[^"\\])*")', child)
        if match and json.loads(match[1]) == name:
            return json.loads(match[2])
    raise ValueError(f'Missing property {name}')


def set_property(symbol, name, value):
    pattern = r'(\(property\s+' + re.escape(json.dumps(name)) + r'\s+)"(?:\\.|[^"\\])*"'
    result, count = re.subn(pattern, lambda m: m[1] + json.dumps(value), symbol)
    if count != 1:
        raise ValueError(f'Expected one property {name}, got {count}')
    return result


def symbol_entries(text):
    return [c for c in children(text) if c.startswith('(symbol ')]


def entry_name(text):
    return json.loads(re.match(r'\(symbol\s+("(?:\\.|[^"\\])*")', text)[1])


def stage(args):
    if not re.fullmatch(r'C[0-9]+', args.lcsc_id):
        raise ValueError('LCSC ID must be C followed by digits')
    dest = Path(tempfile.mkdtemp(prefix=f'lcsc-{args.lcsc_id}-'))
    raw = dest / 'raw'
    raw.mkdir()
    subprocess.run([sys.executable, '-m', 'easyeda2kicad', '--symbol', '--footprint',
                    '--lcsc_id', args.lcsc_id, '--output', str(raw / 'imported')],
                   cwd=dest, check=True)
    entries = symbol_entries((raw / 'imported.kicad_sym').read_text())
    if len(entries) != 1 or property_value(entries[0], 'MPN') != args.mpn:
        raise ValueError('Imported MPN does not match requested MPN; inspect raw data')
    symbol = entries[0]
    source_name = property_value(symbol, 'Footprint').split(':', 1)[1]
    source = Path(args.footprint_source).resolve() if args.footprint_source else raw / 'imported.pretty' / (source_name + '.kicad_mod')
    fp_name = source.stem
    footprint = source.read_text()
    for child in children(footprint):
        if child.startswith('(model '):
            footprint = footprint.replace(child, '')  # No unrequested/missing 3D assets.
    footprint = re.sub(r'^\((?:module|footprint)\s+(?:"[^"]*"|[^\s()]+)',
                       '(footprint ' + json.dumps(fp_name), footprint)
    symbol = set_property(symbol, 'Footprint', 'bionichand:' + fp_name)
    symbol = set_property(symbol, 'Datasheet', args.datasheet)
    symbol = symbol.replace('"LCSC Part"', '"LCSC Part #"')
    symbol = set_property(symbol, 'LCSC Part #', args.lcsc_id)
    (dest / 'part.kicad_sym').write_text('(kicad_symbol_lib (version 20211014) (generator easyeda2kicad)\n' + symbol + '\n)\n')
    (dest / (fp_name + '.kicad_mod')).write_text(footprint)
    (dest / 'manifest.json').write_text(json.dumps(dict(lcsc_id=args.lcsc_id, mpn=args.mpn,
        datasheet=args.datasheet, footprint=fp_name, tool='easyeda2kicad==1.0.1'), indent=2) + '\n')
    print(f'Staged at {dest}\nReview pins, copper, numbering, paste, mask and courtyard before merge.')


def merge(args):
    dest = Path(args.directory).resolve()
    manifest = json.loads((dest / 'manifest.json').read_text())
    entries = symbol_entries((dest / 'part.kicad_sym').read_text())
    if len(entries) != 1:
        raise ValueError('Expected exactly one staged symbol')
    symbol = entries[0]
    for field, expected in [('MPN', manifest['mpn']), ('LCSC Part #', manifest['lcsc_id']),
                            ('Footprint', 'bionichand:' + manifest['footprint'])]:
        if property_value(symbol, field) != expected:
            raise ValueError(f'Staged {field} differs from manifest')
    fp_name = manifest['footprint'] + '.kicad_mod'
    footprint = (dest / fp_name).read_text()
    children(footprint)
    if '/tmp/' in footprint or '(model ' in footprint:
        raise ValueError('Review/remove model paths before merge')
    old = SYM_FILE.read_text() if SYM_FILE.exists() else '(kicad_symbol_lib (version 20211014) (generator easyeda2kicad)\n)\n'
    existing = {entry_name(s): s for s in symbol_entries(old)}
    name = entry_name(symbol)
    if name in existing and existing[name] != symbol:
        raise ValueError(f'Refusing to overwrite symbol {name}')
    target = FP_DIR / fp_name
    if target.exists() and target.read_text() != footprint:
        raise ValueError(f'Refusing to overwrite footprint {fp_name}')
    # Check every collision before making any changes. Identical imports are idempotent.
    FP_DIR.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        target.write_text(footprint)
    if name not in existing:
        index = old.rfind(')')
        SYM_FILE.write_text(old[:index] + '\n  ' + symbol + '\n' + old[index:])
    print(f'Merged bionichand:{name}; footprint bionichand:{manifest["footprint"]}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    p = commands.add_parser('stage')
    p.add_argument('lcsc_id')
    p.add_argument('--mpn', required=True)
    p.add_argument('--datasheet', required=True)
    p.add_argument('--footprint-source', help='Reviewed replacement footprint; otherwise use raw import')
    p = commands.add_parser('merge')
    p.add_argument('directory')
    p.add_argument('--reviewed', required=True, action='store_true', help='Confirm datasheet/package review is complete')
    args = parser.parse_args()
    try:
        (stage if args.command == 'stage' else merge)(args)
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f'Import stopped: {exc}\n')


if __name__ == '__main__':
    main()
