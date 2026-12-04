# Flash layout and MinFS

## SPI NOR map (16 MB)

| Start | Size | Content |
|---|---|---|
| 0x000000 | 64 KB | boot0 (`eGON.BT0`) and the GPT partition table (at 0xC200) |
| 0x010000 | 0x1E0000 | `bootA`: Melis kernel and boot package |
| 0x1F0000 | 0xDF0000 | `ROOTFS`: MinFS image with drivers, apps and every UI resource |
| 0xFE0000 | 0x20000 | `UDISK`: user data (settings, `Config.ini`, Bluetooth pairings) |

Everything in this project changes only `ROOTFS`.

`tools/python/patch_rootfs.py DUMP.BIN --list` prints every file with its
absolute address, and `--extract DIR` copies the plain files out.

## MinFS in short

The header starts with `MINFS\0` at the start of ROOTFS (absolute 0x1F0000):

| Offset | Field |
|---|---|
| +0x06 | version (u16) |
| +0x08 | root directory offset (u32, relative to the header) |
| +0x0C | root directory length |
| +0x10 | entry count |
| +0x14 | directory area length |
| +0x18 | `datalen`: end of the original data region (relative) |
| +0x1C | `fssize`: size of the file system window |

Directory entries are `<IIIHHHH>`: data offset, stored size, uncompressed
size, record length, attributes, name length, extension length, followed by
the name. Attribute bit 0 marks a directory. Executable modules (attribute 6)
are LZMA-compressed; resource files are stored as plain bytes.

On the tested unit: `datalen = 0xD2EF7C`, `fssize = 0xDF0000`. One file
(`/etc/cedarx.conf`) already sits just after `datalen`. From there to
`fssize` there is about **750 KB of free space**, filled with zeros.

## The rule: never rewrite the original data region

> Every changed file must be written as a **new copy in the free area**, and
> only its directory entry (offset and sizes) is updated. Bytes between the
> directory area and `datalen` must stay exactly as shipped.

Two builds broke this rule: they rewrote resource files in place, inside
the original region. Both produced a screen that stayed
**completely black, without the boot logo**. The same contents relocated to
the free area booted normally. The working hypothesis is an integrity check
over the original region during early boot (not confirmed: the check itself
was not located in the code).

What is safe, by experiment:

- changing directory entries (the directory sectors change, that is fine);
- adding data after the last file, up to `fssize`;
- several entries pointing at the same data (used to dedupe wallpapers);
- a relocated file growing or shrinking.

`tools/python/minfs.py` implements exactly that: `Image.put()` always
allocates in the free area (4 KB aligned, after every live file), and
`patch_rootfs.py` refuses to save if any sector of the original data region
changed.

## Space budget

| Item | Size |
|---|---|
| Free area after `/etc/cedarx.conf` | about 750 KB |
| `Link.data` + `CarPlay.data` with buttons | 23 KB |
| `Main.data` (theme) | 90 KB plus your cover picture (about 20 KB) |
| `SystemBar.data` (theme) | 38 KB |
| Two wallpapers, JPEG q84 | 50 to 70 KB each |
| `Font30_2Bit.vft` rebuilt without CJK | 130 KB |
| Left after everything | about 100 to 230 KB |

The original font is about 4 MB inside the original region. Relocating the
entry to a 130 KB copy does not free those 4 MB (they must stay untouched),
it only means the new file fits.
