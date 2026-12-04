# Lessons learned

## 1. In-place edits of MinFS files brick the screen

Symptom: after flashing, the screen stays completely black. No boot logo,
no backlight change, nothing.

Cause, proven by bisecting: rewriting bytes inside the original data region
of MinFS. The same content written as a new copy in the free area, with the
directory entry repointed, boots. A guess that a too-long label had broken
the UI turned out wrong; only the in-place write mattered.

Recovery: flash the last working image with the SD flasher. The boot ROM
runs boot0 from the card before it looks at the internal flash, so a dead
firmware does not stop the flasher.

## 2. Turn the phone's Bluetooth off before flashing

Symptom: after a successful flash, wireless CarPlay does not start, or the
screen sits on the "waiting for connection" page for a long time.

Cause: during flashing the screen reboots many times (about every 25 s).
Each reboot starts a Bluetooth reconnection, and the phone eventually stops
trying. Toggling Bluetooth on the phone brought CarPlay back in seconds.

Fix: switch the phone's Bluetooth off before inserting the flasher card, and
on again after the first normal boot.

## 3. No partial transparency over CarPlay

Semi-transparent buttons look fine on the home screen and appear **solid**
on top of the CarPlay video. Each pixel is either fully transparent or
opaque there. Draw outlines (ring + symbol with a 1 px dark edge) with alpha
0 everywhere else.

## 4. `carplayVideoWidth` does not create free space

Lowering the width in `Config.ini` makes the phone render a narrower frame,
but the screen scales it back to 1280 px. Everything looks stretched and no
side strip appears. Restore the original `Config.ini` afterwards.

## 5. The top bar is painted by the system

Its background image is ignored; the bar is black. The pull-down panel is a
normal image and can be themed.

## 6. The music card picture is a firmware image

Track artwork from USB, SD or Bluetooth, embedded ID3 covers and
`Folder.jpg` files do not change it. Only image 28 of `Main.data` does.

## 7. Back up `Config.ini` before using the touch-key learning menu

Entering the learning menu of the factory menu erased the factory virtual
keys (`SCREENKEY` entries with negative X coordinates, key codes 0x4007,
0x401A and 0x4006). Export `Config.ini` first so the entries can be put back
by importing it.

## 8. Remove boot0 from a card before reusing it

A card with boot0 at sector 16 or 256 boots instead of the firmware. Zero the
first 4 MB and reformat it before using it for media or `Config.ini`.

## 9. Keep files small

ROOTFS has about 750 KB free. JPEG wallpapers at quality 84 are 50 to 70 KB,
format-3 tiles compress well when most pixels are transparent, and a
full-screen format-2 background with texture can exceed 100 KB (a flat colour
compresses to a few KB).

## 10. Test on the device, in small steps

Rendered previews were useful for choosing colours, but positions, text
clipping, blending and Bluetooth behaviour only showed up on the real screen.
One change per flash made every failure easy to attribute.
