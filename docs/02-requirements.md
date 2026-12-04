# Requirements

## Device

Tested on one unit only:

| Item | Value |
|---|---|
| Model name | RA-303 (portable screen with wireless CarPlay) |
| SoC | Allwinner F133-B (D1s family, one RISC-V C906 core, 64 MB DRAM in package) |
| OS | Melis RTOS |
| Firmware string (settings, "version") | `SK1.4-8168V8.1-WT-AV093-BGCG-2608201735` |
| Display | 1280x480 |
| Flash | 16 MB SPI NOR, JEDEC ID of XMC XM25QH128C |
| microSD slot | yes, used by the boot ROM before the internal flash |

Screens sold under other names often share this board and firmware family, but
the partition offsets, file names and image indexes in this repository were
measured on the unit above. **Check every offset against your own dump.**

## Hardware you need

- One microSD card. 16 GB SDHC worked. The card is fully overwritten, so use
  one without anything you want to keep.
- A card reader for your computer.

No USB cable to the screen, no UART, no SPI clip, no soldering.

## Software

- A Linux shell (native, VM or WSL2). macOS works for writing cards with `dd`,
  but building boot0 needs Linux x86-64.
- Python 3.10+ with `pillow`, `numpy`, `fonttools` (`pip install -r tools/python/requirements.txt`).
- `rsvg-convert` (package `librsvg2-bin`), `dosfstools`, `mtools`, `util-linux` (`sfdisk`).
- For building boot0: the sources and RISC-V toolchain from
  [Gamadril/hz-b500-linux](https://github.com/Gamadril/hz-b500-linux) (see
  [03-sd-card-dumper-flasher.md](03-sd-card-dumper-flasher.md)).
- Free assets for the theme: Lucide icons (`npm pack lucide-static`) and Inter
  (`Inter-SemiBold.otf` from the Inter releases).

## Time

- Dumping: about 3 minutes per run of the card in the screen.
- Flashing: about 3 minutes, more if many sectors change.
- Building the mod from a dump: under a minute.

## Before you start

1. Export `Config.ini` from the factory menu (`779822`) to a USB stick or SD
   card and keep it. It holds the touch keys and settings.
2. Make a full dump and keep at least two copies.
3. Read [07-lessons-learned.md](07-lessons-learned.md).
