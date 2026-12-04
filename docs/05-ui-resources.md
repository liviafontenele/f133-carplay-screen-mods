# UI resource formats

All paths are inside ROOTFS. Extract them with
`patch_rootfs.py DUMP.BIN --extract out/`.

## `apps/Data/*.data`: screens

Each screen of the UI is one `.data` file (header `DATAV1.0` in UTF-16). It
holds window records and an image table. The layout format is documented in
[skyfortress/ekiy-melis-re](https://github.com/skyfortress/ekiy-melis-re);
its reader/writer is vendored in `tools/python/third_party/uidata.py`.

Records used here:

| Record | Notes |
|---|---|
| Window (type 5) | name (UTF-16, 0xC8 bytes) at +8, `x, y, w, h` at +0xD4, child count at +0xF4, children `(type, offset)` after the header |
| Button (type 1) | rectangle at +0xD4, normal/pressed image indexes at +0xE4, event code at +0xF8 |
| Text | colour fields around +0x1B0 (normal colour `ffffff00` = white) |

Event codes found in the pull-down panel and reused for the CarPlay buttons:
`0x74` volume up, `0x75` volume down.

### Images

`u32` at 0x14 points to the image table: `count`, then `count` pairs of
`(offset, compressed size)`. Each image is a 0x20-byte header (`header size,
width, height, format, method, data pointer, ...`) followed by a zlib stream.

| Format | Pixels | Row stride |
|---|---|---|
| 2 | RGB565 little endian, opaque | `(w*2+3) & ~3` |
| 3 | RGB565 + 1 alpha byte (0..31) | `(w*3+3) & ~3` |

`tools/python/melisimg.py` decodes and encodes both, and `export_images.py`
dumps every image of a file as PNG with its index. Replace images with the
**same size and format**; the windows reference them by index.

### Image map of `Main.data` (home screen) on the tested firmware

| Index | Size | Content |
|---|---|---|
| 0, 1 | 39x9 | page dots (inactive, active) |
| 2..25 | 160x161 | app tiles, even = normal, odd = pressed: FM transmitter, USB, TF card, Bluetooth, phone link, AUX, clock, calendar, settings, calculator, recorder, tyre pressure |
| 26, 27 | 371x215, 473x215 | clock card, music card |
| 28 | 163x166 | **music card picture** (the default cover) |
| 29..32 | 123x120 | previous / next (normal, pressed) |
| 33, 34 | 76x77 | pause, play |
| 35 | 163x166 | Bluetooth default cover |
| 36..47 | 55x72 | big clock digits in the order `0 : blank 9 8 7 6 5 4 3 2 1` |
| 48..59 | 25x36 | small digits in the order `0 9 8 7 6 5 4 3 2 1 : blank` |

### Image map of `SystemBar.data` (top bar and pull-down panel)

| Index | Content |
|---|---|
| 0 | bar background. **Ignored**: the system paints the bar black |
| 1..16 | status icons (home, back, mute, volume, day/night, Bluetooth, USB, TF, navigation, CarPlay, FM) |
| 17 | pull-down background, 1280x480, format 2 (opaque) |
| 18 | pressed square |
| 19..22 | power, Bluetooth, mute, EQ |
| 23..25 | slider track, fill, thumb |
| 28..31 | `-` and `+` (normal, pressed) |

### Transparency rules

- Over the home wallpaper, format-3 alpha blends normally (glass effect works).
- Over the **CarPlay video layer there is no blending**: every pixel is either fully transparent (alpha 0) or drawn opaque. Use outline shapes there.

## `apps/Language/*.txt`: strings

UTF-16 LE with BOM, CRLF, one string per line:

```
{<TAB>key<TAB>English<TAB>Simplified Chinese<TAB>...<TAB>}
```

The first line lists the column names (in Chinese). Column 1 is the key,
column 2 English, and about 30 language columns follow; run
`lang_txt.py FILE --header` to list them and pick the column of the language
selected on your device. Labels that are too long are cut
on the tiles, so shortening a label is often the best fix:

```bash
python3 tools/python/lang_txt.py Main.txt --find "Setup"
python3 tools/python/lang_txt.py Main.txt -o Main.new.txt --set 设置 2 "Settings"
```

## `apps/WallPaper/`: wallpapers

`0.jpg`, `1.JPG`, `2.jpg`, `3.jpg`, `4.jpg`: baseline JPEG, 1280x480. The
settings screen offers all five. To save space, point several entries at one
file (`patch_rootfs.py --alias`). `wallpaper.py` converts any picture to the
right size and format.

## `apps/Font30_2Bit.vft`: the UI font

One bitmap font for the whole UI: 30 px tall, 2 bits per pixel.

| Offset | Content |
|---|---|
| 0x00 | `V\0I\0F\0T\0` |
| 0x08 | u16 `0x0301`, u16 0 |
| 0x0C | u32 `0x18` (index offset) |
| 0x10 | u32 compressed index length |
| 0x14 | bytes `30, 2, 0, 0` (height, bits per pixel) |
| 0x18 | zlib index: 65536 entries of `<HHI>` (advance width, glyph length, glyph offset) |
| after index | glyphs, each a zlib stream of `(w*30*2)//8 + 1` bytes, 2 bpp, MSB first, row major |

Metrics of the original: baseline at row 24, cap height 17 px. Matching the
cap height keeps text vertically centred in every widget.

`build_font.py` renders a TTF/OTF into this format. With Inter SemiBold the
size that matches the cap height is 23.366 px.

## Not a resource: the top bar colour

The status bar background is painted black by the system (window mode field
at +0xE8 is 5 for the bar, 6 for the pull-down). Changing image 0 has no
effect.
