#!/usr/bin/env python3
"""Generate the "glass" home-screen theme and write new Main.data / SystemBar.data.

Draws every asset as SVG (Lucide icons, Inter digits), rasterises with
rsvg-convert and replaces the images inside the ORIGINAL .data files from your
own dump. Window layout records are not changed, only images.

Requirements
  - rsvg-convert (librsvg), Pillow, numpy, fonttools
  - Lucide icons: `npm pack lucide-static` and extract; pass the icons/ folder
  - Inter (OFL): https://github.com/rsms/inter  (Inter-SemiBold.otf)

Example
  theme_glass.py --main Main.data --systembar SystemBar.data \
      --lucide package/icons --inter Inter-SemiBold.otf \
      --cover my_cover.png --out out/

Image map used (Main.data):
  0/1 page dots, 2..25 app tiles (even normal, odd pressed) in the order of
  TILES below, 26/27 home cards, 28 cover shown on the music card,
  29..32 prev/next, 33/34 pause/play, 35 Bluetooth default cover,
  36..47 big clock digits (0 : blank 9..1), 48..59 small digits (0 9..1 : blank)
SystemBar.data:
  1..16 status icons, 17 pull-down background (1280x480, opaque),
  18 pressed square, 19..22 power/BT/mute/EQ, 23..25 slider, 28..31 -/+ buttons
"""
import argparse
import os
import re
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont

import melisimg as M

# Default palette: warm dark glass with an olive-green outline.
THEME = dict(
    acc='#F0E6D2',                 # icon / text accent
    glass='rgba(14,11,8,0.42)',    # translucent tile fill (blends over the wallpaper)
    line='#7E9A57',                # 1 px outline of tiles and cards
    press='rgba(48,40,30,0.72)',   # pressed tile fill
    panel='#2E2923',               # pull-down background (opaque: fmt 2)
    pcard='#3B352E', pbd='#524A40',
    dot='rgba(255,255,255,0.35)',
)

TILES = ['radio-tower', 'usb', 'card-sim', 'bluetooth', 'smartphone-charging', 'cable',
         'clock', 'calendar-days', 'settings', 'calculator', 'video', 'circle-gauge']

# SystemBar status icons: index -> (lucide name, color key or hex, size px)
STATUS = {1: ('house', '#FFFFFF', 26), 2: ('house', 'acc', 26), 3: ('undo-2', '#FFFFFF', 26), 4: ('undo-2', 'acc', 26),
          5: ('volume-x', '#FFFFFF', 28), 6: ('volume-2', '#FFFFFF', 28), 7: ('sun', '#FFFFFF', 28), 8: ('moon', '#FFFFFF', 26),
          9: ('bluetooth', 'acc', 26), 11: ('usb', 'acc', 26), 12: ('card-sim', 'acc', 26), 13: ('navigation', 'acc', 24),
          14: ('circle-play', 'acc', 24), 15: ('radio-tower+slash', '#FFFFFF', 30), 16: ('radio-tower', '#FFFFFF', 30)}


class Ctx:
    def __init__(self, lucide, inter, tmp):
        self.lucide, self.inter, self.tmp = lucide, inter, tmp
        self.n = 0

    def icon(self, name):
        slash = name.endswith('+slash')
        name = name.replace('+slash', '')
        s = open(os.path.join(self.lucide, name + '.svg')).read()
        s = re.sub(r'<!--.*?-->', '', s, flags=re.S)
        body = re.search(r'<svg[^>]*>(.*)</svg>', s, re.S).group(1).strip()
        return body + ('<path d="M2 2l20 20"/>' if slash else '')

    def glyph(self, name, cx, cy, size, color, sw=1.75, fill='none'):
        return (f'<g transform="translate({cx - size / 2},{cy - size / 2}) scale({size / 24})" fill="{fill}" '
                f'stroke="{color}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round">{self.icon(name)}</g>')

    def svg(self, w, h, body):
        self.n += 1
        src = os.path.join(self.tmp, f'{self.n}.svg')
        dst = src[:-4] + '.png'
        open(src, 'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}">{body}</svg>')
        subprocess.run(['rsvg-convert', '-o', dst, src], check=True)
        return Image.open(dst).convert('RGBA')


