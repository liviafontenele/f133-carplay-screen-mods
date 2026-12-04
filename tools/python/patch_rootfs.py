#!/usr/bin/env python3
"""List, extract or replace resource files inside a 16 MB SPI NOR dump.

Examples
  patch_rootfs.py DUMP.BIN --list
  patch_rootfs.py DUMP.BIN --extract out_dir/
  patch_rootfs.py DUMP.BIN -o NEW.BIN \
      --put /apps/Data/Main.data=Main.data \
      --put /apps/WallPaper/0.jpg=wall_a.jpg --put /apps/WallPaper/1.JPG=wall_b.jpg \
      --alias /apps/WallPaper/2.jpg=/apps/WallPaper/0.jpg

Every --put writes a NEW copy into the free area and repoints the entry.
The script refuses to save if any sector of the original data region changed.
"""
import argparse
import os
import sys

from minfs import Image


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('dump')
    ap.add_argument('-o', '--out')
    ap.add_argument('--list', action='store_true')
    ap.add_argument('--extract', metavar='DIR')
    ap.add_argument('--put', action='append', default=[], metavar='PATH=FILE')
    ap.add_argument('--alias', action='append', default=[], metavar='PATH=OTHER_PATH')
    a = ap.parse_args()

    data = open(a.dump, 'rb').read()
    assert len(data) == 16 << 20, 'expected a full 16 MB SPI NOR dump'
    im = Image(data)

    if a.list:
        print(f"MinFS at 0x{im.base:X}  datalen=0x{im.h['datalen']:X}  fssize=0x{im.h['fssize']:X}")
        for p, e in sorted(im.files.items()):
            where = 'free-area' if e['doff'] >= im.h['datalen'] else ''
            comp = 'compressed' if e['stored'] != e['unp'] else ''
            print(f"{p:45s} 0x{im.base + e['doff']:07X} {e['stored']:9d} {comp} {where}")
        print(f'free space after last file: {im.free_bytes() // 1024} KB')

    if a.extract:
        for p, e in im.files.items():
            if e['stored'] != e['unp']:
                continue
            dst = os.path.join(a.extract, p.lstrip('/'))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            open(dst, 'wb').write(im.read(p))
        print('extracted plain files to', a.extract)

    if a.put or a.alias:
        if not a.out:
            sys.exit('--out is required with --put/--alias')
        for spec in a.put:
            path, src = spec.split('=', 1)
            off = im.put(path, open(src, 'rb').read())
            print(f'{path} -> 0x{im.base + off:07X}')
        for spec in a.alias:
            path, target = spec.split('=', 1)
            im.alias(path, target)
            print(f'{path} shares data with {target}')
        bad = im.check_original_area_untouched()
        if bad:
            sys.exit('refusing to save: original data region changed at ' + ', '.join(hex(x) for x in bad))
        open(a.out, 'wb').write(im.img)
        print(f'saved {a.out}; free space left {im.free_bytes() // 1024} KB')


if __name__ == '__main__':
    main()
