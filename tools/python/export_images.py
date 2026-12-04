#!/usr/bin/env python3
"""Export every image of a Melis UI file (apps/Data/*.data) to PNG, with its index.

  export_images.py Main.data out_dir/

File names are <index>_<w>x<h>_f<format>.png. Use the index with
melisimg.replace_image() to swap an image (same size and format).
"""
import os
import sys

import melisimg as M

src, dst = sys.argv[1], sys.argv[2]
os.makedirs(dst, exist_ok=True)
_, blobs = M.images(open(src, 'rb').read())
for k, b in enumerate(blobs):
    i = M.info(b)
    try:
        M.decode(b).save(f"{dst}/{k:03d}_{i['w']}x{i['h']}_f{i['fmt']}.png")
    except Exception as e:  # unknown format: report and continue
        print(k, i, 'skipped:', e)
print(len(blobs), 'images ->', dst)