def main_assets(c, T, cover):
    R = {}
    for i, k in enumerate(TILES):
        for pr in (0, 1):
            body = (f'<rect x="2.5" y="12.5" width="155" height="131" rx="22" fill="{T["press"] if pr else T["glass"]}" '
                    f'stroke="{T["acc"] if pr else T["line"]}" stroke-width="{2 if pr else 1}"/>' + c.glyph(k, 80, 60, 46, T['acc']))
            R[2 + 2 * i + pr] = c.svg(160, 161, body)
    card = lambda w, h: f'<rect x="6.5" y="6.5" width="{w - 13}" height="{h - 13}" rx="24" fill="{T["glass"]}" stroke="{T["line"]}" stroke-width="1"/>'
    R[26] = c.svg(371, 215, card(371, 215))
    R[27] = c.svg(473, 215, card(473, 215))

    def nav(nm, pr):
        ring = f' stroke="{T["acc"]}" stroke-width="2"' if pr else ''
        return c.svg(123, 120, f'<circle cx="61.5" cy="60" r="40" fill="{T["press"] if pr else "rgba(255,255,255,0.08)"}"{ring}/>'
                     + c.glyph(nm, 61.5, 60, 30, T['acc'], 2, T['acc']))
    R[29], R[30], R[31], R[32] = nav('skip-back', 0), nav('skip-back', 1), nav('skip-forward', 0), nav('skip-forward', 1)
    pp = lambda nm: c.svg(76, 77, '<circle cx="38" cy="38.5" r="28" fill="rgba(255,255,255,0.08)"/>' + c.glyph(nm, 38, 38.5, 24, T['acc'], 2, T['acc']))
    R[33], R[34] = pp('pause'), pp('play')
    disc = lambda inner: c.svg(163, 166, f'<circle cx="81.5" cy="80" r="66" fill="{T["glass"]}" stroke="{T["acc"]}" stroke-width="3"/>' + inner)
    R[35] = disc(c.glyph('bluetooth', 81.5, 80, 60, T['acc']))
    R[0] = c.svg(39, 9, f'<rect x="2" y="2" width="35" height="5" rx="2.5" fill="{T["dot"]}"/>')
    R[1] = c.svg(39, 9, f'<rect x="2" y="2" width="35" height="5" rx="2.5" fill="{T["acc"]}"/>')

    # image 28: round cover with accent ring (your own picture, or a music-note placeholder)
    if cover:
        k, W, H, cx, cy, r = 4, 163, 166, 81.5, 80, 66
        src = Image.open(cover).convert('RGB')
        s = min(src.size)
        src = src.crop(((src.width - s) // 2, (src.height - s) // 2, (src.width + s) // 2, (src.height + s) // 2))
        big = Image.new('RGBA', (W * k, H * k), (0, 0, 0, 0))
        ph = src.resize((int(2 * (r - 1.5) * k),) * 2, Image.LANCZOS).convert('RGBA')
        m = Image.new('L', ph.size, 0)
        ImageDraw.Draw(m).ellipse((0, 0, ph.size[0] - 1, ph.size[1] - 1), fill=255)
        ph.putalpha(m)
        big.alpha_composite(ph, (int((cx - r + 1.5) * k), int((cy - r + 1.5) * k)))
        ImageDraw.Draw(big).ellipse(((cx - r) * k, (cy - r) * k, (cx + r) * k, (cy + r) * k), outline=T['acc'], width=3 * k)
        R[28] = big.resize((W, H), Image.LANCZOS)
    else:
        R[28] = disc(c.glyph('music', 81.5, 80, 60, T['acc']))

    font = lambda px: ImageFont.truetype(c.inter, px * 4)

    def digit(ch, size, px):
        w, h = size
        im = Image.new('RGBA', (w * 4, h * 4), (0, 0, 0, 0))
        if ch.strip():
            ImageDraw.Draw(im).text((w * 2, h * 2), ch, font=font(px), fill='#FFFFFF', anchor='mm')
        return im.resize(size, Image.LANCZOS)
    for i, ch in enumerate(['0', ':', ' ', '9', '8', '7', '6', '5', '4', '3', '2', '1']):
        R[36 + i] = digit(ch, (55, 72), 70)
    for i, ch in enumerate(['0', '9', '8', '7', '6', '5', '4', '3', '2', '1', ':', ' ']):
        R[48 + i] = digit(ch, (25, 36), 34)
    return R


def systembar_assets(c, T, sb_orig):
    _, blobs = M.images(sb_orig)
    S = {}
    for i, (name, col, size) in STATUS.items():
        o = M.decode(blobs[i])
        b = o.getchannel('A').getbbox()
        cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2   # keep each icon centred where the original was
        S[i] = c.svg(o.width, o.height, c.glyph(name, cx, cy, size, T.get(col, col), 2))
    for i, k in zip([19, 20, 21, 22], ['power', 'bluetooth', 'volume-x', 'sliders-vertical']):
        S[i] = c.svg(52, 52, c.glyph(k, 26, 27, 40, T['acc']))
    S[18] = c.svg(114, 114, f'<rect x="2" y="2" width="110" height="110" rx="22" fill="{T["pbd"]}" stroke="{T["acc"]}" stroke-width="2"/>')
    S[23] = c.svg(587, 50, f'<rect x="13" y="21" width="560" height="8" rx="4" fill="{T["pbd"]}"/>')
    S[24] = c.svg(587, 50, f'<rect x="13" y="21" width="560" height="8" rx="4" fill="{T["acc"]}"/>')
    S[25] = c.svg(50, 50, f'<circle cx="25" cy="25" r="11" fill="#FFFFFF" stroke="{T["acc"]}" stroke-width="3"/>')

    def pm(plus, pr):
        bar = '<path d="M32 21v20"/>' if plus else ''
        return c.svg(64, 62, f'<circle cx="32" cy="31" r="23" fill="{T["pbd"] if pr else T["pcard"]}" stroke="{T["acc"] if pr else T["pbd"]}" '
                     f'stroke-width="1.5"/><g stroke="{T["acc"]}" stroke-width="3.2" stroke-linecap="round"><path d="M22 31h20"/>{bar}</g>')
    S[28], S[29], S[30], S[31] = pm(0, 0), pm(0, 1), pm(1, 0), pm(1, 1)
    S[17] = c.svg(1280, 480, f'<rect width="1280" height="480" fill="{T["panel"]}"/><rect width="1280" height="52" fill="#000000"/>'
                  f'<rect x="20.75" y="80.75" width="1238.5" height="136.5" rx="22" fill="{T["pcard"]}" stroke="{T["pbd"]}" stroke-width="1.5"/>'
                  f'<rect x="20.75" y="292.75" width="1238.5" height="78.5" rx="22" fill="{T["pcard"]}" stroke="{T["pbd"]}" stroke-width="1.5"/>')
    return S


def apply(data, assets):
    for i, im in sorted(assets.items()):
        data = M.replace_image(data, i, im)
    return data


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--main', required=True, help='original apps/Data/Main.data')
    ap.add_argument('--systembar', required=True, help='original apps/Data/SystemBar.data')
    ap.add_argument('--lucide', required=True, help='lucide-static icons/ folder')
    ap.add_argument('--inter', required=True, help='Inter-SemiBold.otf (used for the clock digits)')
    ap.add_argument('--cover', help='optional square picture for the music card (image 28)')
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        c = Ctx(a.lucide, a.inter, tmp)
        ma = main_assets(c, THEME, a.cover)
        sb_orig = open(a.systembar, 'rb').read()
        sa = systembar_assets(c, THEME, sb_orig)
    for i, im in ma.items():
        im.save(os.path.join(a.out, f'main_{i:03d}.png'))
    for i, im in sa.items():
        im.save(os.path.join(a.out, f'sb_{i:03d}.png'))
    main_new = apply(open(a.main, 'rb').read(), ma)
    sb_new = apply(sb_orig, sa)
    open(os.path.join(a.out, 'Main.data'), 'wb').write(main_new)
    open(os.path.join(a.out, 'SystemBar.data'), 'wb').write(sb_new)
    print(f'Main.data {len(main_new)} bytes, SystemBar.data {len(sb_new)} bytes -> {a.out}')


if __name__ == '__main__':
    main()
