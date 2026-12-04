# F133 portable CarPlay screen mods

Tools and notes to read, modify and rewrite the firmware of a cheap portable
CarPlay screen (model **RA-303**, Allwinner **F133-B**, Melis RTOS, 1280x480)
**without opening the device, without a USB cable to a PC and without buying
anything** besides the microSD card you probably already have.

Everything happens through the microSD slot: the chip's boot ROM tries the SD
card before its internal flash, so a small custom bootloader on the card can
copy the 16 MB SPI NOR flash to a file, and later write a modified copy back.

![Home screen after the mod (HTML mockup)](mockups/png/home-after.png)

## What was achieved

| Change | How |
|---|---|
| Volume + / - buttons that stay on screen during CarPlay | New windows in `Link.data` and `CarPlay.data` that reuse the system volume events |
| New home screen ("glass" theme): tiles, cards, clock digits, icons | Image replacement in `Main.data` (Lucide icons, Inter digits) |
| New pull-down panel and status-bar icons | Image replacement in `SystemBar.data` |
| Own picture on the music card | Image 28 of `Main.data` |
| Two wallpapers matching the phone's CarPlay wallpaper | `apps/WallPaper/*.jpg` |
| New UI font (Inter SemiBold for Latin, Greek and Cyrillic) | Rebuilt `Font30_2Bit.vft` |
| Shorter labels | `apps/Language/*.txt` |

All of it lives in the ROOTFS partition. Settings, Bluetooth pairings and the
boot partitions are never touched.

## Read this first

1. [The journey](docs/01-journey.md): every test, including the ones that failed, and how the solution was found.
2. [Requirements](docs/02-requirements.md): what you need (spoiler: a microSD card and a Linux shell).
3. [SD card dumper and flasher](docs/03-sd-card-dumper-flasher.md): how to back up and rewrite the flash.
4. [Flash layout and MinFS](docs/04-flash-layout-and-minfs.md): where things are and **the one rule that bricks the screen if ignored**.
5. [UI resource formats](docs/05-ui-resources.md): `.data` images and windows, language files, wallpapers, font.
6. [Building the mod](docs/06-building-the-mod.md): step by step, from your dump to a flasher card.
7. [Lessons learned](docs/07-lessons-learned.md): bricks, Bluetooth, transparency over CarPlay.
8. [Hidden menus and settings](docs/08-hidden-menus-and-settings.md): codes and `Config.ini` tricks tested before touching the firmware.
9. [Working with an AI assistant](docs/09-ai-assistant-guide.md): how to brief your AI to do this safely.

Screens are shown as [HTML mockups](mockups/) instead of photos.

## Repository layout

```
docs/                 documentation
tools/sdcard/         boot0 patch (dumper/flasher) and SD card image builder
tools/python/         MinFS, UI image, font and language tools
tools/build_mod.sh    rebuilds the whole mod from your own dump
mockups/              HTML recreations of the screens (and PNG renders)
```

## What is NOT in this repository

No firmware dumps, no ready-made card images, no vendor code, no CarPlay
wallpapers and no third-party photos. The vendor firmware and those images
belong to their owners. The tools here rebuild everything **from the dump of
your own device**, plus free assets you download yourself (Lucide icons, Inter
font).

## Warning

You can make the screen stop booting. In our tests that was always recoverable
by flashing the previous image from SD, but there is no guarantee. Make and
keep a full dump before changing anything. Other devices, even with the same
model name, may use a different flash chip, a different firmware or a different
partition layout. Check everything against your own dump. You do this at your
own risk.

## Trademarks

This project is not affiliated with, endorsed or sponsored by Apple, Allwinner
or any manufacturer or seller of these screens. CarPlay and iPhone are
trademarks of Apple Inc. Names are used only to identify compatible hardware.
See [NOTICE.md](NOTICE.md).

## License

Original code and docs: MIT ([LICENSE](LICENSE)). The boot0 patch modifies
GPL-2.0+ code and is GPL-2.0+. Vendored and referenced third-party code keeps
its own license, see [NOTICE.md](NOTICE.md).
