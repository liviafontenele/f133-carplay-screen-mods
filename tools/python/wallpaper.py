#!/usr/bin/env python3
"""Convert any picture into a wallpaper the firmware accepts: 1280x480 baseline JPEG.

  wallpaper.py input.png output.jpg [--quality 84]

The picture is scaled to cover 1280x480 and center-cropped. Keep files small:
ROOTFS has only about 750 KB of free space for everything you add.
"""
import argparse

from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument('src')
ap.add_argument('dst')
ap.add_argument('--quality', type=int, default=84)
a = ap.parse_args()
im = Image.open(a.src).convert('RGB')
W, H = 1280, 480
s = max(W / im.width, H / im.height)
im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
x, y = (im.width - W) // 2, (im.height - H) // 2
im.crop((x, y, x + W, y + H)).save(a.dst, 'JPEG', quality=a.quality, optimize=True, progressive=False, subsampling=2)
print(a.dst)
