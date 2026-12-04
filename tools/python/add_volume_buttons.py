#!/usr/bin/env python3
"""Add floating Volume + / Volume - buttons over the CarPlay video.

The CarPlay screen is drawn by the phone; the head unit only overlays its own
windows from apps/Data/Link.data and apps/Data/CarPlay.data. This script clones
the "+"/"-" button records of the SystemBar pull-down (events 0x74 / 0x75, which
already change the volume) into two new small windows of the target file.

Important: alpha over the CarPlay video layer is NOT blended. Any pixel that is
not fully transparent is drawn opaque. So the buttons are drawn as outlines:
a white ring and symbol with a thin dark edge, fully transparent elsewhere.

Example (positions are the top-left corner of each 52x50 button):
  add_volume_buttons.py --target Link.data --systembar SystemBar.data \
      --plus 26,67 --minus 26,353 --out Link.new.data
Run it for both Link.data and CarPlay.data.
"""
import argparse
import os
import struct
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'third_party'))
from uidata import U, UiData, Window, rec_name, set_name  # noqa: E402

from melisimg import encode_fmt3  # noqa: E402

VOL_UP, VOL_DOWN = 0x74, 0x75


def outline_button(sym, size=(52, 50), pressed=False, scale=4):
    """White ring + symbol with a dark edge; only 0 or 255 alpha survives on CarPlay."""
    W, H = size
    w, h = W * scale, H * scale
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx, cy = w / 2, h / 2
    R = min(w, h) / 2 - 2 * scale
    dark, white = (25, 25, 25, 255), (250, 250, 250, 255)
    if pressed:
        d.ellipse((cx - R, cy - R, cx + R, cy + R), fill=(35, 35, 35, 255))
    ow, rw = 1.2 * scale, 2.6 * scale
    d.ellipse((cx - R, cy - R, cx + R, cy + R), outline=dark, width=int(rw + 2 * ow))
    d.ellipse((cx - R + ow, cy - R + ow, cx + R - ow, cy + R - ow), outline=white, width=int(rw))
    L, t = R * 0.5, 3.6 * scale
    bars = [(cx - L, cy - t / 2, cx + L, cy + t / 2)]
    if sym == '+':
        bars.append((cx - t / 2, cy - L, cx + t / 2, cy + L))
    for x0, y0, x1, y1 in bars:
        d.rectangle((x0 - ow, y0 - ow, x1 + ow, y1 + ow), fill=dark)
    for x0, y0, x1, y1 in bars:
        d.rectangle((x0, y0, x1, y1), fill=white)
    return im.resize((W, H), Image.LANCZOS)


def blob_from(template_blob, im):
    hs = U(template_blob, 0)
    h = bytearray(template_blob[:hs])
    struct.pack_into('<II', h, 4, *im.size)
    return bytes(h) + encode_fmt3(im)


def add_buttons(target, systembar, layout, size=(52, 50)):
    t = UiData(target)
    sb = UiData(systembar)
    pw, pbase = next((w, b) for w, b in sb.windows if rec_name(w.raw, 0) == 'ViewShowWndSystemBarPullDown')
    btn = {}
    for typ, rel in pw.children(pbase):
        if typ == 1 and U(pw.raw, rel + 0xf8) in (VOL_UP, VOL_DOWN):
            btn[U(pw.raw, rel + 0xf8)] = bytearray(pw.raw[rel:rel + U(pw.raw, rel)])
    # an empty full-screen window of the target file is used as the window template
    tmpl_w, _ = next((w, b) for w, b in t.windows if rec_name(w.raw, 0) == 'ViewShowWndVideoBlack')
    hdr = U(tmpl_w.raw, 4)
    assert len(tmpl_w.raw) == hdr + 8 and U(tmpl_w.raw, 0xf4) == 0
    for ev, (x, y) in layout.items():
        b = btn[ev]
        assert len(b) == 0x108 and U(b, 0x104) == 0
        sym = '+' if ev == VOL_UP else '-'
        new_idx = []
        for pressed in (False, True):
            new_idx.append(len(t.images))
            t.images.append(blob_from(sb.images[U(b, 0xe4)], outline_button(sym, size, pressed)))
        struct.pack_into('<II', b, 0xe4, *new_idx)          # normal / pressed image
        struct.pack_into('<iiii', b, 0xd4, 0, 0, *size)     # button fills its window
        raw = bytearray(tmpl_w.raw)
        set_name(raw, 0, '')
        struct.pack_into('<iiii', raw, 0xd4, x, y, *size)   # window position on screen
        struct.pack_into('<I', raw, 0xf4, 1)                # one child
        base = 0x100000 + len(t.windows) * 0x10000
        raw += struct.pack('<II', 1, base + len(raw) + 8)
        raw += b
        struct.pack_into('<I', raw, 0, len(raw))
        t.windows.append((Window(bytes(raw), base), base))
    return t.build()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--target', required=True, help='Link.data or CarPlay.data')
    ap.add_argument('--systembar', required=True, help='original SystemBar.data (source of the button records)')
    ap.add_argument('--plus', default='26,67')
    ap.add_argument('--minus', default='26,353')
    ap.add_argument('--size', default='52,50')
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    xy = lambda s: tuple(int(v) for v in s.split(','))
    data = add_buttons(open(a.target, 'rb').read(), open(a.systembar, 'rb').read(),
                       {VOL_UP: xy(a.plus), VOL_DOWN: xy(a.minus)}, xy(a.size))
    open(a.out, 'wb').write(data)
    chk = UiData(data)
    print(f'{a.out}: {len(data)} bytes, {len(chk.windows)} windows, {len(chk.images)} images')


if __name__ == '__main__':
    main()
