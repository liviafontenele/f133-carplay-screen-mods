# SD card dumper and flasher

## Why it works

The F133 boot ROM (BROM) checks the microSD card **before** the internal SPI
flash. If it finds a valid eGON boot0 header (`eGON.BT0`, correct checksum) at
sector 16 or sector 256 of the card, it loads and runs it. That boot0 already
initialises DRAM and the SD controller, so a few hundred lines added to it can
talk to the SPI flash and read or write files on the same card.

No code on the device's flash runs during this, so even a screen whose
firmware no longer boots can be dumped and reflashed this way (this is how the
two bricks described in [07-lessons-learned.md](07-lessons-learned.md) were
recovered).

## What is in `tools/sdcard/`

| File | What it is |
|---|---|
| `spl-ra303.patch` | Patch for the brandy-2.0 SPL (boot0) of [Gamadril/hz-b500-linux](https://github.com/Gamadril/hz-b500-linux). Adds `ra303_dump.c`, hooks it into the SD boot path, and adds small helpers to the SPI and MMC drivers |
| `mkcard.py` | Builds an 80 MB raw card image with boot0 at sectors 16 and 256 and a FAT16 partition holding `STATUS.TXT` and `DUMP.BIN` at fixed sectors |

The boot0 does not parse FAT. It reads and writes `STATUS.TXT` and `DUMP.BIN`
by **absolute sector numbers** (65764 and 65772) that `mkcard.py` guarantees
and checks. If you change the card layout, change `RA303_STATUS_SECTOR` and
`RA303_DUMP_SECTOR` too.

## Two modes, one source file

`ra303_dump.c` builds as a **dumper** by default. Uncomment
`#define RA303_MODE_FLASH` near the top to build the **flasher**.

### Dumper (read-only)

- Sends only non-destructive commands to the flash: exit continuous read, software reset, release power-down, JEDEC ID, REMS, READ. No write enable, erase, program or status-register write exists in this path.
- If the SPI controller does not answer it falls back to bit-banged GPIO.
- Copies the whole flash to the first 16 MB of `DUMP.BIN` and writes `stage=DONE`, the JEDEC ID, size and CRC32 into `STATUS.TXT`.

### Flasher

- Reads the new image from `DUMP.BIN`, compares it with the flash in 64 KB chunks and rewrites only the 4 KB sectors that differ, verifying each write (3 tries).
- Refuses to run unless the JEDEC ID is `20 40 18` (XMC XM25QH128C) and the status registers show no block protection.
- Only touches sectors inside `FL_LO..FL_HI`. The default window is `0x1F0000..0xFE0000`, the ROOTFS partition. The partition table, boot0, the boot package, and the user data partition (settings, Bluetooth pairings, `Config.ini`) are never rewritten.
- Survives the reset loop: it stores `resume=` (position) and `clean=` (bytes found identical in a row) in `STATUS.TXT` and continues after each reboot.
- Finishes when `clean=16777216`: one full pass found the whole flash identical to the file.

To restore a complete factory dump (all partitions), build a separate
flasher with `FL_LO 0` and `FL_HI 0x01000000`. Use it only with a dump of the
same device.

## Building boot0

On Linux x86-64:

```bash
git clone https://github.com/Gamadril/hz-b500-linux
cd hz-b500-linux
git apply /path/to/tools/sdcard/spl-ra303.patch
cd lichee/brandy-2.0/spl
# the Makefile unpacks ../tools/toolchain/riscv64-linux-x86_64-20200528.tar.xz (see that repo)
make p=sun20iw1p1 mmc
cp nboot/boot0_sdcard_sun20iw1p1.bin boot0_dump.bin
# write DRAM/UART/SD parameters of the board into the boot0 header
../../../scripts/hz-pack boot0-header boot0_dump.bin ../../../device/config/chips/d1s/configs/hz-b500_sd/sys_config.fex
```

Repeat with `RA303_MODE_FLASH` defined to get `boot0_flash.bin`.

The DRAM settings come from the sibling board in that repository and worked
on this screen. If your board differs and boot0 never writes `STATUS.TXT`,
that header is the first suspect.

## Making and using the cards

```bash
python3 tools/sdcard/mkcard.py dump  boot0_dump.bin dump_card.img
python3 tools/sdcard/mkcard.py flash boot0_flash.bin NEW.BIN flash_card.img
```

Write the image to the **whole card**, not to a partition:

```bash
# Linux
sudo dd if=dump_card.img of=/dev/sdX bs=4M conv=fsync
# macOS (check the disk number with `diskutil list` first!)
diskutil unmountDisk /dev/diskN
sudo dd if=dump_card.img of=/dev/rdiskN bs=1m
diskutil eject /dev/diskN
```

Then:

1. Power the screen off, insert the card, power it on.
2. Wait about 3 minutes. The screen stays dark or reboots; that is expected.
3. Power off, read the card on the computer and open `STATUS.TXT`.

| Card | Success looks like |
|---|---|
| Dumper | `RA303 DUMP v3`, `stage=DONE`, `size=16777216`. Copy the first 16 MB of `DUMP.BIN` (`head -c 16777216 DUMP.BIN > dump.bin`) and check its CRC32 against `crc32=` |
| Flasher | `RA303 FLASH v2`, `stage=DONE`, `clean=16777216`. Other stages (`WRONG_CHIP`, `PROTECTED`, `WRITE_FAIL`, ...) stop the process without further writes |

4. Remove the card and power the screen on normally.

**A card that still has boot0 at sector 16 or 256 will keep taking over the
boot.** Before using the card for anything else (for example importing a
`Config.ini`), wipe its first sectors and reformat it:

```bash
sudo dd if=/dev/zero of=/dev/rdiskN bs=1m count=4
diskutil eraseDisk FAT32 CARD MBRFormat /dev/diskN
```

![Example STATUS.TXT after flashing (mockup)](../mockups/png/status-txt.png)
