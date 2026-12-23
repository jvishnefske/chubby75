#!/usr/bin/env python3

import binascii
import csv
import argparse
import os

blacklist = [
    'PROGRAMN',
]

PACKAGES = {
        'CABGA381': 7,
        'CABGA285': 8,
        'CABGA256': 9
}


def resolve_safe_path(user_path, base_dir):
    base_real = os.path.realpath(base_dir)
    resolved = os.path.realpath(os.path.join(base_real, user_path))
    base_prefix = base_real if base_real.endswith(os.sep) else base_real + os.sep
    if (
        os.path.commonpath([base_real, resolved]) != base_real
        or not resolved.startswith(base_prefix)
        or resolved == base_real
    ):
        raise ValueError("Path %r escapes base directory %s" % (user_path, base_real))
    return resolved


parser = argparse.ArgumentParser()
parser.add_argument("pinout", help="The pinout file")
parser.add_argument("lpf", help="The output LPF file")
parser.add_argument("rom", help="The output .hex file")
parser.add_argument("--package", help="The target package",
                    choices=PACKAGES.keys())

args = parser.parse_args()

base_dir = os.getcwd()
pinout_path = resolve_safe_path(args.pinout, base_dir)
lpf_path = resolve_safe_path(args.lpf, base_dir)
rom_path = resolve_safe_path(args.rom, base_dir)

with open(pinout_path, 'r') as pinout_file, \
        open(lpf_path, 'w') as lpf, \
        open(rom_path, 'wb') as rom:
    cr = csv.reader(pinout_file)
    i = 0
    for l in cr:
        if not l[0].isdigit():
            continue
        if not l[PACKAGES[args.package]].isalnum():
            continue
        if l[1][0:2] not in ('PT', 'PB', 'PL', 'PR'):
            continue
        if l[1] in blacklist:
            continue

        name = l[1]
        pad  = l[PACKAGES[args.package]]

        lpf.write('LOCATE COMP "pads[%d]" SITE "%s";\t# %s\n' % (i, pad, name))
        lpf.write('IOBUF PORT "pads[%d]" PULLMODE=UP;\n' % (i,))
        rom.write((binascii.b2a_hex(pad.encode('utf-8')) + b'00')[0:6] + b'\n')

        i = i+1
