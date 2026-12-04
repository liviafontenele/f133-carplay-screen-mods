# The journey: what was tried and how the solution was found

The goal was modest: change the picture shown on the music card of the home
screen, and get volume buttons while CarPlay is open (CarPlay covers the whole
screen, including the system bar where the volume control lives). The constraints were strict: no
opening the device, no reading the flash chip with a clip or programmer, no
buying hardware, no voice assistant workarounds.

The work happened in two AI chat assistants over a couple of days. This page
merges both histories. Each step lists what was tried and what it taught.

## Phase 1: settings, hidden menus and media tricks (no firmware changes)

| Test | Result | What it taught |
|---|---|---|
| Typing known factory codes in the settings keypad | `779822` opens a factory menu (config import/export, touch-key learning, calibration). `112345` opens a debug menu (touch log, USB mode, screenshot). `230762` and `001106` do nothing | The factory menu can export and import `Config.ini`, the main configuration file |
| Editing `Config.ini` UI keys (`uiType`, `uiID`, `bToastAsTip`, `bUseUi1Config`) and importing it | No useful visual change | The home layout is not selected by these keys on this firmware |
| Touch-key learning menu | It **erased** the factory virtual keys (`SCREENKEY` entries with off-screen X coordinates and key codes 0x4007, 0x401A, 0x4006) | Export `Config.ini` before touching that menu, so the entries can be put back by importing it |
| `SCREENKEY` entries in `Config.ini` placed in screen corners (three variants) | No working volume key on top of CarPlay | Touches over the CarPlay video area did not trigger these keys in our tests |
| `carplayVideoWidth` in `Config.ini` | The phone renders at the new width, but the screen **stretches** the video to full width. Icons look deformed, no free strip appears | A side strip for buttons cannot be reserved this way |
| MP3 files with embedded ID3v2.3 cover art, `Folder.jpg` next to them, USB and SD sources | Same default picture on the music card | The home music card shows a fixed image from the firmware, not the track artwork |
| Bluetooth music with artwork, disabling the SD source | Same default picture | Confirms the picture is a firmware resource |
| USB, Wi-Fi and Bluetooth inspection, factory menu options | Nothing that exposes a shell or a file upload path | No software-only door into the system |
| Building a Linux image in a VM to boot from SD | Abandoned: heavy, slow on a laptop, and Linux would replace the stock system instead of modifying it | The SD-boot idea itself was right, the payload was not |

Conclusion of phase 1: the picture and the volume buttons live inside the
firmware. Settings cannot reach them.

## Phase 2: research

Searching for the chip (`F133-B`, the firmware string `SK1.4-8168V8.1-...`)
and similar head units led to other people's work on sibling devices running
Allwinner D1s/F133 with the Melis RTOS (see [NOTICE.md](../NOTICE.md)):

- the Melis firmware is a set of partitions on a 16 MB SPI NOR flash;
- the UI is made of `.data` resource files inside a read-only file system called MinFS;
- the chip's **boot ROM tries the microSD card first**, looking for an eGON boot0 at sector 16 or 256;
- one project already had an SD-bootable boot0 for a sibling board.

That gave the plan: put a boot0 on the SD card that does not boot anything,
but copies the SPI flash to a file on the same card. No cable, no clip, no
opening the case.

## Phase 3: reading the flash from the SD card

1. Built the boot0 from the sibling project and added a small read-only dumper
   (only READ ID and READ commands to the flash).
2. The first runs showed the device **reboots itself about every 25 seconds**
   when nothing boots (a watchdog or the board's microcontroller). The dumper
   counts boots in `STATUS.TXT`, which made the reset loop visible; a full
   16 MB read finished in our runs before the reset. The flasher, which needs
   longer, was later written to save its position and resume after each reset.
3. Result: a complete 16 MB dump (`jedec` ID of an XMC XM25QH128C). The
   dumper writes a CRC32 to `STATUS.TXT` so the copy on the card can be checked.

Details: [03-sd-card-dumper-flasher.md](03-sd-card-dumper-flasher.md).

## Phase 4: first modifications and a flasher

1. Parsed the partition table and MinFS, exported every UI image, and
   identified the music-card picture (image 28 of `Main.data`).
2. Wrote the flasher mode of the same boot0: it writes only 4 KB sectors that
   differ, verifies them, survives the 25-second resets and reports
   `stage=DONE` and `clean=16777216` when the whole flash matches.
3. First mod flashed: new music-card picture plus volume buttons on the
   CarPlay screen. It worked on the first try.
4. Problem: the buttons were drawn semi-transparent, but on top of CarPlay
   they appeared **solid**. The screen does not blend partial alpha over the
   CarPlay video layer. Fix: outline buttons (white ring and symbol with a dark
   edge, fully transparent elsewhere).
5. Position iterated with real photos of the screen until both buttons sat
   centred in CarPlay's left sidebar (`+` next to the status icons, `-` above
   the bottom shortcut).
6. Later the flasher was restricted to the ROOTFS window (0x1F0000 to
   0xFE0000) so settings and pairings are never rewritten.

## Phase 5: redesign, two bricks and the rule that came out of them

1. A new home-screen theme was designed (several rounds of mockups), with
   icons from Lucide and digits from Inter.
2. The first theme build showed a **completely black screen with no boot
   logo**. The previous image was flashed back from SD and the screen
   recovered.
3. Bisecting with small test images proved the cause: that build had
   rewritten files **in place inside the original data region** of MinFS. The
   same content stored in the free area (new copy, directory entry repointed)
   booted fine. An earlier hypothesis (a text length limit) was wrong and was
   discarded after the test.
4. From then on every changed file goes to the free area. See
   [04-flash-layout-and-minfs.md](04-flash-layout-and-minfs.md).
5. Bluetooth side effect: after flashing, CarPlay did not start until the
   phone's Bluetooth was toggled. The many reboots during flashing make the
   phone give up. Turning the phone's Bluetooth **off before flashing** fixed it.
6. The top status bar stayed black whatever image was used: the system paints
   it. Accepted as is.

## Phase 6: wallpapers and font

1. Wallpapers were matched to the phone's CarPlay wallpaper so the switch
   between home screen and CarPlay looks continuous. Five wallpaper entries
   now point to two images (dedupe saves space).
2. The UI font (`Font30_2Bit.vft`, one 30 px 2-bit font for the whole UI) was
   reverse engineered and rebuilt from Inter SemiBold at the original cap
   height. CJK glyphs were dropped, which shrinks the file from about 4 MB to
   130 KB. It worked on the first flash.

## Where it ended

Every change listed in the [README](../README.md) runs on the device. The
tools in this repository rebuild the same result from a fresh dump (verified
byte for byte for every changed file except the personal cover picture).
