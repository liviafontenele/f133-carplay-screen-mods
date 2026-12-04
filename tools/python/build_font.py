#!/usr/bin/env python3
"""Rebuild apps/Font30_2Bit.vft with glyphs rendered from a TTF/OTF font.

The VFT file is the single UI font of the firmware: 30 px tall, 2 bits per pixel.
Latin, Latin-1/Extended, IPA, Greek, Cyrillic, punctuation, currency and
letter-like symbols are re-rendered from the new font. Control characters,
Hebrew, Thai and the arrows/symbol blocks are copied from the original file.
CJK, Hangul, kana and Arabic glyphs are dropped to save space: those scripts
will no longer render, so only do this if the UI language is Latin-based.

Example
  build_font.py --orig Font30_2Bit.vft --ttf Inter-SemiBold.otf --out Font30_2Bit.new.vft
"""
import argparse
import struct
import zlib

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

from vft import H, encode, load

BASE = 24   # baseline row of the original font (cap bottom = row 23)
CAP = 17    # cap height of the original font in pixels

NEW_RANGES = [(0x20, 0x7F), (0xA0, 0x250), (0x2B0, 0x370), (0x370, 0x530), (0x1E00, 0x1F00),
              (0x2000, 0x2070), (0x20A0, 0x20D0), (0x2100, 0x2200)]
KEEP_ORIG = [(0x00, 0x20), (0x0590, 0x0600), (0x0E00, 0x0E80), (0x2070, 0x2C00)]


def expand(ranges):
    return [c for a, b in ranges for c in range(a, b)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--orig', required=True, help='original Font30_2Bit.vft extracted from your dump')
    ap.add_argument('--ttf', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--size', type=float, help='font size in px (default: match the original 17 px cap height)')
    a = ap.parse_args()

    d, hdr, E, G = load(a.orig)
    tt = TTFont(a.ttf)
    cmap = tt.getBestCmap()
    if a.size is None:
        upm = tt['head'].unitsPerEm
        cap = getattr(tt['OS/2'], 'sCapHeight', 0) or 0.72 * upm
        a.size = CAP * upm / cap
    font = ImageFont.truetype(a.ttf, size=a.size)

    def render(cp):
        ch = chr(cp)
        adv = max(1, round(font.getlength(ch)))
        if cp == 0x20:
            adv = max(adv, 6)
        pad = 2
        im = Image.new('L', (adv + 2 * pad, H), 0)
        ImageDraw.Draw(im).text((pad, BASE), ch, font=font, fill=255, anchor='ls')
        g = im.crop((pad, 0, pad + adv, H))
        # glyphs with negative bearings (j, f...) would be clipped: widen the cell instead
        if im.crop((0, 0, pad, H)).getbbox() or im.crop((pad + adv, 0, adv + 2 * pad, H)).getbbox():
            bb = im.getbbox()
            adv = max(adv, bb[2] - bb[0])
            g = im.crop((bb[0], 0, bb[0] + adv, H))
        px = [[min(3, (g.getpixel((x, y)) + 42) // 85) for x in range(adv)] for y in range(H)]
        return adv, px

    entries = {}
    for cp in expand(KEEP_ORIG):
        w, c, o = E[cp]
        if c:
            entries[cp] = (w, d[G + o:G + o + c])
    for cp in expand(NEW_RANGES):
        if cp in cmap:
            w, px = render(cp)
            entries[cp] = (w, zlib.compress(encode(px, w), 9))

    data = bytearray()
    idx = bytearray(65536 * 8)
    for cp in sorted(entries):
        w, blob = entries[cp]
        struct.pack_into('<HHI', idx, cp * 8, w, len(blob), len(data))
        data += blob
    zi = zlib.compress(bytes(idx), 9)
    out = b'V\x00I\x00F\x00T\x00' + struct.pack('<HHII', 0x301, 0, 0x18, len(zi)) + bytes([30, 2, 0, 0]) + zi + bytes(data)
    assert out[:0x10] == d[:0x10] and out[0x14:0x18] == d[0x14:0x18], 'header mismatch'
    open(a.out, 'wb').write(out)
    print(f'size {a.size:.3f}px, {len(entries)} glyphs, {len(out)} bytes (original {len(d)})')


if __name__ == '__main__':
    main()
